"""Routes publiques des auteurs, montées sous /auteurs/ (voir config/urls.py).

Le nom d'utilisateur peut contenir @ . + - _ : on utilise donc le convertisseur str.
"""

from django.urls import path

from . import views

urlpatterns = [
    path("<str:username>/", views.ProfileDetailView.as_view(), name="profile_detail"),
    path(
        "<str:username>/abonnes/",
        views.FollowListView.as_view(relation="followers"),
        name="followers_list",
    ),
    path(
        "<str:username>/abonnements/",
        views.FollowListView.as_view(relation="following"),
        name="following_list",
    ),
    path("<str:username>/suivre/", views.toggle_follow, name="toggle_follow"),
]
