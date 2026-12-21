from datetime import timedelta

from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Article, Comment, Like


class HomePageTests(TestCase):
    """Vérifie la page d'accueil provisoire et le gabarit de base."""

    def test_home_page_status_and_templates(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "blog/home.html")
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
