from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.files.uploadedfile import UploadedFile
from django.db import transaction

from .models import Profile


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


# Taille maximale d'un avatar : au-delà, l'image est refusée avant d'être enregistrée.
MAX_AVATAR_SIZE = 2 * 1024 * 1024  # 2 Mo


class ProfileForm(forms.ModelForm):
    """Modification du profil : prénom et nom (modèle User), biographie et avatar (modèle Profile).

    Un seul formulaire et un seul bouton « Enregistrer » : save() met à jour les
    deux modèles dans la même transaction. Le nom d'utilisateur et l'e-mail ne
    font pas partie du formulaire : ils ne sont pas modifiables.
    """

    # Champs du modèle User, déclarés à la main (ils n'appartiennent pas à Profile).
    first_name = forms.CharField(label="Prénom", max_length=150, required=False)
    last_name = forms.CharField(label="Nom", max_length=150, required=False)

    bio = forms.CharField(
        label="Biographie",
        required=False,
        max_length=500,
        widget=forms.Textarea(attrs={"rows": 4, "placeholder": "Quelques mots sur vous…"}),
        help_text="Facultative, 500 caractères au maximum. Elle est visible sur votre page publique.",
    )

    class Meta:
        model = Profile
        fields = ("bio", "avatar")
        help_texts = {
            "avatar": "Facultatif. Image JPEG, PNG… de 2 Mo au maximum.",
        }

    # Ordre d'affichage : identité d'abord, puis le profil.
    field_order = ["first_name", "last_name", "bio", "avatar"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Préremplit le prénom et le nom avec les valeurs actuelles de l'utilisateur.
        user = self.instance.user
        self.fields["first_name"].initial = user.first_name
        self.fields["last_name"].initial = user.last_name

    def save(self, commit=True):
        profile = super().save(commit=False)
        user = profile.user
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        if commit:
            # Tout ou rien : si l'enregistrement du profil échoue, le prénom et
            # le nom ne sont pas modifiés non plus.
            with transaction.atomic():
                user.save(update_fields=["first_name", "last_name"])
                profile.save()
        return profile

    def clean_avatar(self):
        avatar = self.cleaned_data.get("avatar")
        # Seul un nouveau fichier envoyé (UploadedFile) est vérifié : un avatar déjà
        # enregistré, ou retiré (False), n'a pas à l'être.
        if isinstance(avatar, UploadedFile) and avatar.size > MAX_AVATAR_SIZE:
            raise forms.ValidationError("L'image est trop lourde (2 Mo au maximum).")
        return avatar
