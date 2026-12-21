from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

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
