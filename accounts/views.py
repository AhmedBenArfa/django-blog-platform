from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import User
from django.contrib.auth.views import LoginView, LogoutView, redirect_to_login
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Count, Exists, OuterRef, Q, Value
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, resolve_url
from django.urls import reverse, reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, ListView, UpdateView

from blog.models import Article
from blog.views import is_fetch_request  # même détection que pour les « j'aime »

from .forms import ProfileForm, SignUpForm
from .models import Follow


class SignUpView(CreateView):
    """Inscription : crée le compte puis connecte directement l'utilisateur."""

    form_class = SignUpForm
    template_name = "accounts/signup.html"
    success_url = reverse_lazy("home")

    def dispatch(self, request, *args, **kwargs):
        # Un utilisateur déjà connecté n'a rien à faire sur la page d'inscription.
        if request.user.is_authenticated:
            return redirect("home")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)  # enregistre l'utilisateur (self.object)
        login(self.request, self.object)
        messages.success(
            self.request,
            f"Bienvenue {self.object.username} ! Votre compte a bien été créé.",
        )
        return response


class SignInView(SuccessMessageMixin, LoginView):
    """Connexion avec le formulaire d'authentification standard de Django."""

    template_name = "accounts/login.html"
    redirect_authenticated_user = True
    success_message = "Bonjour %(username)s, vous êtes connecté."


class SignOutView(LogoutView):
    """Déconnexion : LogoutView n'accepte que POST depuis Django 5."""

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        messages.info(request, "Vous êtes déconnecté. À bientôt !")
        return response


def with_follow_counts(queryset):
    """Ajoute followers_count et following_count (comptes actifs uniquement)."""
    return queryset.annotate(
        followers_count=Count(
            "followers", filter=Q(followers__follower__is_active=True), distinct=True
        ),
        following_count=Count(
            "following", filter=Q(following__following__is_active=True), distinct=True
        ),
    )


def is_followed_by(user):
    """Expression SQL : l'utilisateur connecté suit-il l'auteur de la ligne ? (faux pour un visiteur)"""
    if not user.is_authenticated:
        return Value(False)
    return Exists(Follow.objects.filter(follower=user, following=OuterRef("pk")))


class ProfileDetailView(ListView):
    """Page publique d'un auteur : profil, statistiques et articles publiés (paginés)."""

    template_name = "accounts/profile_detail.html"
    context_object_name = "articles"
    paginate_by = 6

    def get_author(self):
        # Une seule requête pour l'auteur, son profil, ses trois compteurs et
        # l'état du bouton « Suivre » (l'utilisateur connecté le suit-il déjà ?).
        queryset = with_follow_counts(User.objects.select_related("profile")).annotate(
            published_count=Count(
                "articles", filter=Q(articles__status=Article.Status.PUBLISHED), distinct=True
            ),
            is_followed=is_followed_by(self.request.user),
        )
        return get_object_or_404(queryset, username=self.kwargs["username"], is_active=True)

    def get_queryset(self):
        self.author = self.get_author()
        # Même sur son propre profil, seuls les articles publiés apparaissent :
        # la page est publique (les brouillons sont dans « Mes articles »).
        return (
            Article.objects.published()
            .filter(author=self.author)
            .select_related("author__profile")
            .with_counts()
            .order_by("-created_at", "-pk")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["author"] = self.author
        return context


class ProfileUpdateView(LoginRequiredMixin, SuccessMessageMixin, UpdateView):
    """Modification de son propre profil (prénom, nom, biographie, avatar).

    Aucune adresse ne permet d'éditer celui d'un autre.
    """

    form_class = ProfileForm
    template_name = "accounts/profile_form.html"
    success_message = "Votre profil a été mis à jour."

    def get_object(self, queryset=None):
        # Le profil modifié est toujours celui de l'utilisateur connecté.
        return self.request.user.profile

    def get_success_url(self):
        return reverse("profile_detail", args=[self.request.user.username])


class FollowListView(ListView):
    """Liste publique des abonnés ou des abonnements d'un auteur (paginée).

    relation = "followers" : les personnes qui suivent l'auteur ;
    relation = "following" : les personnes que l'auteur suit.
    """

    template_name = "accounts/follow_list.html"
    context_object_name = "follows"
    paginate_by = 20
    relation = "followers"

    def get_queryset(self):
        self.author = get_object_or_404(
            # select_related("profile") : l'avatar de l'auteur est affiché en haut de la liste.
            with_follow_counts(User.objects.select_related("profile")),
            username=self.kwargs["username"],
            is_active=True,
        )
        if self.relation == "followers":
            follows = Follow.objects.filter(following=self.author, follower__is_active=True)
            self.person_field = "follower"
        else:
            follows = Follow.objects.filter(follower=self.author, following__is_active=True)
            self.person_field = "following"
        # Les personnes listées et leurs avatars sont chargés par jointure (pas de N+1).
        return follows.select_related(f"{self.person_field}__profile").order_by("-created_at", "-pk")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["author"] = self.author
        context["relation"] = self.relation
        # Couples (personne, date de l'abonnement) : l'abonné ou l'auteur suivi selon la page.
        context["people"] = [
            (getattr(follow, self.person_field), follow.created_at) for follow in context["follows"]
        ]
        return context


@require_POST
def toggle_follow(request, username):
    """Suivre / ne plus suivre un auteur (bascule).

    - Appelée par fetch (follow.js) : répond en JSON, sans recharger la page.
    - Appelée par le formulaire sans JavaScript : redirige vers la page de l'auteur.
    """
    author = get_object_or_404(User, username=username, is_active=True)
    profile_url = reverse("profile_detail", args=[author.username])

    if not request.user.is_authenticated:
        if is_fetch_request(request):
            login_url = f"{resolve_url(settings.LOGIN_URL)}?{urlencode({'next': profile_url})}"
            return JsonResponse(
                {"error": "Connectez-vous pour suivre cet auteur.", "login_url": login_url},
                status=401,
            )
        return redirect_to_login(profile_url)

    if author == request.user:
        # La contrainte prevent_self_follow l'interdit aussi en base : on répond
        # proprement avant d'y arriver.
        message = "Vous ne pouvez pas vous suivre vous-même."
        if is_fetch_request(request):
            return JsonResponse({"error": message}, status=400)
        messages.error(request, message)
        return redirect(profile_url)

    # get_or_create gère aussi le double clic simultané grâce à la contrainte unique_follow.
    follow, created = Follow.objects.get_or_create(follower=request.user, following=author)
    if not created:
        follow.delete()
    following = created
    followers_count = Follow.objects.filter(following=author, follower__is_active=True).count()

    if is_fetch_request(request):
        return JsonResponse({"following": following, "followers_count": followers_count})

    # Fonctionnement de secours sans JavaScript.
    if following:
        messages.success(request, f"Vous suivez maintenant {author.username}.")
    else:
        messages.info(request, f"Vous ne suivez plus {author.username}.")
    return redirect(profile_url)
