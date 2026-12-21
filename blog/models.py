from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils.text import slugify


class ArticleQuerySet(models.QuerySet):
    """Requêtes réutilisables sur les articles (Article.objects.published(), etc.)."""

    def published(self):
        return self.filter(status=Article.Status.PUBLISHED)

    def visible_to(self, user):
        """Articles publiés, plus les brouillons de l'utilisateur s'il est connecté."""
        if user.is_authenticated:
            return self.filter(models.Q(status=Article.Status.PUBLISHED) | models.Q(author=user))
        return self.published()

    def with_counts(self):
        """Ajoute likes_count et comments_count en une seule requête (évite le N+1)."""
        return self.annotate(
            likes_count=models.Count("likes", distinct=True),
            comments_count=models.Count("comments", distinct=True),
        )

    def with_user_like(self, user):
        """Ajoute user_has_liked (booléen) : l'utilisateur aime-t-il déjà l'article ?

        Calculé par une sous-requête EXISTS dans la même requête SQL que l'article.
        """
        if not user.is_authenticated:
            return self.annotate(user_has_liked=models.Value(False))
        return self.annotate(
            user_has_liked=models.Exists(
                Like.objects.filter(article=models.OuterRef("pk"), user=user)
            )
        )


class Article(models.Model):
    """Article de blog rédigé par un utilisateur."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Brouillon"
        PUBLISHED = "published", "Publié"

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="articles",
        verbose_name="auteur",
    )
    title = models.CharField("titre", max_length=200)
    # blank=True : le slug n'est pas saisi, il est calculé dans save().
    slug = models.SlugField("slug", max_length=200, unique=True, blank=True)
    content = models.TextField("contenu")
    cover_image = models.ImageField("image de couverture", upload_to="covers/", blank=True)
    status = models.CharField(
        "statut",
        max_length=10,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    created_at = models.DateTimeField("créé le", auto_now_add=True)
    updated_at = models.DateTimeField("modifié le", auto_now=True)

    objects = ArticleQuerySet.as_manager()

    class Meta:
        verbose_name = "article"
        verbose_name_plural = "articles"
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        # Le slug n'est calculé qu'à la création : modifier le titre ensuite
        # ne casse donc pas les liens déjà partagés.
        if not self.slug:
            self.slug = self._generate_unique_slug()
        super().save(*args, **kwargs)

    def _generate_unique_slug(self):
        """Construit un slug unique à partir du titre : « titre », « titre-2 », « titre-3 »…"""
        max_length = self._meta.get_field("slug").max_length
        # slugify supprime les accents (« Été » → « ete ») ; un titre sans aucun
        # caractère latin donnerait une chaîne vide, d'où la valeur de secours.
        base = slugify(self.title)[:max_length].strip("-") or "article"

        slug = base
        counter = 2
        while Article.objects.filter(slug=slug).exclude(pk=self.pk).exists():
            suffix = f"-{counter}"
            # On raccourcit la base pour que le slug suffixé tienne dans max_length.
            slug = f"{base[: max_length - len(suffix)].rstrip('-')}{suffix}"
            counter += 1
        return slug

    def get_absolute_url(self):
        return reverse("article_detail", kwargs={"slug": self.slug})

    @property
    def is_published(self):
        return self.status == self.Status.PUBLISHED


class Comment(models.Model):
    """Commentaire laissé sous un article."""

    article = models.ForeignKey(
        Article,
        on_delete=models.CASCADE,
        related_name="comments",
        verbose_name="article",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        verbose_name="auteur",
    )
    content = models.TextField("contenu")
    created_at = models.DateTimeField("créé le", auto_now_add=True)

    class Meta:
        verbose_name = "commentaire"
        verbose_name_plural = "commentaires"
        # Ordre chronologique : la conversation se lit de haut en bas.
        ordering = ["created_at"]

    def __str__(self):
        return f"Commentaire de {self.author} sur « {self.article} »"


class Like(models.Model):
    """« J'aime » d'un utilisateur sur un article."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        verbose_name="utilisateur",
    )
    article = models.ForeignKey(
        Article,
        on_delete=models.CASCADE,
        related_name="likes",
        verbose_name="article",
    )
    created_at = models.DateTimeField("créé le", auto_now_add=True)

    class Meta:
        verbose_name = "j'aime"
        verbose_name_plural = "j'aime"
        constraints = [
            # Un utilisateur ne peut aimer un article qu'une seule fois.
            models.UniqueConstraint(fields=["user", "article"], name="unique_like"),
        ]

    def __str__(self):
        return f"{self.user} aime « {self.article} »"
