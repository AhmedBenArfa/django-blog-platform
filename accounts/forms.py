from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User


class SignUpForm(UserCreationForm):
    """Formulaire d'inscription : UserCreationForm enrichi d'un e-mail obligatoire."""

    email = forms.EmailField(
        label="Adresse e-mail",
        help_text="Elle ne sera pas affichée publiquement.",
    )
    first_name = forms.CharField(label="Prénom", max_length=150, required=False)
    last_name = forms.CharField(label="Nom", max_length=150, required=False)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email", "first_name", "last_name")

    def clean_email(self):
        # Le modèle User n'impose pas l'unicité de l'e-mail : on la vérifie ici,
        # sans tenir compte des majuscules (Alice@x.tn = alice@x.tn).
        email = User.objects.normalize_email(self.cleaned_data["email"])
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Un compte utilise déjà cette adresse e-mail.")
        return email
