from django.conf import settings
from django.db import transaction
from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver

from .models import Profile


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_user_profile(sender, instance, created, **kwargs):
    """Crée automatiquement un profil vide à la création d'un utilisateur."""
    # « created » vaut False lors des simples mises à jour (ex. dernière connexion) :
    # on ne crée le profil qu'une seule fois.
    if created:
        Profile.objects.create(user=instance)


# --- Nettoyage des avatars (même principe que les images de couverture, phase 4) ---


def delete_avatar_file_on_commit(storage, name):
    """Supprime le fichier d'avatar une fois la transaction validée.

    Si la transaction est annulée, la base garde l'ancien avatar : le fichier
    doit rester sur le disque. on_commit() attend donc la validation.
    """

    def delete_file():
        # Sécurité : ne rien supprimer si un autre profil utilise encore ce fichier.
        if not Profile.objects.filter(avatar=name).exists():
            storage.delete(name)

    transaction.on_commit(delete_file)


@receiver(pre_save, sender=Profile)
def remember_previous_avatar(sender, instance, **kwargs):
    """Avant l'enregistrement, mémorise le nom de l'avatar actuellement en base."""
    instance._previous_avatar_name = None
    if instance.pk:
        instance._previous_avatar_name = (
            Profile.objects.filter(pk=instance.pk).values_list("avatar", flat=True).first()
        )


@receiver(post_save, sender=Profile)
def delete_replaced_avatar(sender, instance, **kwargs):
    """Après l'enregistrement, supprime l'ancien avatar s'il a été remplacé ou retiré."""
    previous = getattr(instance, "_previous_avatar_name", None)
    if previous and previous != instance.avatar.name:
        delete_avatar_file_on_commit(instance.avatar.storage, previous)


@receiver(post_delete, sender=Profile)
def delete_avatar_with_profile(sender, instance, **kwargs):
    """Supprime l'avatar d'un profil supprimé (en cascade avec son utilisateur)."""
    if instance.avatar:
        delete_avatar_file_on_commit(instance.avatar.storage, instance.avatar.name)
