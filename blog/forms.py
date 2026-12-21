from django import forms

from .models import Article, Comment


class ArticleForm(forms.ModelForm):
    """Création et édition d'un article. L'auteur est fixé par la vue, jamais par le formulaire."""

    class Meta:
        model = Article
        fields = ("title", "content", "cover_image", "status")
        widgets = {
            "content": forms.Textarea(attrs={"rows": 14}),
        }
        help_texts = {
            "status": "Un brouillon n'est visible que par vous.",
            "cover_image": "Facultative. Formats d'image courants (JPEG, PNG…).",
        }


class CommentForm(forms.ModelForm):
    """Ajout d'un commentaire : seul le texte est saisi, l'article et l'auteur sont fixés par la vue."""

    # Champ redéclaré pour limiter la longueur (le modèle utilise un TextField sans limite).
    # strip=True (par défaut) : un commentaire composé uniquement d'espaces est considéré vide.
    content = forms.CharField(
        label="Votre commentaire",
        max_length=2000,
        widget=forms.Textarea(attrs={"rows": 3, "placeholder": "Écrivez votre commentaire…"}),
    )

    class Meta:
        model = Comment
        fields = ("content",)
