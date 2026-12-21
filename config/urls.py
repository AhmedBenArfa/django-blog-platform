"""Routes principales du projet."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.templatetags.static import static as static_url
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    # Les navigateurs demandent /favicon.ico d'eux-mêmes (par exemple sur les pages de
    # l'administration, qui n'utilisent pas base.html) : on les renvoie vers l'icône du site.
    path("favicon.ico", RedirectView.as_view(url=static_url("favicon.ico"), permanent=True)),
    path("admin/", admin.site.urls),
    path("comptes/", include("accounts.urls")),
    # Pages publiques des auteurs : profil, abonnés, abonnements, bouton « Suivre ».
    path("auteurs/", include("accounts.author_urls")),
    path("", include("blog.urls")),
]

# En développement, Django sert lui-même les fichiers envoyés (avatars, images).
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
