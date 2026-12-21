import re
import shutil
import tempfile
from pathlib import Path
from datetime import timedelta
from io import BytesIO, StringIO

from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.staticfiles import finders
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import CommandError, call_command
from django.db import IntegrityError, connection, transaction
from django.test import Client, TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.template.loader import render_to_string
from django.urls import resolve, reverse, reverse_lazy
from django.utils import timezone
from PIL import Image

from accounts.models import Follow

from .models import Article, Comment, Like

PUBLISHED = Article.Status.PUBLISHED
DRAFT = Article.Status.DRAFT


class HomePageTests(TestCase):
    """Vérifie la page d'accueil et le gabarit de base."""

    def test_home_page_status_and_templates(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "blog/article_list.html")
        self.assertTemplateUsed(response, "base.html")

    def test_base_template_loads_bootstrap_and_icons(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, "bootstrap@5.3")
        self.assertContains(response, "bootstrap-icons")
        self.assertContains(response, '<html lang="fr">', html=False)


class ArticleModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = User.objects.create_user(username="alice", password="motdepasse123")

    def create_article(self, title="Mon premier article", **kwargs):
        return Article.objects.create(author=self.author, title=title, content="Contenu", **kwargs)

    def test_slug_generated_from_title(self):
        article = self.create_article("Été à Tunis : mes bonnes adresses !")
        self.assertEqual(article.slug, "ete-a-tunis-mes-bonnes-adresses")

    def test_duplicate_titles_get_suffixed_slugs(self):
        first = self.create_article("Même titre")
        second = self.create_article("Même titre")
        third = self.create_article("Même titre")
        self.assertEqual(first.slug, "meme-titre")
        self.assertEqual(second.slug, "meme-titre-2")
        self.assertEqual(third.slug, "meme-titre-3")

    def test_slug_kept_when_title_changes(self):
        article = self.create_article("Titre d'origine")
        article.title = "Nouveau titre"
        article.save()
        article.refresh_from_db()
        self.assertEqual(article.slug, "titre-dorigine")

    def test_long_title_slug_respects_max_length(self):
        long_title = "a" * 200
        first = self.create_article(long_title)
        second = self.create_article(long_title)
        self.assertEqual(len(first.slug), 200)
        self.assertLessEqual(len(second.slug), 200)
        self.assertTrue(second.slug.endswith("-2"))
        self.assertNotEqual(first.slug, second.slug)

    def test_title_without_latin_characters_gets_fallback_slug(self):
        first = self.create_article("!!!")
        second = self.create_article("مرحبا")
        self.assertEqual(first.slug, "article")
        self.assertEqual(second.slug, "article-2")

    def test_slug_unique_in_database(self):
        self.create_article("Unique")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Article.objects.create(author=self.author, title="Autre", slug="unique", content="x")

    def test_default_status_is_draft(self):
        article = self.create_article()
        self.assertEqual(article.status, Article.Status.DRAFT)
        self.assertFalse(article.is_published)

    def test_published_status(self):
        article = self.create_article(status=Article.Status.PUBLISHED)
        self.assertTrue(article.is_published)

    def test_ordering_newest_first(self):
        old = self.create_article("Ancien")
        new = self.create_article("Récent")
        # Les deux articles peuvent avoir le même horodatage : on vieillit le premier.
        Article.objects.filter(pk=old.pk).update(created_at=timezone.now() - timedelta(days=1))
        self.assertEqual(list(Article.objects.all()), [new, old])

    def test_related_name_articles(self):
        self.create_article("Un")
        self.create_article("Deux")
        self.assertEqual(self.author.articles.count(), 2)

    def test_str(self):
        self.assertEqual(str(self.create_article("Bonjour")), "Bonjour")


class CommentModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = User.objects.create_user(username="alice", password="motdepasse123")
        cls.reader = User.objects.create_user(username="bob", password="motdepasse123")
        cls.article = Article.objects.create(author=cls.author, title="Article", content="x")

    def test_comments_related_name_and_chronological_order(self):
        first = Comment.objects.create(article=self.article, author=self.reader, content="Premier")
        second = Comment.objects.create(article=self.article, author=self.author, content="Second")
        Comment.objects.filter(pk=first.pk).update(created_at=timezone.now() - timedelta(hours=1))
        self.assertEqual(list(self.article.comments.all()), [first, second])

    def test_comments_deleted_with_article(self):
        Comment.objects.create(article=self.article, author=self.reader, content="Bravo")
        self.article.delete()
        self.assertEqual(Comment.objects.count(), 0)


class LikeModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = User.objects.create_user(username="alice", password="motdepasse123")
        cls.reader = User.objects.create_user(username="bob", password="motdepasse123")
        cls.article = Article.objects.create(author=cls.author, title="Article", content="x")

    def test_like_related_name(self):
        Like.objects.create(user=self.reader, article=self.article)
        Like.objects.create(user=self.author, article=self.article)
        self.assertEqual(self.article.likes.count(), 2)

    def test_cannot_like_same_article_twice(self):
        Like.objects.create(user=self.reader, article=self.article)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Like.objects.create(user=self.reader, article=self.article)

    def test_str(self):
        like = Like.objects.create(user=self.reader, article=self.article)
        self.assertEqual(str(like), "bob aime « Article »")


class BlogAdminTests(TestCase):
    """Les pages d'administration du blog s'affichent sans erreur."""

    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser(username="admin", password="motdepasse123")
        cls.article = Article.objects.create(author=cls.admin, title="Article", content="x")
        Comment.objects.create(article=cls.article, author=cls.admin, content="Bravo")
        Like.objects.create(user=cls.admin, article=cls.article)

    def setUp(self):
        self.client.force_login(self.admin)

    def test_changelists_and_change_form(self):
        for url_name in ("admin:blog_article_changelist", "admin:blog_comment_changelist",
                         "admin:blog_like_changelist"):
            with self.subTest(url_name=url_name):
                self.assertEqual(self.client.get(reverse(url_name)).status_code, 200)
        response = self.client.get(reverse("admin:blog_article_change", args=[self.article.pk]))
        self.assertEqual(response.status_code, 200)


class ArticleViewTestCase(TestCase):
    """Données communes : deux auteurs, un article publié et un brouillon d'alice."""

    password = "UnMotDePasse!2026"

    @classmethod
    def setUpTestData(cls):
        cls.alice = User.objects.create_user(username="alice", password=cls.password)
        cls.bob = User.objects.create_user(username="bob", password=cls.password)
        cls.published = Article.objects.create(
            author=cls.alice, title="Article publié", content="Texte public", status=PUBLISHED
        )
        cls.draft = Article.objects.create(
            author=cls.alice, title="Brouillon secret", content="Texte privé", status=DRAFT
        )

    def login_url_for(self, url):
        return f"{reverse('login')}?next={url}"


class ArticleListViewTests(ArticleViewTestCase):
    def test_only_published_articles_are_listed(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Article publié")
        self.assertNotContains(response, "Brouillon secret")

    def test_author_does_not_see_own_draft_on_home(self):
        self.client.force_login(self.alice)
        self.assertNotContains(self.client.get(reverse("home")), "Brouillon secret")

    def test_pagination_six_per_page(self):
        for i in range(6):
            Article.objects.create(author=self.bob, title=f"Article {i}", content="x", status=PUBLISHED)
        page1 = self.client.get(reverse("home"))
        page2 = self.client.get(reverse("home"), {"page": 2})
        self.assertEqual(len(page1.context["articles"]), 6)
        self.assertEqual(len(page2.context["articles"]), 1)
        self.assertTrue(page1.context["is_paginated"])

    def test_articles_ordered_newest_first(self):
        older = Article.objects.create(author=self.bob, title="Ancien", content="x", status=PUBLISHED)
        Article.objects.filter(pk=older.pk).update(created_at=timezone.now() - timedelta(days=2))
        newer = Article.objects.create(author=self.bob, title="Récent", content="x", status=PUBLISHED)
        articles = list(self.client.get(reverse("home")).context["articles"])
        self.assertEqual(articles[0], newer)
        self.assertEqual(articles[-1], older)

    def test_counts_are_annotated(self):
        Like.objects.create(user=self.bob, article=self.published)
        Comment.objects.create(article=self.published, author=self.bob, content="Bravo")
        article = self.client.get(reverse("home")).context["articles"][0]
        self.assertEqual(article.likes_count, 1)
        self.assertEqual(article.comments_count, 1)

    def test_no_n_plus_one_queries(self):
        for i in range(5):
            Article.objects.create(author=self.bob, title=f"Article {i}", content="x", status=PUBLISHED)
        # 1 requête pour compter (pagination) + 1 requête pour la page, quel que soit le nombre d'articles.
        with self.assertNumQueries(2):
            self.client.get(reverse("home"))

    def test_empty_state(self):
        Article.objects.all().delete()
        self.assertContains(self.client.get(reverse("home")), "Aucun article publié")


class ArticleDetailViewTests(ArticleViewTestCase):
    def test_published_article_visible_to_anonymous(self):
        response = self.client.get(self.published.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "blog/article_detail.html")
        self.assertContains(response, "Texte public")

    def test_get_absolute_url(self):
        self.assertEqual(self.published.get_absolute_url(), "/articles/article-publie/")

    def test_draft_returns_404_to_anonymous(self):
        self.assertEqual(self.client.get(self.draft.get_absolute_url()).status_code, 404)

    def test_draft_returns_404_to_other_user(self):
        self.client.force_login(self.bob)
        self.assertEqual(self.client.get(self.draft.get_absolute_url()).status_code, 404)

    def test_draft_visible_to_its_author(self):
        self.client.force_login(self.alice)
        response = self.client.get(self.draft.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "visible que par vous")

    def test_edit_buttons_only_for_author(self):
        update_url = reverse("article_update", args=[self.published.slug])
        self.assertNotContains(self.client.get(self.published.get_absolute_url()), update_url)
        self.client.force_login(self.bob)
        self.assertNotContains(self.client.get(self.published.get_absolute_url()), update_url)
        self.client.force_login(self.alice)
        self.assertContains(self.client.get(self.published.get_absolute_url()), update_url)

    def test_unknown_slug_returns_404(self):
        self.assertEqual(self.client.get("/articles/inexistant/").status_code, 404)


def make_image(name="couverture.png", color="blue"):
    """Image PNG valide de 10×10 pixels, prête à être envoyée dans un formulaire."""
    buffer = BytesIO()
    Image.new("RGB", (10, 10), color).save(buffer, format="PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/png")


class TempMediaRootMixin:
    """Les fichiers envoyés pendant les tests vont dans un dossier temporaire, pas dans media/."""

    @classmethod
    def setUpClass(cls):
        cls.temp_media_root = tempfile.mkdtemp()
        cls.media_override = override_settings(MEDIA_ROOT=cls.temp_media_root)
        cls.media_override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls.media_override.disable()
        shutil.rmtree(cls.temp_media_root, ignore_errors=True)


class ArticleCreateViewTests(TempMediaRootMixin, ArticleViewTestCase):

    def test_anonymous_is_redirected_to_login(self):
        response = self.client.get(reverse("article_create"))
        self.assertRedirects(response, self.login_url_for(reverse("article_create")))

    def test_form_is_displayed(self):
        self.client.force_login(self.bob)
        response = self.client.get(reverse("article_create"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'enctype="multipart/form-data"')

    def test_create_article_sets_author_and_redirects_to_detail(self):
        self.client.force_login(self.bob)
        response = self.client.post(
            reverse("article_create"),
            {"title": "Nouvel article", "content": "Bonjour", "status": PUBLISHED,
             # Un champ « author » envoyé à la main doit être ignoré.
             "author": self.alice.pk},
            follow=True,
        )
        article = Article.objects.get(title="Nouvel article")
        self.assertEqual(article.author, self.bob)
        self.assertEqual(article.slug, "nouvel-article")
        self.assertRedirects(response, article.get_absolute_url())
        self.assertContains(response, "a bien été enregistré")

    def test_default_status_in_form_is_draft(self):
        self.client.force_login(self.bob)
        response = self.client.get(reverse("article_create"))
        self.assertEqual(response.context["form"]["status"].value(), DRAFT)

    def test_title_and_content_are_required(self):
        self.client.force_login(self.bob)
        response = self.client.post(reverse("article_create"), {"title": "", "content": "", "status": DRAFT})
        form = response.context["form"]
        self.assertTrue(form.has_error("title"))
        self.assertTrue(form.has_error("content"))
        self.assertEqual(Article.objects.filter(author=self.bob).count(), 0)

    def test_create_with_cover_image(self):
        image = make_image()
        self.client.force_login(self.bob)
        self.client.post(
            reverse("article_create"),
            {"title": "Avec image", "content": "x", "status": PUBLISHED, "cover_image": image},
        )
        article = Article.objects.get(title="Avec image")
        self.assertTrue(article.cover_image.name.startswith("covers/"))

    def test_invalid_image_is_rejected(self):
        fake = SimpleUploadedFile("faux.png", b"pas une image", content_type="image/png")
        self.client.force_login(self.bob)
        response = self.client.post(
            reverse("article_create"),
            {"title": "Image invalide", "content": "x", "status": DRAFT, "cover_image": fake},
        )
        self.assertTrue(response.context["form"].has_error("cover_image"))
        self.assertFalse(Article.objects.filter(title="Image invalide").exists())


class ArticleUpdateViewTests(ArticleViewTestCase):
    def update_url(self, article):
        return reverse("article_update", args=[article.slug])

    def test_anonymous_is_redirected_to_login(self):
        url = self.update_url(self.published)
        self.assertRedirects(self.client.get(url), self.login_url_for(url))

    def test_other_user_gets_403_on_published_article(self):
        self.client.force_login(self.bob)
        self.assertEqual(self.client.get(self.update_url(self.published)).status_code, 403)
        response = self.client.post(
            self.update_url(self.published), {"title": "Piraté", "content": "x", "status": PUBLISHED}
        )
        self.assertEqual(response.status_code, 403)
        self.published.refresh_from_db()
        self.assertEqual(self.published.title, "Article publié")

    def test_other_user_gets_404_on_draft(self):
        self.client.force_login(self.bob)
        self.assertEqual(self.client.get(self.update_url(self.draft)).status_code, 404)

    def test_author_can_update_and_slug_is_kept(self):
        self.client.force_login(self.alice)
        response = self.client.post(
            self.update_url(self.draft),
            {"title": "Titre corrigé", "content": "Nouveau texte", "status": PUBLISHED},
            follow=True,
        )
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.title, "Titre corrigé")
        self.assertEqual(self.draft.status, PUBLISHED)
        self.assertEqual(self.draft.slug, "brouillon-secret")
        self.assertRedirects(response, self.draft.get_absolute_url())
        self.assertContains(response, "a bien été modifié")


class ArticleDeleteViewTests(ArticleViewTestCase):
    def delete_url(self, article):
        return reverse("article_delete", args=[article.slug])

    def test_anonymous_is_redirected_to_login(self):
        url = self.delete_url(self.published)
        self.assertRedirects(self.client.post(url), self.login_url_for(url))
        self.assertTrue(Article.objects.filter(pk=self.published.pk).exists())

    def test_get_shows_confirmation_without_deleting(self):
        self.client.force_login(self.alice)
        response = self.client.get(self.delete_url(self.published))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "blog/article_confirm_delete.html")
        self.assertTrue(Article.objects.filter(pk=self.published.pk).exists())

    def test_other_user_gets_403_and_article_is_kept(self):
        self.client.force_login(self.bob)
        self.assertEqual(self.client.post(self.delete_url(self.published)).status_code, 403)
        self.assertTrue(Article.objects.filter(pk=self.published.pk).exists())

    def test_other_user_gets_404_on_draft(self):
        self.client.force_login(self.bob)
        self.assertEqual(self.client.post(self.delete_url(self.draft)).status_code, 404)
        self.assertTrue(Article.objects.filter(pk=self.draft.pk).exists())

    def test_author_can_delete(self):
        self.client.force_login(self.alice)
        response = self.client.post(self.delete_url(self.published), follow=True)
        self.assertRedirects(response, reverse("my_articles"))
        self.assertFalse(Article.objects.filter(pk=self.published.pk).exists())
        self.assertContains(response, "a été supprimé")


class MyArticlesViewTests(ArticleViewTestCase):
    def test_login_required(self):
        url = reverse("my_articles")
        self.assertRedirects(self.client.get(url), self.login_url_for(url))

    def test_lists_own_drafts_and_published_only(self):
        Article.objects.create(author=self.bob, title="Article de bob", content="x", status=PUBLISHED)
        self.client.force_login(self.alice)
        response = self.client.get(reverse("my_articles"))
        self.assertContains(response, "Article publié")
        self.assertContains(response, "Brouillon secret")
        self.assertNotContains(response, "Article de bob")

    def test_navbar_links_for_authenticated_user(self):
        self.client.force_login(self.alice)
        response = self.client.get(reverse("home"))
        self.assertContains(response, f'href="{reverse("my_articles")}"')
        self.assertContains(response, f'href="{reverse("article_create")}"')


class CoverImageCleanupTests(TempMediaRootMixin, ArticleViewTestCase):
    """Les fichiers d'images inutiles sont supprimés, et seulement après validation de la transaction."""

    def create_article_with_cover(self, title="Avec image"):
        return Article.objects.create(
            author=self.alice, title=title, content="x", status=PUBLISHED, cover_image=make_image()
        )

    def file_exists(self, name):
        return Article.cover_image.field.storage.exists(name)

    def update_url(self, article):
        return reverse("article_update", args=[article.slug])

    def test_file_deleted_with_article(self):
        article = self.create_article_with_cover()
        name = article.cover_image.name
        self.assertTrue(self.file_exists(name))
        with self.captureOnCommitCallbacks(execute=True):
            article.delete()
        self.assertFalse(self.file_exists(name))

    def test_file_deleted_through_delete_view(self):
        article = self.create_article_with_cover()
        name = article.cover_image.name
        self.client.force_login(self.alice)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse("article_delete", args=[article.slug]))
        self.assertFalse(self.file_exists(name))

    def test_file_deleted_when_author_is_deleted(self):
        name = self.create_article_with_cover().cover_image.name
        with self.captureOnCommitCallbacks(execute=True):
            self.alice.delete()  # suppression en cascade de ses articles
        self.assertFalse(self.file_exists(name))

    def test_old_file_deleted_when_image_replaced(self):
        article = self.create_article_with_cover()
        old_name = article.cover_image.name
        self.client.force_login(self.alice)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(self.update_url(article), {
                "title": article.title, "content": "x", "status": PUBLISHED,
                "cover_image": make_image("nouvelle.png", "red"),
            })
        article.refresh_from_db()
        self.assertNotEqual(article.cover_image.name, old_name)
        self.assertFalse(self.file_exists(old_name))
        self.assertTrue(self.file_exists(article.cover_image.name))

    def test_file_deleted_when_image_cleared(self):
        article = self.create_article_with_cover()
        old_name = article.cover_image.name
        self.client.force_login(self.alice)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(self.update_url(article), {
                "title": article.title, "content": "x", "status": PUBLISHED,
                "cover_image-clear": "on",  # case « Effacer » du champ fichier
            })
        article.refresh_from_db()
        self.assertFalse(article.cover_image)
        self.assertFalse(self.file_exists(old_name))

    def test_file_kept_when_image_unchanged(self):
        article = self.create_article_with_cover()
        name = article.cover_image.name
        self.client.force_login(self.alice)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(self.update_url(article), {
                "title": "Titre modifié", "content": "x", "status": PUBLISHED,
            })
        article.refresh_from_db()
        self.assertEqual(article.cover_image.name, name)
        self.assertTrue(self.file_exists(name))

    def test_file_kept_if_transaction_rolled_back(self):
        article = self.create_article_with_cover()
        name, pk = article.cover_image.name, article.pk  # delete() remet article.pk à None
        with self.captureOnCommitCallbacks(execute=True) as callbacks:
            try:
                with transaction.atomic():
                    article.delete()
                    raise RuntimeError("erreur simulée après la suppression")
            except RuntimeError:
                pass
        # La transaction annulée a aussi annulé la suppression programmée.
        self.assertEqual(callbacks, [])
        self.assertTrue(Article.objects.filter(pk=pk).exists())
        self.assertTrue(self.file_exists(name))

    def test_file_kept_while_another_article_uses_it(self):
        article = self.create_article_with_cover()
        name = article.cover_image.name
        Article.objects.create(author=self.bob, title="Copie", content="x", cover_image=name)
        with self.captureOnCommitCallbacks(execute=True):
            article.delete()
        self.assertTrue(self.file_exists(name))


class CommentViewTestCase(ArticleViewTestCase):
    """Ajoute carol (simple lectrice) et un commentaire de bob sur l'article publié d'alice."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.carol = User.objects.create_user(username="carol", password=cls.password)
        cls.bob_comment = Comment.objects.create(
            article=cls.published, author=cls.bob, content="Commentaire de bob"
        )

    def delete_url(self, comment):
        return reverse("comment_delete", args=[comment.pk])


class CommentDisplayTests(CommentViewTestCase):
    def test_comments_listed_in_chronological_order(self):
        Comment.objects.filter(pk=self.bob_comment.pk).update(created_at=timezone.now() - timedelta(hours=1))
        later = Comment.objects.create(article=self.published, author=self.carol, content="Réponse de carol")
        comments = list(self.client.get(self.published.get_absolute_url()).context["comments"])
        self.assertEqual(comments, [self.bob_comment, later])

    def test_anonymous_sees_comments_and_login_invitation(self):
        response = self.client.get(self.published.get_absolute_url())
        self.assertContains(response, "Commentaire de bob")
        self.assertContains(response, f"{reverse('login')}?next=")
        self.assertNotContains(response, 'id="comment-form"')

    def test_authenticated_user_sees_form(self):
        self.client.force_login(self.carol)
        response = self.client.get(self.published.get_absolute_url())
        self.assertContains(response, 'id="comment-form"')
        self.assertContains(response, 'name="content"')

    def test_empty_state(self):
        self.bob_comment.delete()
        response = self.client.get(self.published.get_absolute_url())
        self.assertContains(response, "Aucun commentaire pour le moment")

    def test_comment_content_is_escaped(self):
        Comment.objects.create(article=self.published, author=self.carol, content="<script>alert(1)</script>")
        response = self.client.get(self.published.get_absolute_url())
        self.assertNotContains(response, "<script>alert(1)</script>", html=False)
        self.assertContains(response, "&lt;script&gt;alert(1)&lt;/script&gt;", html=False)

    def test_delete_button_visibility(self):
        url = self.delete_url(self.bob_comment)
        for user, visible in ((self.bob, True), (self.alice, True), (self.carol, False)):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                response = self.client.get(self.published.get_absolute_url())
                if visible:
                    self.assertContains(response, url)
                else:
                    self.assertNotContains(response, url)

    def test_no_n_plus_one_queries_on_comments(self):
        for i in range(5):
            author = User.objects.create_user(username=f"lecteur{i}", password="x")
            Comment.objects.create(article=self.published, author=author, content=f"Commentaire {i}")
        # 1 requête pour l'article (auteur et compteurs) + 1 pour les commentaires et leurs auteurs.
        with self.assertNumQueries(2):
            self.client.get(self.published.get_absolute_url())


class CommentCreateTests(CommentViewTestCase):
    def post_comment(self, article, content="Très bon article"):
        return self.client.post(article.get_absolute_url(), {"content": content})

    def test_anonymous_is_redirected_to_login_and_back_to_article(self):
        response = self.post_comment(self.published)
        self.assertRedirects(
            response, self.login_url_for(self.published.get_absolute_url()), fetch_redirect_response=False
        )
        self.assertEqual(self.published.comments.count(), 1)

    def test_comment_created_with_author_and_article(self):
        self.client.force_login(self.carol)
        response = self.post_comment(self.published, "Merci pour cet article")
        comment = Comment.objects.get(content="Merci pour cet article")
        self.assertEqual(comment.author, self.carol)
        self.assertEqual(comment.article, self.published)
        self.assertRedirects(response, f"{self.published.get_absolute_url()}#comment-{comment.pk}")

    def test_success_message(self):
        self.client.force_login(self.carol)
        response = self.client.post(
            self.published.get_absolute_url(), {"content": "Bravo"}, follow=True
        )
        self.assertContains(response, "Votre commentaire a été publié.")

    def test_author_and_article_cannot_be_forged(self):
        self.client.force_login(self.carol)
        self.client.post(self.published.get_absolute_url(), {
            "content": "Tentative", "author": self.alice.pk, "article": self.draft.pk,
        })
        comment = Comment.objects.get(content="Tentative")
        self.assertEqual(comment.author, self.carol)
        self.assertEqual(comment.article, self.published)

    def test_empty_comment_is_rejected_and_page_redisplayed(self):
        self.client.force_login(self.carol)
        response = self.post_comment(self.published, "   ")
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "blog/article_detail.html")
        self.assertTrue(response.context["form"].has_error("content"))
        self.assertContains(response, "Commentaire de bob")  # les commentaires restent affichés
        self.assertEqual(self.published.comments.count(), 1)

    def test_too_long_comment_is_rejected_and_text_kept(self):
        self.client.force_login(self.carol)
        long_text = "a" * 2001
        response = self.post_comment(self.published, long_text)
        self.assertTrue(response.context["form"].has_error("content"))
        self.assertContains(response, long_text)  # le texte saisi n'est pas perdu
        self.assertEqual(self.published.comments.count(), 1)

    def test_cannot_comment_other_users_draft(self):
        self.client.force_login(self.carol)
        self.assertEqual(self.post_comment(self.draft).status_code, 404)
        self.assertEqual(self.draft.comments.count(), 0)

    def test_author_can_comment_own_draft(self):
        self.client.force_login(self.alice)
        self.post_comment(self.draft, "Note pour plus tard")
        self.assertEqual(self.draft.comments.count(), 1)


class CommentDeleteTests(CommentViewTestCase):
    def test_comment_author_can_delete(self):
        self.client.force_login(self.bob)
        response = self.client.post(self.delete_url(self.bob_comment), follow=True)
        self.assertRedirects(response, f"{self.published.get_absolute_url()}#comments")
        self.assertFalse(Comment.objects.filter(pk=self.bob_comment.pk).exists())
        self.assertContains(response, "Le commentaire a été supprimé.")

    def test_article_author_can_delete_any_comment_on_their_article(self):
        self.client.force_login(self.alice)
        self.client.post(self.delete_url(self.bob_comment))
        self.assertFalse(Comment.objects.filter(pk=self.bob_comment.pk).exists())

    def test_other_user_gets_403(self):
        self.client.force_login(self.carol)
        self.assertEqual(self.client.post(self.delete_url(self.bob_comment)).status_code, 403)
        self.assertTrue(Comment.objects.filter(pk=self.bob_comment.pk).exists())

    def test_anonymous_is_redirected_to_login(self):
        url = self.delete_url(self.bob_comment)
        self.assertRedirects(self.client.post(url), self.login_url_for(url), fetch_redirect_response=False)
        self.assertTrue(Comment.objects.filter(pk=self.bob_comment.pk).exists())

    def test_get_is_not_allowed(self):
        self.client.force_login(self.bob)
        self.assertEqual(self.client.get(self.delete_url(self.bob_comment)).status_code, 405)
        self.assertTrue(Comment.objects.filter(pk=self.bob_comment.pk).exists())

    def test_comment_on_invisible_draft_returns_404(self):
        note = Comment.objects.create(article=self.draft, author=self.alice, content="Note privée")
        self.client.force_login(self.carol)
        self.assertEqual(self.client.post(self.delete_url(note)).status_code, 404)
        self.assertTrue(Comment.objects.filter(pk=note.pk).exists())

    def test_unknown_comment_returns_404(self):
        self.client.force_login(self.bob)
        self.assertEqual(self.client.post(reverse("comment_delete", args=[99999])).status_code, 404)


class LikeViewTests(ArticleViewTestCase):
    """Vue toggle_like : bascule, réponses JSON, secours sans JavaScript, permissions."""

    # En-tête envoyé par likes.js : la vue répond alors en JSON.
    FETCH = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest", "HTTP_ACCEPT": "application/json"}

    def like_url(self, article):
        return reverse("toggle_like", args=[article.slug])

    def test_fetch_toggle_returns_json(self):
        self.client.force_login(self.bob)
        first = self.client.post(self.like_url(self.published), **self.FETCH)
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first["Content-Type"], "application/json")
        self.assertEqual(first.json(), {"liked": True, "likes_count": 1})
        self.assertTrue(Like.objects.filter(user=self.bob, article=self.published).exists())

        second = self.client.post(self.like_url(self.published), **self.FETCH)
        self.assertEqual(second.json(), {"liked": False, "likes_count": 0})
        self.assertFalse(Like.objects.filter(user=self.bob, article=self.published).exists())

    def test_count_includes_other_users_likes(self):
        Like.objects.create(user=self.alice, article=self.published)
        self.client.force_login(self.bob)
        response = self.client.post(self.like_url(self.published), **self.FETCH)
        self.assertEqual(response.json(), {"liked": True, "likes_count": 2})

    def test_fallback_without_javascript_redirects_with_message(self):
        self.client.force_login(self.bob)
        response = self.client.post(self.like_url(self.published), follow=True)
        self.assertRedirects(response, f"{self.published.get_absolute_url()}#like")
        self.assertContains(response, "Vous aimez cet article.")
        self.assertEqual(self.published.likes.count(), 1)
        response = self.client.post(self.like_url(self.published), follow=True)
        # L'apostrophe est échappée dans le HTML : on vérifie le message lui-même.
        self.assertIn("Vous n'aimez plus cet article.", [str(m) for m in response.context["messages"]])
        self.assertEqual(self.published.likes.count(), 0)

    def test_anonymous_fetch_gets_401_with_login_url(self):
        response = self.client.post(self.like_url(self.published), **self.FETCH)
        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.json()["login_url"], f"{reverse('login')}?next=%2Farticles%2Farticle-publie%2F"
        )
        self.assertEqual(Like.objects.count(), 0)

    def test_anonymous_without_javascript_is_redirected_to_login(self):
        response = self.client.post(self.like_url(self.published))
        self.assertRedirects(
            response, self.login_url_for(self.published.get_absolute_url()), fetch_redirect_response=False
        )
        self.assertEqual(Like.objects.count(), 0)

    def test_get_is_not_allowed(self):
        self.client.force_login(self.bob)
        self.assertEqual(self.client.get(self.like_url(self.published)).status_code, 405)
        self.assertEqual(Like.objects.count(), 0)

    def test_other_users_draft_returns_404(self):
        self.client.force_login(self.bob)
        self.assertEqual(self.client.post(self.like_url(self.draft), **self.FETCH).status_code, 404)
        self.assertEqual(Like.objects.count(), 0)

    def test_author_cannot_like_own_draft(self):
        self.client.force_login(self.alice)
        self.assertEqual(self.client.post(self.like_url(self.draft), **self.FETCH).status_code, 404)
        # Même résultat sans JavaScript.
        self.assertEqual(self.client.post(self.like_url(self.draft)).status_code, 404)
        self.assertEqual(Like.objects.count(), 0)

    def test_author_can_like_own_published_article(self):
        self.client.force_login(self.alice)
        response = self.client.post(self.like_url(self.published), **self.FETCH)
        self.assertEqual(response.json(), {"liked": True, "likes_count": 1})

    def test_unknown_article_returns_404(self):
        self.client.force_login(self.bob)
        self.assertEqual(self.client.post("/articles/inexistant/aimer/", **self.FETCH).status_code, 404)

    def test_csrf_token_is_required(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.bob)
        # Sans jeton : refusé par le middleware CSRF.
        self.assertEqual(client.post(self.like_url(self.published), **self.FETCH).status_code, 403)
        # Avec le jeton de la page, envoyé dans l'en-tête X-CSRFToken comme le fait likes.js.
        page = client.get(self.published.get_absolute_url())
        token = page.context["csrf_token"]
        response = client.post(self.like_url(self.published), HTTP_X_CSRFTOKEN=str(token), **self.FETCH)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["liked"], True)


class LikeButtonTests(ArticleViewTestCase):
    """Affichage du bouton « j'aime » sur la page d'un article."""

    def test_anonymous_sees_count_and_login_link(self):
        Like.objects.create(user=self.bob, article=self.published)
        response = self.client.get(self.published.get_absolute_url())
        self.assertNotContains(response, "data-like-form")
        self.assertContains(response, f"{reverse('login')}?next=")
        self.assertFalse(response.context["article"].user_has_liked)
        self.assertEqual(response.context["article"].likes_count, 1)

    def test_button_state_when_not_liked(self):
        self.client.force_login(self.bob)
        response = self.client.get(self.published.get_absolute_url())
        self.assertContains(response, "data-like-form")
        self.assertContains(response, 'aria-pressed="false"')
        self.assertContains(response, reverse("toggle_like", args=[self.published.slug]))
        self.assertFalse(response.context["article"].user_has_liked)

    def test_button_state_when_liked(self):
        Like.objects.create(user=self.bob, article=self.published)
        self.client.force_login(self.bob)
        response = self.client.get(self.published.get_absolute_url())
        self.assertContains(response, 'aria-pressed="true"')
        self.assertContains(response, "bi-heart-fill")
        self.assertTrue(response.context["article"].user_has_liked)

    def test_no_like_button_on_draft_even_for_author(self):
        self.client.force_login(self.alice)
        response = self.client.get(self.draft.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "data-like-form")
        self.assertNotContains(response, reverse("toggle_like", args=[self.draft.slug]))

    def test_author_sees_like_button_on_own_published_article(self):
        self.client.force_login(self.alice)
        self.assertContains(self.client.get(self.published.get_absolute_url()), "data-like-form")

    def test_like_of_another_user_does_not_mark_button(self):
        Like.objects.create(user=self.alice, article=self.published)
        self.client.force_login(self.bob)
        response = self.client.get(self.published.get_absolute_url())
        self.assertFalse(response.context["article"].user_has_liked)

    def test_script_is_loaded_and_exists(self):
        response = self.client.get(self.published.get_absolute_url())
        self.assertContains(response, "js/likes.js")
        self.assertIsNotNone(finders.find("js/likes.js"))


class FeedViewTests(ArticleViewTestCase):
    """Fil « Mes abonnements » : articles publiés des auteurs suivis."""

    url = reverse_lazy("feed")

    def test_login_required(self):
        self.assertRedirects(self.client.get(self.url), self.login_url_for(self.url))

    def test_shows_published_articles_of_followed_authors_only(self):
        carol = User.objects.create_user(username="carol", password=self.password)
        Article.objects.create(author=carol, title="Article de carol", content="x", status=PUBLISHED)
        Article.objects.create(author=self.bob, title="Article de bob", content="x", status=PUBLISHED)
        Follow.objects.create(follower=self.bob, following=self.alice)
        self.client.force_login(self.bob)
        response = self.client.get(self.url)
        self.assertContains(response, "Article publié")       # alice, suivie
        self.assertNotContains(response, "Brouillon secret")  # brouillon d'alice
        self.assertNotContains(response, "Article de carol")  # carol, non suivie
        self.assertNotContains(response, "Article de bob")    # ses propres articles

    def test_newest_first(self):
        older = Article.objects.create(author=self.alice, title="Ancien", content="x", status=PUBLISHED)
        Article.objects.filter(pk=older.pk).update(created_at=timezone.now() - timedelta(days=3))
        Follow.objects.create(follower=self.bob, following=self.alice)
        self.client.force_login(self.bob)
        articles = list(self.client.get(self.url).context["articles"])
        self.assertEqual(articles, [self.published, older])

    def test_unfollow_removes_articles(self):
        follow = Follow.objects.create(follower=self.bob, following=self.alice)
        self.client.force_login(self.bob)
        self.assertContains(self.client.get(self.url), "Article publié")
        follow.delete()
        self.assertNotContains(self.client.get(self.url), "Article publié")

    def test_empty_state_when_following_nobody(self):
        self.client.force_login(self.bob)
        self.assertContains(self.client.get(self.url), "Vous ne suivez encore personne.")

    def test_empty_state_when_followed_authors_have_no_articles(self):
        carol = User.objects.create_user(username="carol", password=self.password)
        Follow.objects.create(follower=self.bob, following=carol)
        self.client.force_login(self.bob)
        # Texte écrit dans le template : l'apostrophe n'est pas échappée.
        self.assertContains(self.client.get(self.url), "Les auteurs que vous suivez n'ont encore publié aucun article.")

    def test_pagination_six_per_page(self):
        for i in range(6):
            Article.objects.create(author=self.alice, title=f"Article {i}", content="x", status=PUBLISHED)
        Follow.objects.create(follower=self.bob, following=self.alice)
        self.client.force_login(self.bob)
        self.assertEqual(len(self.client.get(self.url, {"page": 2}).context["articles"]), 1)

    def test_number_of_queries_does_not_grow(self):
        Follow.objects.create(follower=self.bob, following=self.alice)
        self.client.force_login(self.bob)
        with CaptureQueriesContext(connection) as few:
            self.client.get(self.url)
        for i in range(4):
            Article.objects.create(author=self.alice, title=f"Article {i}", content="x", status=PUBLISHED)
        with CaptureQueriesContext(connection) as many:
            self.client.get(self.url)
        self.assertEqual(len(few), len(many))

    def test_navbar_link(self):
        self.client.force_login(self.bob)
        self.assertContains(self.client.get(reverse("home")), f'href="{reverse("feed")}"')


class SearchTests(ArticleViewTestCase):
    """Recherche dans le titre et le contenu, sans tenir compte des majuscules ni des accents."""

    url = reverse_lazy("search")

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        Article.objects.create(author=cls.bob, title="Un été à Tunis", content="Balade dans la médina.", status=PUBLISHED)
        Article.objects.create(author=cls.bob, title="Django pratique", content="Les vues génériques.", status=PUBLISHED)

    def titles(self, query):
        return [a.title for a in self.client.get(self.url, {"q": query}).context["articles"]]

    def test_search_in_title_and_content(self):
        self.assertEqual(self.titles("django"), ["Django pratique"])
        self.assertEqual(self.titles("médina"), ["Un été à Tunis"])

    def test_case_and_accent_insensitive(self):
        for query in ("ÉTÉ", "ete", "Medina", "MÉDINA", "génériques", "generiques"):
            with self.subTest(query=query):
                self.assertEqual(len(self.titles(query)), 1)

    def test_all_words_must_match(self):
        self.assertEqual(self.titles("été tunis"), ["Un été à Tunis"])
        self.assertEqual(self.titles("été django"), [])

    def test_drafts_are_never_found(self):
        self.client.force_login(self.alice)  # même l'autrice du brouillon
        self.assertEqual(self.titles("secret"), [])

    def test_like_wildcards_are_literal(self):
        # « % » et « _ » ne doivent pas servir de jokers SQL.
        self.assertEqual(self.titles("%"), [])
        self.assertEqual(self.titles("_"), [])

    def test_empty_query_shows_form_only(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="q"')
        self.assertEqual(list(response.context["articles"]), [])
        self.assertNotContains(response, "Aucun article ne correspond")

    def test_results_count_and_no_result_message(self):
        response = self.client.get(self.url, {"q": "tunis"})
        self.assertContains(response, "1 résultat pour")
        self.assertContains(self.client.get(self.url, {"q": "introuvable"}), "Aucun article ne correspond")

    def test_pagination_keeps_query(self):
        for i in range(6):
            Article.objects.create(author=self.bob, title=f"Tunis {i}", content="x", status=PUBLISHED)
        response = self.client.get(self.url, {"q": "tunis"})
        self.assertContains(response, "?q=tunis&amp;page=2")
        self.assertEqual(len(self.client.get(self.url, {"q": "tunis", "page": 2}).context["articles"]), 1)

    def test_navbar_search_form_on_every_page(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, f'action="{reverse("search")}"')


class SiteFinishingTests(ArticleViewTestCase):
    """Favicon, pages d'erreur personnalisées et lien actif de la navigation."""

    def test_favicon_files_and_links(self):
        self.assertIsNotNone(finders.find("favicon.svg"))
        self.assertIsNotNone(finders.find("favicon.ico"))
        response = self.client.get(reverse("home"))
        self.assertContains(response, 'rel="icon" href="/static/favicon.svg"')
        self.assertContains(response, 'rel="icon" href="/static/favicon.ico"')

    def test_favicon_ico_url_redirects_to_static_file(self):
        response = self.client.get("/favicon.ico")
        self.assertRedirects(response, "/static/favicon.ico", status_code=301, fetch_redirect_response=False)

    def test_custom_404_page(self):
        response = self.client.get("/page-qui-n-existe-pas/")
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "404.html")
        self.assertContains(response, "Page introuvable", status_code=404)

    def test_draft_of_another_user_uses_custom_404(self):
        self.client.force_login(self.bob)
        response = self.client.get(self.draft.get_absolute_url())
        self.assertTemplateUsed(response, "404.html")

    def test_custom_403_page(self):
        self.client.force_login(self.bob)
        response = self.client.get(reverse("article_update", args=[self.published.slug]))
        self.assertEqual(response.status_code, 403)
        self.assertTemplateUsed(response, "403.html")
        self.assertContains(response, "Accès refusé", status_code=403)

    def test_500_template_renders_without_request(self):
        html = render_to_string("500.html")
        self.assertIn("Erreur du serveur", html)

    def test_active_navigation_link(self):
        self.client.force_login(self.bob)
        response = self.client.get(reverse("my_articles"))
        self.assertContains(response, f'aria-current="page" href="{reverse("my_articles")}"')
        self.assertNotContains(response, f'aria-current="page" href="{reverse("home")}"')


@override_settings(DEBUG=True)
class SeedDemoCommandTests(TempMediaRootMixin, TestCase):
    """Commande seed_demo : création, idempotence, --reset, garde-fou DEBUG."""

    def run_command(self, *args):
        out = StringIO()
        with self.captureOnCommitCallbacks(execute=True):
            call_command("seed_demo", *args, stdout=out)
        return out.getvalue()

    def test_creates_demo_data(self):
        output = self.run_command("--no-images")
        demo = User.objects.filter(email__endswith="@demo.blog.local")
        self.assertEqual(demo.count(), 5)
        self.assertEqual(Article.objects.count(), 12)
        self.assertEqual(Article.objects.filter(status=DRAFT).count(), 2)
        self.assertGreater(Comment.objects.count(), 10)
        self.assertGreater(Like.objects.count(), 10)
        self.assertGreater(Follow.objects.count(), 5)
        self.assertTrue(all(hasattr(user, "profile") for user in demo))
        self.assertTrue(demo.get(username="sarra").check_password("demo-blog-2026"))
        self.assertIn("Données de démonstration créées", output)
        # Dates étalées dans le passé, pour un fil et des profils réalistes.
        self.assertGreater(Article.objects.values("created_at__date").distinct().count(), 5)

    def test_custom_password(self):
        self.run_command("--no-images", "--password", "autre-mot-de-passe")
        self.assertTrue(User.objects.get(username="lina").check_password("autre-mot-de-passe"))

    def test_images_generated(self):
        self.run_command()
        self.assertTrue(Article.objects.exclude(cover_image="").exists())
        avatar = User.objects.get(username="sarra").profile.avatar
        self.assertTrue(avatar.name.startswith("avatars/"))
        self.assertTrue(avatar.storage.exists(avatar.name))

    def test_second_run_does_not_duplicate(self):
        self.run_command("--no-images")
        output = self.run_command("--no-images")
        self.assertIn("existent déjà", output)
        self.assertEqual(Article.objects.count(), 12)

    def test_reset_only_touches_demo_accounts(self):
        other = User.objects.create_user(username="alice", password="x")
        Article.objects.create(author=other, title="Article d'alice", content="x")
        self.run_command("--no-images")
        self.run_command("--no-images", "--reset")
        self.assertEqual(User.objects.filter(email__endswith="@demo.blog.local").count(), 5)
        self.assertTrue(Article.objects.filter(title="Article d'alice").exists())
        self.assertEqual(Article.objects.count(), 13)

    def test_reset_deletes_generated_files(self):
        self.run_command()
        old_cover = Article.objects.exclude(cover_image="").first().cover_image
        name, storage = old_cover.name, old_cover.storage
        self.run_command("--reset", "--no-images")
        self.assertFalse(storage.exists(name))

    def test_username_conflict_creates_nothing(self):
        User.objects.create_user(username="karim", password="x")  # compte réel, pas de démonstration
        with self.assertRaises(CommandError):
            self.run_command("--no-images")
        self.assertFalse(User.objects.filter(email__endswith="@demo.blog.local").exists())

    @override_settings(DEBUG=False)
    def test_refuses_when_debug_is_off(self):
        with self.assertRaises(CommandError):
            call_command("seed_demo", "--no-images", stdout=StringIO())
        self.assertFalse(User.objects.exists())
        call_command("seed_demo", "--no-images", "--force", stdout=StringIO())
        self.assertEqual(User.objects.count(), 5)


@override_settings(DEBUG=True)
class DemoAccountsDocumentTests(TestCase):
    """docs/comptes-de-demonstration.md doit correspondre exactement à ce que crée seed_demo."""

    DOC = Path(settings.BASE_DIR) / "docs" / "comptes-de-demonstration.md"

    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", "--no-images", stdout=StringIO())

    def table(self, header_start):
        """Lignes (listes de cellules) du tableau Markdown dont l'en-tête commence par header_start."""
        lines = self.DOC.read_text(encoding="utf-8").splitlines()
        start = next(i for i, line in enumerate(lines) if line.startswith(header_start))
        rows = []
        for line in lines[start + 2:]:
            if not line.startswith("|"):
                break
            rows.append([cell.strip().strip("`") for cell in line.strip("|").split("|")])
        return rows

    def test_identity_table(self):
        rows = self.table("| Nom d'utilisateur | Nom | E-mail | Mot de passe |")
        demo = User.objects.filter(email__endswith="@demo.blog.local").order_by("date_joined")
        self.assertEqual([r[0] for r in rows], [u.username for u in demo])
        for (username, full_name, email, password, _profile), user in zip(rows, demo):
            with self.subTest(username=username):
                self.assertEqual(full_name, user.get_full_name())
                self.assertEqual(email, user.email)
                self.assertTrue(user.check_password(password))

    def test_content_table(self):
        rows = self.table("| Compte | Articles publiés | Brouillons |")
        self.assertEqual(len(rows), 5)
        for username, published, drafts, following, followers, comments, likes in rows:
            user = User.objects.get(username=username)
            with self.subTest(username=username):
                self.assertEqual(int(published), user.articles.filter(status=PUBLISHED).count())
                self.assertEqual(int(drafts), user.articles.filter(status=DRAFT).count())
                self.assertEqual(int(following), user.following.count())
                self.assertEqual(int(followers), user.followers.count())
                self.assertEqual(int(comments), Comment.objects.filter(author=user).count())
                self.assertEqual(int(likes), Like.objects.filter(user=user).count())

    def test_detail_table(self):
        for username, published, draft, following in self.table("| Compte | Articles publiés | Brouillon | Suit |"):
            user = User.objects.get(username=username)
            with self.subTest(username=username):
                expected = sorted(user.articles.filter(status=PUBLISHED).values_list("title", flat=True))
                self.assertEqual(sorted(t.strip() for t in published.split(" ; ")), expected)
                drafts = list(user.articles.filter(status=DRAFT).values_list("title", flat=True))
                self.assertEqual([] if draft == "—" else [draft], drafts)
                followed = sorted(f.following.username for f in user.following.all())
                self.assertEqual(sorted(name.strip() for name in following.split(",")), followed)

    def test_urls_used_in_the_document_exist(self):
        text = self.DOC.read_text(encoding="utf-8")
        for slug in ("bien-demarrer-avec-django-52", "djerba-en-cinq-etapes"):
            self.assertTrue(Article.objects.filter(slug=slug).exists(), slug)
        self.assertIn("AhmedEtHager (mot de passe personnel, non communiqué)", text)


@override_settings(DEBUG=True)
class SiteMapDocumentTests(TempMediaRootMixin, TestCase):
    """docs/plan-du-site.md : chaque adresse existe et répond comme annoncé."""

    DOC = Path(settings.BASE_DIR) / "docs" / "plan-du-site.md"
    README = Path(settings.BASE_DIR) / "README.md"

    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", "--no-images", stdout=StringIO())
        cls.admin = User.objects.create_superuser(username="admin-test", password="x")

    def section_urls(self, title):
        """Adresses (chemin + paramètres) des liens <http://127.0.0.1:8000/...> d'une section du document."""
        text = self.DOC.read_text(encoding="utf-8")
        section = text.split(f"## {title}", 1)[1].split("\n## ", 1)[0]
        return re.findall(r"<http://127\.0\.0\.1:8000(/[^>]*)>", section)

    def path_of(self, url):
        return url.split("?", 1)[0]

    def test_every_application_url_resolves(self):
        text = self.DOC.read_text(encoding="utf-8")
        for url in re.findall(r"<http://127\.0\.0\.1:8000(/[^>]*)>", text):
            path = self.path_of(url)
            if path.startswith(("/static/", "/media/")) or path == "/page-inexistante/":
                continue
            with self.subTest(url=url):
                resolve(path)  # lève Resolver404 si l'adresse n'existe pas

    def test_public_pages_open_without_account(self):
        for url in self.section_urls("Pages publiques"):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_connected_pages_redirect_visitors_then_open(self):
        urls = self.section_urls("Pages réservées aux utilisateurs connectés")
        for url in urls:
            with self.subTest(url=url, user="visiteur"):
                self.assertRedirects(self.client.get(url), f"{reverse('login')}?next={url}")
        self.client.force_login(User.objects.get(username="lina"))
        for url in urls:
            with self.subTest(url=url, user="lina"):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_author_pages(self):
        draft, update, delete = self.section_urls("Pages réservées à l'auteur d'un article")
        self.client.force_login(User.objects.get(username="ines"))
        for url in (draft, update, delete):
            with self.subTest(url=url, user="ines"):
                self.assertEqual(self.client.get(url).status_code, 200)
        self.client.force_login(User.objects.get(username="youssef"))
        self.assertEqual(self.client.get(draft).status_code, 404)
        self.assertEqual(self.client.get(update).status_code, 403)
        self.assertEqual(self.client.get(delete).status_code, 403)

    def test_post_only_actions_refuse_get(self):
        self.client.force_login(User.objects.get(username="youssef"))
        comment = Comment.objects.first()
        for url in ("/articles/un-ete-a-sidi-bou-said/aimer/", f"/commentaires/{comment.pk}/supprimer/",
                    "/auteurs/sarra/suivre/", "/comptes/deconnexion/"):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 405)

    def test_admin_pages(self):
        urls = self.section_urls("Administration")
        self.assertEqual(len(urls), 8)
        self.client.force_login(self.admin)
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)
        self.client.force_login(User.objects.get(username="sarra"))  # compte de démonstration, non administrateur
        self.assertEqual(self.client.get("/admin/").status_code, 302)

    def test_readme_lists_the_same_urls(self):
        readme = self.README.read_text(encoding="utf-8")
        for url in re.findall(r"<http://127\.0\.0\.1:8000(/[^>]*)>", self.DOC.read_text(encoding="utf-8")):
            with self.subTest(url=url):
                self.assertIn(f"<http://127.0.0.1:8000{url}>", readme)


@override_settings(DEBUG=True)
class QuickStartDocumentTests(TestCase):
    """docs/demarrage-rapide.md et sa copie dans le README restent exacts et identiques."""

    DOC = Path(settings.BASE_DIR) / "docs" / "demarrage-rapide.md"
    README = Path(settings.BASE_DIR) / "README.md"

    def test_seed_message_matches_command_output(self):
        out = StringIO()
        call_command("seed_demo", "--no-images", stdout=out)
        first_line = out.getvalue().splitlines()[0]
        self.assertIn(f"`{first_line}`", self.DOC.read_text(encoding="utf-8"))

    def test_demo_password_works(self):
        call_command("seed_demo", "--no-images", stdout=StringIO())
        self.assertIn("`demo-blog-2026`", self.DOC.read_text(encoding="utf-8"))
        self.assertTrue(User.objects.get(username="youssef").check_password("demo-blog-2026"))

    def test_readme_contains_the_same_commands(self):
        doc = self.DOC.read_text(encoding="utf-8")
        steps = doc.split("```bat\n", 1)[1].split("```", 1)[0]
        self.assertIn(steps, self.README.read_text(encoding="utf-8"))
