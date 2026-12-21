# Phase 3 — Authentification

[← Sommaire de la documentation](README.md)

## 1. Objectif de la phase

Permettre aux visiteurs de créer un compte, de se connecter et de se déconnecter, en s'appuyant au maximum sur les outils fournis par Django :

- inscription avec un formulaire étendu de `UserCreationForm` (e-mail obligatoire et unique, prénom, nom) ;
- connexion automatique juste après l'inscription ;
- connexion avec retour vers la page demandée ;
- déconnexion sécurisée, uniquement en POST ;
- formulaires mis en forme avec Bootstrap grâce à crispy-forms ;
- barre de navigation qui change selon que l'utilisateur est connecté ou non.

## 2. Fichiers créés ou modifiés

| Fichier | Rôle |
|---|---|
| `accounts/forms.py` | `SignUpForm` : formulaire d'inscription. |
| `accounts/views.py` | `SignUpView`, `SignInView`, `SignOutView`. |
| `accounts/urls.py` | Routes `inscription/`, `connexion/`, `deconnexion/`. |
| `config/urls.py` | Branche les routes des comptes sous le préfixe `comptes/`. |
| `templates/accounts/signup.html`, `login.html` | Pages d'inscription et de connexion (cartes Bootstrap). |
| `templates/base.html` | Barre de navigation : liens Connexion / Inscription, ou nom d'utilisateur et bouton Déconnexion. |
| `accounts/tests.py` | Tests de l'inscription, de la connexion, de la déconnexion et de la barre de navigation. |

## 3. Explication du code

### Le formulaire d'inscription (`accounts/forms.py`)

```python
class SignUpForm(UserCreationForm):
    email = forms.EmailField(label="Adresse e-mail",
                             help_text="Elle ne sera pas affichée publiquement.")
    first_name = forms.CharField(label="Prénom", max_length=150, required=False)
    last_name = forms.CharField(label="Nom", max_length=150, required=False)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email", "first_name", "last_name")
```

- On hérite de `UserCreationForm`, qui gère déjà le nom d'utilisateur, les deux champs de mot de passe, leur comparaison, les règles de robustesse et le hachage du mot de passe.
- Redéclarer `email` le rend **obligatoire** : dans le modèle `User`, il est facultatif.
- `Meta(UserCreationForm.Meta)` reprend la configuration du parent et ajoute nos champs.

```python
def clean_email(self):
    email = User.objects.normalize_email(self.cleaned_data["email"])
    if User.objects.filter(email__iexact=email).exists():
        raise forms.ValidationError("Un compte utilise déjà cette adresse e-mail.")
    return email
```

- Django appelle automatiquement `clean_<nom_du_champ>()` pendant la validation.
- `normalize_email` met le nom de domaine en minuscules.
- `email__iexact` compare sans tenir compte de la casse : `Alice@Exemple.com` et `alice@exemple.com` sont la même adresse.
- L'erreur s'affiche sous le champ e-mail, et le compte n'est pas créé.

### L'inscription (`accounts/views.py`)

```python
class SignUpView(CreateView):
    form_class = SignUpForm
    template_name = "accounts/signup.html"
    success_url = reverse_lazy("home")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:       # déjà connecté : rien à faire ici
            return redirect("home")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)      # enregistre l'utilisateur dans self.object
        login(self.request, self.object)         # ouvre la session
        messages.success(self.request, f"Bienvenue {self.object.username} ! ...")
        return response
```

- `CreateView` affiche le formulaire en GET et, en POST, valide puis enregistre.
- `dispatch()` est appelée avant toute méthode (GET ou POST) : c'est le bon endroit pour écarter un utilisateur déjà connecté.
- `form_valid()` est appelée seulement si le formulaire est valide. On laisse le parent enregistrer, puis on connecte l'utilisateur, ce qui lui évite de ressaisir son mot de passe.
- `reverse_lazy` (et non `reverse`) : l'attribut de classe est évalué au chargement du module, avant que les routes ne soient prêtes.

### Connexion et déconnexion (`accounts/views.py`)

```python
class SignInView(SuccessMessageMixin, LoginView):
    template_name = "accounts/login.html"
    redirect_authenticated_user = True          # déjà connecté => redirection
    success_message = "Bonjour %(username)s, vous êtes connecté."

class SignOutView(LogoutView):
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        messages.info(request, "Vous êtes déconnecté. À bientôt !")
        return response
```

- `LoginView` gère tout : formulaire, vérification du mot de passe, ouverture de session, redirection vers `LOGIN_REDIRECT_URL` ou vers la page demandée (`next`).
- `SuccessMessageMixin` remplit `%(username)s` avec les données du formulaire.
- Depuis Django 5, `LogoutView` n'accepte que **POST**. Un lien `<a>` ne suffit plus : il faut un formulaire.

### Routes (`accounts/urls.py`, `config/urls.py`)

```python
path("comptes/", include("accounts.urls")),                                # config/urls.py

path("inscription/", views.SignUpView.as_view(), name="signup"),           # accounts/urls.py
path("connexion/", views.SignInView.as_view(), name="login"),
path("deconnexion/", views.SignOutView.as_view(), name="logout"),
```

Les adresses sont en français, comme l'interface. Les noms de routes restent en anglais, comme le reste du code. `LOGIN_URL = "login"` (dans `settings.py`) désigne cette route par son nom.

### Templates

```django
<form method="post" novalidate>
    {% csrf_token %}
    {{ form|crispy }}
    <input type="hidden" name="next" value="{{ next }}">
    <button type="submit" class="btn btn-primary w-100">Se connecter</button>
</form>
```

- `{% csrf_token %}` ajoute un jeton secret : Django refuse un POST sans ce jeton, ce qui bloque les formulaires envoyés depuis un autre site.
- `{{ form|crispy }}` produit les champs avec les classes Bootstrap, les libellés, les aides et les erreurs.
- `novalidate` désactive la validation du navigateur : les erreurs viennent toutes de Django, en français et toujours au même format.
- Le champ caché `next` conserve la page demandée avant la connexion.

```django
{% if user.is_authenticated %}
    <form method="post" action="{% url 'logout' %}" class="d-inline">
        {% csrf_token %}
        <button type="submit" class="btn btn-outline-light btn-sm">Déconnexion</button>
    </form>
{% else %}
    <a class="nav-link" href="{% url 'login' %}">Connexion</a>
    <a class="btn btn-primary btn-sm" href="{% url 'signup' %}">Inscription</a>
{% endif %}
```

La variable `user` est disponible dans tous les templates grâce au processeur de contexte `auth`. Pour un visiteur, c'est un utilisateur anonyme, et `is_authenticated` vaut `False`.

## 4. Notions Django expliquées simplement

- **`UserCreationForm`** : le formulaire d'inscription de Django, qui hache le mot de passe (algorithme PBKDF2 par défaut) : le mot de passe en clair n'est jamais stocké.
- **Validation de formulaire** : `is_valid()` lance les `clean_<champ>()` puis `clean()`. Les erreurs sont rattachées aux champs et affichées dans le template.
- **Session** : après `login()`, Django enregistre l'identifiant de l'utilisateur côté serveur et envoie un cookie de session au navigateur.
- **`LoginView` / `LogoutView`** : des vues prêtes à l'emploi qu'on personnalise par des attributs (`template_name`, `redirect_authenticated_user`) ou par héritage.
- **Protection CSRF** : un jeton aléatoire lié à la session, à renvoyer avec chaque POST. Un site malveillant ne peut pas le connaître.
- **Redirection `next`** : après la connexion, on revient à la page demandée. Django vérifie que l'adresse appartient au site (pas de redirection vers un site externe).
- **crispy-forms** : un filtre qui rend un formulaire Django avec le balisage Bootstrap 5.

## 5. Commandes PowerShell

| Commande | Ce qu'elle fait | Résultat attendu |
|---|---|---|
| `python manage.py runserver` | Démarre le serveur. | Le site est accessible sur <http://127.0.0.1:8000/>. |
| `python manage.py test accounts -v 2` | Lance les tests de l'application `accounts` en affichant chaque test. | Chaque test suivi de `ok`, puis `OK`. |
| `python manage.py test` | Lance tous les tests. | `OK` (46 tests à la fin de cette phase). |
| `python manage.py shell -c "from django.contrib.auth.models import User; print(User.objects.values_list('username', 'email'))"` | Affiche les comptes enregistrés. | La liste des couples (nom d'utilisateur, e-mail). |

## 6. Comment voir le résultat

1. Ouvrir <http://127.0.0.1:8000/> sans être connecté : la barre de navigation affiche **Connexion** et **Inscription**.
2. Cliquer sur **Inscription** (<http://127.0.0.1:8000/comptes/inscription/>) et essayer :
   - deux mots de passe différents → erreur sous « Confirmation du mot de passe » ;
   - le mot de passe `12345678` → erreurs « trop courant » et « entièrement numérique » ;
   - un e-mail vide → « Ce champ est obligatoire. ».
3. Remplir correctement le formulaire : on arrive sur l'accueil, avec l'alerte verte « Bienvenue … ! Votre compte a bien été créé. ». La barre affiche le nom d'utilisateur et le bouton **Déconnexion**.
4. Ouvrir à nouveau <http://127.0.0.1:8000/comptes/inscription/> : on est renvoyé vers l'accueil, puisqu'on est déjà connecté.
5. Cliquer sur **Déconnexion** : alerte « Vous êtes déconnecté. À bientôt ! ».
6. Saisir directement l'adresse <http://127.0.0.1:8000/comptes/deconnexion/> dans le navigateur (requête GET) : erreur **405** (méthode non autorisée).
7. Se réinscrire avec le même e-mail écrit en majuscules : erreur « Un compte utilise déjà cette adresse e-mail. ».
8. Se connecter avec un mauvais mot de passe : message d'erreur général, sans préciser si c'est le nom ou le mot de passe qui est faux.
9. Dans *Comptes › Profils* de l'administration : le nouveau compte a bien son profil.

## 7. Tests de la phase

Fichier : `accounts/tests.py`.

| Classe | Ce qu'elle vérifie |
|---|---|
| `SignUpTests` | Affichage du formulaire avec jeton CSRF ; création du compte avec profil et connexion automatique ; e-mail obligatoire ; e-mail déjà utilisé refusé (sans tenir compte des majuscules) ; mots de passe différents refusés ; redirection d'un utilisateur déjà connecté. |
| `LoginLogoutTests` | Connexion réussie avec message ; respect du paramètre `next` ; refus d'une adresse `next` externe ; échec avec un mauvais mot de passe ; redirection d'un utilisateur déjà connecté ; déconnexion refusée en GET (405) ; déconnexion en POST avec message. |
| `NavbarTests` | Liens Connexion et Inscription pour un visiteur ; nom d'utilisateur et formulaire de déconnexion pour un utilisateur connecté. |

Deux outils de test utilisés :

- `self.client.post(url, données, follow=True)` suit les redirections, ce qui permet de vérifier le message affiché sur la page d'arrivée ;
- `self.client.session["_auth_user_id"]` indique quel utilisateur est connecté.

```powershell
python manage.py test accounts.tests.SignUpTests accounts.tests.LoginLogoutTests -v 2
```

## 8. Questions possibles à l'oral

**Pourquoi la déconnexion se fait-elle en POST ?**
Une requête GET ne doit jamais modifier l'état du serveur. Avec un lien GET, une simple image `<img src=".../deconnexion/">` placée sur un autre site déconnecterait l'utilisateur. Le POST, protégé par le jeton CSRF, empêche cela. Django 5 l'impose d'ailleurs.

**Comment les mots de passe sont-ils stockés ?**
Jamais en clair. Django stocke un hachage PBKDF2 avec un sel aléatoire et un grand nombre d'itérations. À la connexion, il hache le mot de passe saisi et compare les deux hachages.

**Pourquoi l'unicité de l'e-mail est-elle vérifiée dans le formulaire et pas en base ?**
Le modèle `User` intégré n'impose pas l'unicité de l'e-mail, et le modifier demanderait un modèle utilisateur personnalisé dès le début du projet. La vérification dans le formulaire couvre l'inscription. Une contrainte en base serait plus forte, mais demanderait de remplacer le modèle `User`.

**Que se passe-t-il si un pirate met `?next=https://site-malveillant.com` dans l'adresse de connexion ?**
`LoginView` vérifie que l'adresse de redirection appartient au site. Sinon, elle redirige vers `LOGIN_REDIRECT_URL`. Un test le vérifie (`test_login_ignores_external_next`).

**À quoi sert le jeton CSRF ?**
Il prouve que le formulaire a été envoyé depuis notre site. Un site tiers peut faire envoyer un formulaire par le navigateur de la victime (avec ses cookies), mais il ne connaît pas le jeton : Django rejette alors la requête avec une erreur 403.

**Pourquoi connecter l'utilisateur automatiquement après l'inscription ?**
Pour le confort : il vient de saisir son mot de passe deux fois. `login()` ouvre directement sa session.
