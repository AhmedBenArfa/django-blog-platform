"""Routes de l'application blog."""

from django.urls import path

from . import views

urlpatterns = [
    path("", views.ArticleListView.as_view(), name="home"),
    path("ecrire/", views.ArticleCreateView.as_view(), name="article_create"),
    path("mes-articles/", views.MyArticlesView.as_view(), name="my_articles"),
    path("fil/", views.FeedView.as_view(), name="feed"),
    path("recherche/", views.SearchView.as_view(), name="search"),
    path("articles/<slug:slug>/", views.ArticleDetailView.as_view(), name="article_detail"),
    path("articles/<slug:slug>/modifier/", views.ArticleUpdateView.as_view(), name="article_update"),
    path("articles/<slug:slug>/supprimer/", views.ArticleDeleteView.as_view(), name="article_delete"),
    path("articles/<slug:slug>/aimer/", views.toggle_like, name="toggle_like"),
    path("commentaires/<int:pk>/supprimer/", views.CommentDeleteView.as_view(), name="comment_delete"),
]
