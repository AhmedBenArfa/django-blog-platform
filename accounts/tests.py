from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse, reverse_lazy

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
