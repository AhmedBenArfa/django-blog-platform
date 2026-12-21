from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.messages.views import SuccessMessageMixin
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView

from .forms import SignUpForm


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
