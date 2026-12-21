from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Profile


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_user_profile(sender, instance, created, **kwargs):
    """Crée automatiquement un profil vide à la création d'un utilisateur."""
    # « created » vaut False lors des simples mises à jour (ex. dernière connexion) :
    # on ne crée le profil qu'une seule fois.
    if created:
        Profile.objects.create(user=instance)
