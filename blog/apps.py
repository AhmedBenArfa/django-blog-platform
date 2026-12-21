from django.apps import AppConfig


class BlogConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "blog"
    verbose_name = "Blog"

    def ready(self):
        # Branche le nettoyage des images de couverture (voir signals.py) et la
        # fonction de recherche sans accents pour SQLite (voir search.py).
        from . import search, signals  # noqa: F401
