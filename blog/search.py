"""Recherche d'articles insensible aux majuscules et aux accents.

Avec SQLite, le filtre « icontains » n'ignore la casse que pour les lettres ASCII :
« été » ne trouverait pas « Été », et « ete » ne trouverait pas « été ». On ajoute donc
à SQLite une fonction normalize_text() (écrite en Python) qui met le texte en minuscules
et retire les accents, puis on compare des textes normalisés des deux côtés.
"""

import unicodedata

from django.db import connection
from django.db.backends.signals import connection_created
from django.db.models import Func, Q, TextField
from django.dispatch import receiver


def normalize_text(text):
    """« Été à Tunis » → « ete a tunis » (minuscules, sans accents)."""
    if text is None:
        return None
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


@receiver(connection_created)
def register_sqlite_functions(sender, connection, **kwargs):
    """Déclare normalize_text() à chaque nouvelle connexion SQLite."""
    if connection.vendor == "sqlite":
        connection.connection.create_function("normalize_text", 1, normalize_text, deterministic=True)


class NormalizeText(Func):
    """Expression SQL : normalize_text(colonne)."""

    function = "normalize_text"
    output_field = TextField()


def search_articles(queryset, query):
    """Filtre les articles dont le titre ou le contenu contient chacun des mots de la recherche."""
    terms = normalize_text(query).split()
    if not terms:
        return queryset.none()
    if connection.vendor != "sqlite":
        # Autre base de données : recherche simple, sans gestion des accents.
        for term in query.split():
            queryset = queryset.filter(Q(title__icontains=term) | Q(content__icontains=term))
        return queryset
    queryset = queryset.annotate(
        normalized_title=NormalizeText("title"),
        normalized_content=NormalizeText("content"),
    )
    # Chaque mot doit apparaître dans le titre ou le contenu (ET entre les mots).
    for term in terms:
        queryset = queryset.filter(Q(normalized_title__contains=term) | Q(normalized_content__contains=term))
    return queryset
