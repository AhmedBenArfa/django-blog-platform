"""Routes de l'application blog."""

from django.urls import path
from django.views.generic import TemplateView

urlpatterns = [
    # Page d'accueil provisoire : elle sera remplacée par la liste des articles
    # à la phase 4.
    path("", TemplateView.as_view(template_name="blog/home.html"), name="home"),
]
