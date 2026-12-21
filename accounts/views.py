from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import User
from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, ListView, UpdateView

from blog.models import Article

from .forms import ProfileForm, SignUpForm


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


class ProfileDetailView(ListView):
    """Page publique d'un auteur : profil, statistiques et articles publiés (paginés)."""

    template_name = "accounts/profile_detail.html"
    context_object_name = "articles"
    paginate_by = 6

    def get_author(self):
        # Une seule requête pour l'auteur, son profil et ses trois compteurs.
        published = Q(articles__status=Article.Status.PUBLISHED)
        queryset = User.objects.select_related("profile").annotate(
            followers_count=Count("followers", distinct=True),
            following_count=Count("following", distinct=True),
            published_count=Count("articles", filter=published, distinct=True),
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
