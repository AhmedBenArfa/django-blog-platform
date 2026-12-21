from django import forms

from .models import Article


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
