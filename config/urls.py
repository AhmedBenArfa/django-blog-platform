"""Routes principales du projet."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from accounts.views import ProfileDetailView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("comptes/", include("accounts.urls")),
    # Page publique d'un auteur (le nom d'utilisateur peut contenir @ . + - _).
    path("auteurs/<str:username>/", ProfileDetailView.as_view(), name="profile_detail"),
    path("", include("blog.urls")),
]

# En développement, Django sert lui-même les fichiers envoyés (avatars, images).
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
