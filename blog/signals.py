"""Nettoyage des images de couverture devenues inutiles.

Django ne supprime jamais les fichiers envoyés : sans ce nettoyage, media/covers/
garderait les images des articles supprimés et les anciennes images remplacées.
"""

from django.db import transaction
from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver

from .models import Article


def delete_cover_file_on_commit(storage, name):
    """Supprime le fichier une fois la transaction validée.

    Si la transaction est annulée (erreur), la base garde l'ancienne image :
    le fichier doit donc rester sur le disque. transaction.on_commit() ne lance
    la suppression qu'après la validation définitive.
    """

    def delete_file():
        # Sécurité : ne rien supprimer si un autre article utilise encore ce fichier.
        if not Article.objects.filter(cover_image=name).exists():
            storage.delete(name)

    transaction.on_commit(delete_file)


@receiver(pre_save, sender=Article)
def remember_previous_cover(sender, instance, **kwargs):
    """Avant l'enregistrement, mémorise le nom de l'image actuellement en base."""
    instance._previous_cover_name = None
    if instance.pk:
        instance._previous_cover_name = (
            Article.objects.filter(pk=instance.pk).values_list("cover_image", flat=True).first()
        )


@receiver(post_save, sender=Article)
def delete_replaced_cover(sender, instance, created, **kwargs):
    """Après l'enregistrement, supprime l'ancienne image si elle a été remplacée ou retirée."""
    previous = getattr(instance, "_previous_cover_name", None)
    # On agit en post_save (et non en pre_save) : la base a bien été mise à jour.
    if previous and previous != instance.cover_image.name:
        delete_cover_file_on_commit(instance.cover_image.storage, previous)


@receiver(post_delete, sender=Article)
def delete_cover_with_article(sender, instance, **kwargs):
    """Supprime l'image d'un article supprimé (y compris en cascade, ex. suppression de l'auteur)."""
    if instance.cover_image:
        delete_cover_file_on_commit(instance.cover_image.storage, instance.cover_image.name)
