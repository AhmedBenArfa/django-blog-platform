from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.views import redirect_to_login
from django.contrib.messages.views import SuccessMessageMixin
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView
from django.views.generic.edit import FormMixin

from .forms import ArticleForm, CommentForm
from .models import Article, Comment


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
            .select_related("author")
            .with_counts()
            .order_by("-created_at", "-pk")
        )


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
        return Article.objects.visible_to(self.request.user).select_related("author").with_counts()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Auteurs chargés par jointure : une seule requête, quel que soit le nombre de commentaires.
        context["comments"] = self.object.comments.select_related("author")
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
