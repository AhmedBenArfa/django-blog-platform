from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.views import redirect_to_login
from django.contrib.messages.views import SuccessMessageMixin
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, resolve_url
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView
from django.views.generic.edit import FormMixin

from accounts.models import Follow

from .forms import ArticleForm, CommentForm
from .models import Article, Comment, Like
from .search import search_articles


class ArticleListView(ListView):
    """Page d'accueil : articles publiés, du plus récent au plus ancien."""

    template_name = "blog/article_list.html"
    context_object_name = "articles"
    paginate_by = 6

    def get_queryset(self):
        # order_by explicite : Django n'applique pas Meta.ordering aux requêtes
        # agrégées (GROUP BY), et la pagination exige un ordre stable.
        return (
            Article.objects.published()
            .select_related("author__profile")  # auteur et son avatar en une jointure
            .with_counts()
            .order_by("-created_at", "-pk")
        )


class SearchView(ListView):
    """Recherche dans le titre et le contenu des articles publiés (sans tenir compte des accents)."""

    template_name = "blog/search.html"
    context_object_name = "articles"
    paginate_by = 6

    def get_queryset(self):
        self.query = self.request.GET.get("q", "").strip()[:100]
        articles = (
            Article.objects.published()
            .select_related("author__profile")
            .with_counts()
            .order_by("-created_at", "-pk")
        )
        return search_articles(articles, self.query)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["query"] = self.query
        return context


class FeedView(LoginRequiredMixin, ListView):
    """Fil « Mes abonnements » : articles publiés des auteurs que l'utilisateur suit."""

    template_name = "blog/feed.html"
    context_object_name = "articles"
    paginate_by = 6

    def get_queryset(self):
        # Sous-requête : identifiants des auteurs suivis par l'utilisateur connecté.
        followed_authors = Follow.objects.filter(follower=self.request.user).values("following")
        return (
            Article.objects.published()
            .filter(author__in=followed_authors)
            .select_related("author__profile")
            .with_counts()
            .order_by("-created_at", "-pk")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Pour adapter le message quand le fil est vide.
        context["following_count"] = Follow.objects.filter(follower=self.request.user).count()
        return context


class MyArticlesView(LoginRequiredMixin, ListView):
    """Tous les articles de l'utilisateur connecté, brouillons compris."""

    template_name = "blog/my_articles.html"
    context_object_name = "articles"
    paginate_by = 10

    def get_queryset(self):
        return (
            Article.objects.filter(author=self.request.user)
            .with_counts()
            .order_by("-created_at", "-pk")
        )


class ArticleDetailView(FormMixin, DetailView):
    """Détail d'un article et ajout d'un commentaire.

    GET affiche l'article, ses commentaires et le formulaire ; POST ajoute un
    commentaire. En cas d'erreur, la même page est réaffichée avec les erreurs
    et le texte saisi (schéma « FormMixin + DetailView » de la documentation Django).
    """

    template_name = "blog/article_detail.html"
    context_object_name = "article"
    form_class = CommentForm

    def get_queryset(self):
        # Le brouillon d'un autre auteur est absent de ce queryset : DetailView
        # renvoie alors une 404, sans révéler que l'article existe.
        user = self.request.user
        return (
            Article.objects.visible_to(user)
            .select_related("author__profile")
            .with_counts()
            .with_user_like(user)
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Auteurs chargés par jointure : une seule requête, quel que soit le nombre de commentaires.
        context["comments"] = self.object.comments.select_related("author__profile")
        return context

    def post(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            # Après connexion, on revient sur l'article (et non sur une URL de POST).
            return redirect_to_login(request.path)
        self.object = self.get_object()  # 404 si l'article n'est pas visible
        form = self.get_form()
        if form.is_valid():
            return self.form_valid(form)
        return self.form_invalid(form)

    def form_valid(self, form):
        # Article et auteur sont imposés par le serveur, jamais lus dans la requête.
        form.instance.article = self.object
        form.instance.author = self.request.user
        comment = form.save()
        messages.success(self.request, "Votre commentaire a été publié.")
        return redirect(f"{self.object.get_absolute_url()}#comment-{comment.pk}")


class CommentDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    """Suppression d'un commentaire, par son auteur ou par l'auteur de l'article."""

    # Pas de page de confirmation : le bouton envoie directement un POST
    # (après une confirmation JavaScript). Un GET renvoie une erreur 405.
    http_method_names = ["post"]

    def get_queryset(self):
        # Les commentaires d'un brouillon invisible pour l'utilisateur donnent une 404.
        visible_articles = Article.objects.visible_to(self.request.user)
        return Comment.objects.filter(article__in=visible_articles).select_related("article")

    def test_func(self):
        comment = self.get_object()
        user = self.request.user
        return user == comment.author or user == comment.article.author

    def get_success_url(self):
        return f"{self.object.article.get_absolute_url()}#comments"

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Le commentaire a été supprimé.")
        return response


class ArticleCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    model = Article
    form_class = ArticleForm
    template_name = "blog/article_form.html"
    success_message = "Votre article « %(title)s » a bien été enregistré."

    def form_valid(self, form):
        # L'auteur est toujours l'utilisateur connecté.
        form.instance.author = self.request.user
        return super().form_valid(form)
    # Après l'enregistrement, CreateView redirige vers article.get_absolute_url().


class AuthorRequiredMixin(UserPassesTestMixin):
    """Réservé à l'auteur de l'article : un autre utilisateur connecté reçoit une 403."""

    def get_queryset(self):
        # Même règle de visibilité que le détail : le brouillon d'un autre donne une 404.
        return Article.objects.visible_to(self.request.user)

    def test_func(self):
        return self.get_object().author == self.request.user


class ArticleUpdateView(LoginRequiredMixin, AuthorRequiredMixin, SuccessMessageMixin, UpdateView):
    form_class = ArticleForm
    template_name = "blog/article_form.html"
    success_message = "L'article « %(title)s » a bien été modifié."


class ArticleDeleteView(LoginRequiredMixin, AuthorRequiredMixin, DeleteView):
    """GET affiche la page de confirmation, POST supprime l'article."""

    template_name = "blog/article_confirm_delete.html"
    context_object_name = "article"
    success_url = reverse_lazy("my_articles")

    def form_valid(self, form):
        title = self.object.title
        response = super().form_valid(form)
        messages.success(self.request, f"L'article « {title} » a été supprimé.")
        return response


def is_fetch_request(request):
    """Vrai pour les requêtes envoyées par likes.js (et non par un formulaire classique)."""
    return request.headers.get("X-Requested-With") == "XMLHttpRequest"


@require_POST
def toggle_like(request, slug):
    """Aime / n'aime plus un article (bascule).

    - Appelée par fetch (likes.js) : répond en JSON, sans recharger la page.
    - Appelée par le formulaire sans JavaScript : redirige vers l'article.
    """
    # Seuls les articles publiés peuvent être aimés : un brouillon donne une 404,
    # y compris pour son auteur.
    article = get_object_or_404(Article.objects.published(), slug=slug)
    article_url = article.get_absolute_url()

    if not request.user.is_authenticated:
        # Une redirection serait suivie en silence par fetch : on répond 401 avec
        # l'adresse de connexion, et le script y envoie l'utilisateur.
        if is_fetch_request(request):
            login_url = f"{resolve_url(settings.LOGIN_URL)}?{urlencode({'next': article_url})}"
            return JsonResponse(
                {"error": "Connectez-vous pour aimer cet article.", "login_url": login_url},
                status=401,
            )
        return redirect_to_login(article_url)

    # get_or_create gère aussi le double clic simultané : la contrainte unique_like
    # empêche le doublon, et Django relit alors le « j'aime » existant.
    like, created = Like.objects.get_or_create(user=request.user, article=article)
    if not created:
        like.delete()
    liked = created
    likes_count = article.likes.count()

    if is_fetch_request(request):
        return JsonResponse({"liked": liked, "likes_count": likes_count})

    # Fonctionnement de secours sans JavaScript.
    if liked:
        messages.success(request, "Vous aimez cet article.")
    else:
        messages.info(request, "Vous n'aimez plus cet article.")
    return redirect(f"{article_url}#like")
