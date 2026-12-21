from django.conf import settings
from django.db import models
from django.db.models import F, Q


class Profile(models.Model):
    """Informations complémentaires d'un utilisateur (bio, avatar)."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
        verbose_name="utilisateur",
    )
    bio = models.TextField("biographie", blank=True)
    avatar = models.ImageField("avatar", upload_to="avatars/", blank=True)
    created_at = models.DateTimeField("créé le", auto_now_add=True)

    class Meta:
        verbose_name = "profil"
        verbose_name_plural = "profils"

    def __str__(self):
        return f"Profil de {self.user.username}"


class Follow(models.Model):
    """Abonnement : « follower » suit « following »."""

    follower = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="following",
        verbose_name="abonné",
    )
    following = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="followers",
        verbose_name="auteur suivi",
    )
    created_at = models.DateTimeField("créé le", auto_now_add=True)

    class Meta:
        verbose_name = "abonnement"
        verbose_name_plural = "abonnements"
        ordering = ["-created_at"]
        constraints = [
            # Un utilisateur ne peut suivre le même auteur qu'une seule fois.
            models.UniqueConstraint(
                fields=["follower", "following"],
                name="unique_follow",
            ),
            # Interdit de se suivre soi-même : follower doit différer de following.
            models.CheckConstraint(
                condition=~Q(follower=F("following")),
                name="prevent_self_follow",
            ),
        ]

    def __str__(self):
        return f"{self.follower} suit {self.following}"
