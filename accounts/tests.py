import os
from io import BytesIO
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse, reverse_lazy
from PIL import Image

from blog.models import Article, Comment
from blog.tests import TempMediaRootMixin, make_image

from .forms import MAX_AVATAR_SIZE, ProfileForm
from .models import Follow, Profile


class ProfileSignalTests(TestCase):
    """Le profil doit être créé automatiquement avec l'utilisateur."""

    def test_profile_created_with_user(self):
        user = User.objects.create_user(username="alice", password="motdepasse123")
        self.assertTrue(Profile.objects.filter(user=user).exists())
        self.assertEqual(user.profile.bio, "")
        self.assertFalse(user.profile.avatar)

    def test_profile_not_duplicated_on_user_update(self):
        user = User.objects.create_user(username="alice", password="motdepasse123")
        user.first_name = "Alice"
        user.save()
        self.assertEqual(Profile.objects.filter(user=user).count(), 1)

    def test_profile_created_for_superuser(self):
        admin = User.objects.create_superuser(username="admin", password="motdepasse123")
        self.assertTrue(hasattr(admin, "profile"))

    def test_profile_deleted_with_user(self):
        user = User.objects.create_user(username="alice", password="motdepasse123")
        user.delete()
        self.assertEqual(Profile.objects.count(), 0)

    def test_str(self):
        user = User.objects.create_user(username="alice", password="motdepasse123")
        self.assertEqual(str(user.profile), "Profil de alice")


class FollowModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.alice = User.objects.create_user(username="alice", password="motdepasse123")
        cls.bob = User.objects.create_user(username="bob", password="motdepasse123")

    def test_follow_and_related_names(self):
        Follow.objects.create(follower=self.alice, following=self.bob)
        # alice suit bob : bob apparaît dans « following » d'alice,
        # alice apparaît dans « followers » de bob.
        self.assertEqual(self.alice.following.count(), 1)
        self.assertEqual(self.bob.followers.count(), 1)
        self.assertEqual(self.alice.followers.count(), 0)

    def test_cannot_follow_same_user_twice(self):
        Follow.objects.create(follower=self.alice, following=self.bob)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Follow.objects.create(follower=self.alice, following=self.bob)

    def test_mutual_follow_allowed(self):
        Follow.objects.create(follower=self.alice, following=self.bob)
        Follow.objects.create(follower=self.bob, following=self.alice)
        self.assertEqual(Follow.objects.count(), 2)

    def test_cannot_follow_self(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Follow.objects.create(follower=self.alice, following=self.alice)

    def test_str(self):
        follow = Follow.objects.create(follower=self.alice, following=self.bob)
        self.assertEqual(str(follow), "alice suit bob")


class AccountsAdminTests(TestCase):
    """Les pages d'administration des comptes s'affichent sans erreur."""

    def test_changelists(self):
        admin = User.objects.create_superuser(username="admin", password="motdepasse123")
        bob = User.objects.create_user(username="bob", password="motdepasse123")
        Follow.objects.create(follower=admin, following=bob)
        self.client.force_login(admin)
        for url_name in ("admin:accounts_profile_changelist", "admin:accounts_follow_changelist"):
            with self.subTest(url_name=url_name):
                self.assertEqual(self.client.get(reverse(url_name)).status_code, 200)


class SignUpTests(TestCase):
    url = reverse_lazy("signup")

    def valid_data(self, **overrides):
        data = {
            "username": "alice",
            "email": "alice@example.com",
            "first_name": "Alice",
            "last_name": "Martin",
            "password1": "UnMotDePasse!2026",
            "password2": "UnMotDePasse!2026",
        }
        data.update(overrides)
        return data

    def test_signup_page_displays_form(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/signup.html")
        self.assertContains(response, 'name="email"')
        self.assertContains(response, "csrfmiddlewaretoken")

    def test_signup_creates_user_with_profile_and_logs_in(self):
        response = self.client.post(self.url, self.valid_data(), follow=True)
        self.assertRedirects(response, reverse("home"))
        user = User.objects.get(username="alice")
        self.assertEqual(user.email, "alice@example.com")
        self.assertEqual(user.first_name, "Alice")
        self.assertTrue(hasattr(user, "profile"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)
        self.assertContains(response, "Votre compte a bien été créé")

    def test_email_is_required(self):
        response = self.client.post(self.url, self.valid_data(email=""))
        self.assertEqual(response.status_code, 200)
        self.assertFormError(response.context["form"], "email", "Ce champ est obligatoire.")
        self.assertFalse(User.objects.exists())

    def test_duplicate_email_is_rejected_case_insensitive(self):
        User.objects.create_user(username="bob", email="alice@example.com", password="x")
        response = self.client.post(self.url, self.valid_data(email="ALICE@example.com"))
        self.assertFormError(
            response.context["form"], "email", "Un compte utilise déjà cette adresse e-mail."
        )
        self.assertFalse(User.objects.filter(username="alice").exists())

    def test_password_mismatch_is_rejected(self):
        response = self.client.post(self.url, self.valid_data(password2="Different!2026"))
        self.assertTrue(response.context["form"].has_error("password2"))
        self.assertFalse(User.objects.exists())

    def test_authenticated_user_is_redirected(self):
        user = User.objects.create_user(username="bob", password="x")
        self.client.force_login(user)
        self.assertRedirects(self.client.get(self.url), reverse("home"))


class LoginLogoutTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.password = "UnMotDePasse!2026"
        cls.user = User.objects.create_user(username="alice", password=cls.password)

    def test_login_page_displays_form(self):
        response = self.client.get(reverse("login"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/login.html")

    def test_login_success_redirects_home_with_message(self):
        response = self.client.post(
            reverse("login"), {"username": "alice", "password": self.password}, follow=True
        )
        self.assertRedirects(response, reverse("home"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.user.pk)
        self.assertContains(response, "Bonjour alice, vous êtes connecté.")

    def test_login_respects_next_parameter(self):
        response = self.client.post(
            reverse("login"),
            {"username": "alice", "password": self.password, "next": "/admin/"},
        )
        self.assertRedirects(response, "/admin/", fetch_redirect_response=False)

    def test_login_ignores_external_next(self):
        response = self.client.post(
            reverse("login"),
            {"username": "alice", "password": self.password, "next": "https://exemple.com/"},
        )
        self.assertRedirects(response, reverse("home"))

    def test_login_with_wrong_password_fails(self):
        response = self.client.post(reverse("login"), {"username": "alice", "password": "faux"})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertTrue(response.context["form"].non_field_errors())

    def test_logged_in_user_is_redirected_from_login(self):
        self.client.force_login(self.user)
        self.assertRedirects(self.client.get(reverse("login")), reverse("home"))

    def test_logout_requires_post(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("logout"))
        self.assertEqual(response.status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)

    def test_logout_post_logs_out_with_message(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("logout"), follow=True)
        self.assertRedirects(response, reverse("home"))
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertContains(response, "Vous êtes déconnecté.")


class FooterTests(TestCase):
    def test_footer_shows_both_authors(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Ahmed Ben Arfa et Hager Khlas")


class NavbarTests(TestCase):
    def test_anonymous_sees_login_and_signup_links(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, reverse("login"))
        self.assertContains(response, reverse("signup"))
        self.assertNotContains(response, "Déconnexion")

    def test_authenticated_sees_username_and_logout_form(self):
        user = User.objects.create_user(username="alice", password="x")
        self.client.force_login(user)
        response = self.client.get(reverse("home"))
        self.assertContains(response, "alice")
        self.assertContains(response, f'action="{reverse("logout")}"')
        self.assertNotContains(response, f'href="{reverse("signup")}"')


class ProfileTestCase(TestCase):
    """alice (autrice avec bio), bob et carol ; bob et carol suivent alice, alice suit bob."""

    password = "UnMotDePasse!2026"

    @classmethod
    def setUpTestData(cls):
        cls.alice = User.objects.create_user(
            username="alice", password=cls.password, first_name="Alice", last_name="Martin"
        )
        cls.alice.profile.bio = "J'écris sur Tunis.\nEt sur Django."
        cls.alice.profile.save()
        cls.bob = User.objects.create_user(username="bob", password=cls.password)
        cls.carol = User.objects.create_user(username="carol", password=cls.password)
        Follow.objects.create(follower=cls.bob, following=cls.alice)
        Follow.objects.create(follower=cls.carol, following=cls.alice)
        Follow.objects.create(follower=cls.alice, following=cls.bob)
        cls.published = Article.objects.create(
            author=cls.alice, title="Article public", content="x", status=Article.Status.PUBLISHED
        )
        cls.draft = Article.objects.create(author=cls.alice, title="Brouillon caché", content="x")

    def profile_url(self, user):
        return reverse("profile_detail", args=[user.username])


class ProfileDetailViewTests(ProfileTestCase):
    def test_public_page_visible_to_anonymous(self):
        response = self.client.get(self.profile_url(self.alice))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/profile_detail.html")
        self.assertContains(response, "alice")
        self.assertContains(response, "Alice Martin")
        self.assertContains(response, "J&#x27;écris sur Tunis.<br>Et sur Django.", html=False)

    def test_statistics(self):
        author = self.client.get(self.profile_url(self.alice)).context["author"]
        self.assertEqual(author.published_count, 1)
        self.assertEqual(author.followers_count, 2)
        self.assertEqual(author.following_count, 1)

    def test_singular_labels_for_zero_and_one(self):
        response = self.client.get(self.profile_url(self.carol))
        self.assertContains(response, "article publié")
        self.assertContains(response, "abonnement")  # carol suit 1 personne
        self.assertNotContains(response, "articles publiés")

    def test_only_published_articles_even_for_owner(self):
        self.client.force_login(self.alice)
        response = self.client.get(self.profile_url(self.alice))
        self.assertContains(response, "Article public")
        self.assertNotContains(response, "Brouillon caché")

    def test_articles_of_other_authors_not_listed(self):
        Article.objects.create(author=self.bob, title="Article de bob", content="x", status=Article.Status.PUBLISHED)
        self.assertNotContains(self.client.get(self.profile_url(self.alice)), "Article de bob")

    def test_pagination_six_per_page(self):
        for i in range(6):
            Article.objects.create(author=self.alice, title=f"Article {i}", content="x", status=Article.Status.PUBLISHED)
        page2 = self.client.get(self.profile_url(self.alice), {"page": 2})
        self.assertEqual(len(page2.context["articles"]), 1)

    def test_empty_state(self):
        # Texte écrit dans le template (pas une variable) : l'apostrophe n'est pas échappée.
        self.assertContains(self.client.get(self.profile_url(self.bob)), "bob n'a encore publié aucun article")

    def test_unknown_or_inactive_user_returns_404(self):
        self.assertEqual(self.client.get("/auteurs/inconnu/").status_code, 404)
        User.objects.filter(pk=self.bob.pk).update(is_active=False)
        self.assertEqual(self.client.get(self.profile_url(self.bob)).status_code, 404)

    def test_username_with_special_characters(self):
        user = User.objects.create_user(username="jean.dupont@exemple", password="x")
        self.assertEqual(self.client.get(self.profile_url(user)).status_code, 200)

    def test_edit_button_only_on_own_profile(self):
        edit_url = reverse("profile_edit")
        self.assertNotContains(self.client.get(self.profile_url(self.alice)), edit_url)
        self.client.force_login(self.bob)
        self.assertNotContains(self.client.get(self.profile_url(self.alice)), edit_url)
        self.client.force_login(self.alice)
        self.assertContains(self.client.get(self.profile_url(self.alice)), edit_url)

    def test_placeholder_initial_without_avatar(self):
        response = self.client.get(self.profile_url(self.bob))
        self.assertContains(response, "avatar-placeholder")
        self.assertContains(response, ">B</span>", html=False)

    def test_constant_number_of_queries(self):
        for i in range(5):
            Article.objects.create(author=self.alice, title=f"Article {i}", content="x", status=Article.Status.PUBLISHED)
        # Auteur + compteurs (1), nombre d'articles pour la pagination (1), page d'articles (1).
        with self.assertNumQueries(3):
            self.client.get(self.profile_url(self.alice))


class AuthorLinksTests(ProfileTestCase):
    """Les noms d'auteurs mènent à leur page publique."""

    def test_links_on_home_article_and_comments(self):
        Comment.objects.create(article=self.published, author=self.bob, content="Bravo")
        home = self.client.get(reverse("home"))
        self.assertContains(home, f'href="{self.profile_url(self.alice)}"')
        detail = self.client.get(self.published.get_absolute_url())
        self.assertContains(detail, f'href="{self.profile_url(self.alice)}"')
        self.assertContains(detail, f'href="{self.profile_url(self.bob)}"')

    def test_navbar_links_to_own_profile(self):
        self.client.force_login(self.bob)
        response = self.client.get(reverse("home"))
        self.assertContains(response, f'href="{self.profile_url(self.bob)}"')


class ProfileUpdateViewTests(TempMediaRootMixin, ProfileTestCase):
    url = reverse_lazy("profile_edit")

    def test_login_required(self):
        response = self.client.get(self.url)
        self.assertRedirects(response, f"{reverse('login')}?next={self.url}")

    def test_form_shows_current_bio(self):
        self.client.force_login(self.alice)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "J&#x27;écris sur Tunis.", html=False)
        self.assertContains(response, 'enctype="multipart/form-data"')

    def test_update_bio_redirects_to_profile_with_message(self):
        self.client.force_login(self.bob)
        response = self.client.post(self.url, {"bio": "Lecteur passionné."}, follow=True)
        self.assertRedirects(response, self.profile_url(self.bob))
        self.assertContains(response, "Votre profil a été mis à jour.")
        self.bob.profile.refresh_from_db()
        self.assertEqual(self.bob.profile.bio, "Lecteur passionné.")

    def test_only_own_profile_is_modified(self):
        self.client.force_login(self.bob)
        # Un identifiant d'un autre profil glissé dans la requête est ignoré.
        self.client.post(self.url, {"bio": "Piraté", "user": self.alice.pk, "id": self.alice.profile.pk})
        self.alice.profile.refresh_from_db()
        self.assertEqual(self.alice.profile.bio, "J'écris sur Tunis.\nEt sur Django.")
        self.bob.profile.refresh_from_db()
        self.assertEqual(self.bob.profile.bio, "Piraté")

    def test_bio_too_long_is_rejected(self):
        self.client.force_login(self.bob)
        response = self.client.post(self.url, {"bio": "a" * 501})
        self.assertTrue(response.context["form"].has_error("bio"))

    def test_avatar_upload(self):
        self.client.force_login(self.bob)
        self.client.post(self.url, {"bio": "", "avatar": make_image("moi.png")})
        self.bob.profile.refresh_from_db()
        self.assertTrue(self.bob.profile.avatar.name.startswith("avatars/"))
        response = self.client.get(self.profile_url(self.bob))
        self.assertContains(response, self.bob.profile.avatar.url)

    def test_invalid_avatar_is_rejected(self):
        self.client.force_login(self.bob)
        fake = SimpleUploadedFile("faux.png", b"pas une image", content_type="image/png")
        response = self.client.post(self.url, {"bio": "", "avatar": fake})
        self.assertTrue(response.context["form"].has_error("avatar"))

    def test_avatar_too_large_is_rejected(self):
        self.client.force_login(self.bob)
        # Image PNG valide mais de plus de 2 Mo (pixels aléatoires, donc incompressibles).
        buffer = BytesIO()
        Image.frombytes("RGB", (1000, 1000), os.urandom(3_000_000)).save(buffer, format="PNG")
        self.assertGreater(buffer.tell(), MAX_AVATAR_SIZE)
        big = SimpleUploadedFile("lourde.png", buffer.getvalue(), content_type="image/png")
        response = self.client.post(self.url, {"bio": "", "avatar": big})
        self.assertFormError(response.context["form"], "avatar", "L'image est trop lourde (2 Mo au maximum).")
        self.bob.profile.refresh_from_db()
        self.assertFalse(self.bob.profile.avatar)


class AvatarCleanupTests(TempMediaRootMixin, ProfileTestCase):
    """Fichiers d'avatars supprimés quand ils sont remplacés, retirés ou orphelins (après commit)."""

    url = reverse_lazy("profile_edit")

    def setUp(self):
        self.bob.profile.avatar = make_image("avatar.png")
        self.bob.profile.save()
        self.old_name = self.bob.profile.avatar.name
        self.client.force_login(self.bob)

    def file_exists(self, name):
        return Profile.avatar.field.storage.exists(name)

    def test_old_file_deleted_when_avatar_replaced(self):
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(self.url, {"bio": "", "avatar": make_image("nouveau.png", "red")})
        self.bob.profile.refresh_from_db()
        self.assertFalse(self.file_exists(self.old_name))
        self.assertTrue(self.file_exists(self.bob.profile.avatar.name))

    def test_file_deleted_when_avatar_cleared(self):
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(self.url, {"bio": "", "avatar-clear": "on"})
        self.bob.profile.refresh_from_db()
        self.assertFalse(self.bob.profile.avatar)
        self.assertFalse(self.file_exists(self.old_name))

    def test_file_kept_when_only_bio_changes(self):
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(self.url, {"bio": "Nouvelle bio"})
        self.assertTrue(self.file_exists(self.old_name))

    def test_file_deleted_with_user(self):
        with self.captureOnCommitCallbacks(execute=True):
            User.objects.get(pk=self.bob.pk).delete()
        self.assertFalse(self.file_exists(self.old_name))

    def test_file_kept_if_transaction_rolled_back(self):
        with self.captureOnCommitCallbacks(execute=True) as callbacks:
            try:
                with transaction.atomic():
                    User.objects.get(pk=self.bob.pk).delete()
                    raise RuntimeError("erreur simulée")
            except RuntimeError:
                pass
        self.assertEqual(callbacks, [])
        self.assertTrue(self.file_exists(self.old_name))


class ProfileNameUpdateTests(ProfileTestCase):
    """Prénom et nom modifiés depuis le formulaire du profil, avec la biographie."""

    url = reverse_lazy("profile_edit")

    def test_form_is_prefilled_with_current_names(self):
        self.client.force_login(self.alice)
        form = self.client.get(self.url).context["form"]
        self.assertEqual(form["first_name"].value(), "Alice")
        self.assertEqual(form["last_name"].value(), "Martin")
        self.assertEqual(list(form.fields), ["first_name", "last_name", "bio", "avatar"])

    def test_names_and_bio_saved_together(self):
        self.client.force_login(self.bob)
        response = self.client.post(
            self.url, {"first_name": "Bob", "last_name": "Durand", "bio": "Lecteur."}, follow=True
        )
        self.bob.refresh_from_db()
        self.bob.profile.refresh_from_db()
        self.assertEqual((self.bob.first_name, self.bob.last_name), ("Bob", "Durand"))
        self.assertEqual(self.bob.profile.bio, "Lecteur.")
        self.assertContains(response, "Bob Durand")  # nom complet affiché sur la page publique

    def test_names_can_be_cleared(self):
        self.client.force_login(self.alice)
        self.client.post(self.url, {"first_name": "", "last_name": "", "bio": ""})
        self.alice.refresh_from_db()
        self.assertEqual(self.alice.get_full_name(), "")

    def test_username_and_email_cannot_be_changed(self):
        self.alice.email = "alice@exemple.com"
        self.alice.save()
        self.client.force_login(self.alice)
        self.client.post(self.url, {
            "first_name": "Alice", "last_name": "Martin", "bio": "",
            "username": "pirate", "email": "pirate@exemple.com",
        })
        self.alice.refresh_from_db()
        self.assertEqual(self.alice.username, "alice")
        self.assertEqual(self.alice.email, "alice@exemple.com")

    def test_name_too_long_is_rejected(self):
        self.client.force_login(self.bob)
        response = self.client.post(self.url, {"first_name": "a" * 151, "last_name": "", "bio": ""})
        self.assertTrue(response.context["form"].has_error("first_name"))
        self.bob.refresh_from_db()
        self.assertEqual(self.bob.first_name, "")

    def test_other_users_names_are_not_modified(self):
        self.client.force_login(self.bob)
        self.client.post(self.url, {"first_name": "Piraté", "last_name": "Piraté", "bio": "", "user": self.alice.pk})
        self.alice.refresh_from_db()
        self.assertEqual(self.alice.get_full_name(), "Alice Martin")

    def test_names_rolled_back_if_profile_save_fails(self):
        form = ProfileForm(
            data={"first_name": "Nouveau", "last_name": "Nom", "bio": "x"}, instance=self.alice.profile
        )
        self.assertTrue(form.is_valid())
        # On simule une panne à l'enregistrement du profil, après celui de l'utilisateur.
        with patch.object(Profile, "save", side_effect=RuntimeError("panne simulée")):
            with self.assertRaises(RuntimeError):
                form.save()
        self.alice.refresh_from_db()
        self.assertEqual(self.alice.get_full_name(), "Alice Martin")
