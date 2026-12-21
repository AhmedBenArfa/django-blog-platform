"""Routes de l'application accounts."""

from django.urls import path

from . import views

urlpatterns = [
    path("inscription/", views.SignUpView.as_view(), name="signup"),
    path("connexion/", views.SignInView.as_view(), name="login"),
    path("deconnexion/", views.SignOutView.as_view(), name="logout"),
    path("profil/modifier/", views.ProfileUpdateView.as_view(), name="profile_edit"),
]
