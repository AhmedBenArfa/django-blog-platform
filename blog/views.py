from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .forms import ArticleForm
from .models import Article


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


class ArticleDetailView(DetailView):
    template_name = "blog/article_detail.html"
    context_object_name = "article"

    def get_queryset(self):
        # Le brouillon d'un autre auteur est absent de ce queryset : DetailView
        # renvoie alors une 404, sans révéler que l'article existe.
        return Article.objects.visible_to(self.request.user).select_related("author").with_counts()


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
