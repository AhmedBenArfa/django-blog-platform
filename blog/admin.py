from django.contrib import admin
from django.db.models import Count
from django.utils.text import Truncator

from .models import Article, Comment, Like


class CommentInline(admin.TabularInline):
    """Affiche les commentaires directement dans la fiche d'un article."""

    model = Comment
    extra = 0
    fields = ("author", "content", "created_at")
    readonly_fields = ("created_at",)
    raw_id_fields = ("author",)


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "status", "likes_count", "comments_count", "created_at")
    list_filter = ("status", "created_at", "author")
    search_fields = ("title", "content", "author__username")
    list_select_related = ("author",)
    # Le slug est généré automatiquement : on l'affiche sans permettre de le modifier.
    readonly_fields = ("slug", "created_at", "updated_at")
    raw_id_fields = ("author",)
    date_hierarchy = "created_at"
    inlines = [CommentInline]

    def get_queryset(self, request):
        # Les compteurs sont calculés en une seule requête (évite le N+1).
        return super().get_queryset(request).annotate(
            likes_total=Count("likes", distinct=True),
            comments_total=Count("comments", distinct=True),
        )

    @admin.display(description="j'aime", ordering="likes_total")
    def likes_count(self, obj):
        return obj.likes_total

    @admin.display(description="commentaires", ordering="comments_total")
    def comments_count(self, obj):
        return obj.comments_total


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("short_content", "author", "article", "created_at")
    list_filter = ("created_at",)
    search_fields = ("content", "author__username", "article__title")
    list_select_related = ("author", "article")
    raw_id_fields = ("article", "author")

    @admin.display(description="contenu")
    def short_content(self, obj):
        return Truncator(obj.content).chars(60)


@admin.register(Like)
class LikeAdmin(admin.ModelAdmin):
    list_display = ("user", "article", "created_at")
    list_filter = ("created_at",)
    search_fields = ("user__username", "article__title")
    list_select_related = ("user", "article")
    raw_id_fields = ("user", "article")
