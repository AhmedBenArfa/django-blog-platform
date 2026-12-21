from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "accounts"
    verbose_name = "Comptes"

    def ready(self):
        # Importer le module suffit à brancher les récepteurs de signaux.
        from . import signals  # noqa: F401
