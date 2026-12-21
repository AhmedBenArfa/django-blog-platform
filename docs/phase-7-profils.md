# Phase 7 — Profils

[← Sommaire de la documentation](README.md)

## 1. Objectif de la phase

Donner à chaque utilisateur une page publique et lui permettre de la personnaliser :

- une **page publique d'auteur** : avatar, nom, date d'inscription, biographie, nombre d'articles publiés, d'abonnés et d'abonnements, et la liste paginée de ses articles publiés ;
- la **modification de son propre profil** : prénom, nom, biographie et avatar, sur une seule page avec un seul bouton « Enregistrer » (le nom d'utilisateur et l'e-mail ne sont pas modifiables) ;
- l'affichage des **avatars** partout où apparaît un auteur (barre de navigation, cartes d'articles, page d'un article, commentaires), avec des liens vers les pages d'auteurs ;
- le **nettoyage des fichiers d'avatars** remplacés, retirés ou orphelins, sur le modèle des images de couverture de la phase 4.

## 2. Fichiers créés ou modifiés

| Fichier | Rôle |
|---|---|
| `accounts/forms.py` | Nouveau `ProfileForm` : prénom et nom (modèle `User`), biographie (500 caractères au maximum) et avatar (2 Mo au maximum) (modèle `Profile`). |
| `accounts/views.py` | Nouvelles vues `ProfileDetailView` (page publique) et `ProfileUpdateView` (modification). |
| `accounts/urls.py` | Nouvelle route `comptes/profil/modifier/` (`profile_edit`). |
| `config/urls.py` | Nouvelle route `auteurs/<nom d'utilisateur>/` (`profile_detail`). |
| `accounts/signals.py` | Suppression des fichiers d'avatars remplacés, retirés ou d'utilisateurs supprimés. |
| `templates/accounts/profile_detail.html` | Page publique d'un auteur. |
| `templates/accounts/profile_form.html` | Formulaire de modification du profil. |
| `templates/includes/avatar.html` | Avatar rond réutilisable (image, ou initiale si l'utilisateur n'a pas d'avatar). |
| `templates/blog/_article_card.html` | Carte d'article partagée par l'accueil et la page d'auteur. |
| `templates/blog/article_list.html` | Utilise la carte partagée. |
| `templates/blog/article_detail.html` | Avatar et lien vers le profil de l'auteur et des commentateurs. |
| `templates/base.html` | Avatar et nom d'utilisateur dans la barre de navigation, avec un lien vers son profil. |
| `blog/views.py` | `select_related("author__profile")` : l'avatar est chargé avec l'auteur. |
| `static/css/style.css` | Styles des avatars et des statistiques du profil, lien cliquable au-dessus d'une carte. |
| `accounts/tests.py` | Tests de la page publique, des liens, de la modification et du nettoyage des avatars. |

Le modèle `Profile` existe depuis la phase 2 : aucune migration n'est nécessaire.

## 3. Explication du code

### La page publique d'un auteur (`accounts/views.py`)

```python
class ProfileDetailView(ListView):
    template_name = "accounts/profile_detail.html"
    context_object_name = "articles"
    paginate_by = 6

    def get_author(self):
        published = Q(articles__status=Article.Status.PUBLISHED)
        queryset = User.objects.select_related("profile").annotate(
            followers_count=Count("followers", distinct=True),
            following_count=Count("following", distinct=True),
            published_count=Count("articles", filter=published, distinct=True),
        )
        return get_object_or_404(queryset, username=self.kwargs["username"], is_active=True)
```

- **Pourquoi une `ListView` et non une `DetailView` ?** La page affiche un utilisateur **et** une liste paginée de ses articles. `ListView` gère la pagination ; l'auteur est chargé à part et ajouté au contexte.
- Une seule requête charge l'utilisateur, son profil (`select_related`) et ses trois compteurs (`annotate`).
- `Count(..., filter=published)` ne compte que les articles publiés : les brouillons ne doivent pas apparaître, même dans un nombre.
- `distinct=True` est indispensable : trois jointures dans la même requête multiplieraient sinon les lignes et fausseraient les compteurs.
- `is_active=True` : un compte désactivé par l'administrateur n'a plus de page publique (404).

```python
    def get_queryset(self):
        self.author = self.get_author()
        return (
            Article.objects.published()
            .filter(author=self.author)
            .select_related("author__profile")
            .with_counts()
            .order_by("-created_at", "-pk")
        )
```

- Seuls les articles **publiés** apparaissent, même quand l'auteur regarde sa propre page : elle est publique. Ses brouillons sont dans « Mes articles ».
- On réutilise le QuerySet de la phase 4 (`published()`, `with_counts()`) et le même tri explicite.
- Résultat : **3 requêtes** quel que soit le nombre d'articles (l'auteur, le nombre total pour la pagination, la page d'articles). Un test le vérifie.

### L'adresse de la page (`config/urls.py`)

```python
path("auteurs/<str:username>/", ProfileDetailView.as_view(), name="profile_detail"),
```

- Le convertisseur `str` accepte tous les caractères sauf `/`. Les noms d'utilisateur Django peuvent contenir `@ . + - _`, ce que `slug` n'accepterait pas. Un test vérifie le cas `jean.dupont@exemple`.
- La route est dans `config/urls.py` pour obtenir une adresse courte et lisible : `/auteurs/alice/`.

### La modification de son profil (`accounts/views.py`)

```python
class ProfileUpdateView(LoginRequiredMixin, SuccessMessageMixin, UpdateView):
    form_class = ProfileForm
    template_name = "accounts/profile_form.html"
    success_message = "Votre profil a été mis à jour."

    def get_object(self, queryset=None):
        return self.request.user.profile          # toujours le profil de l'utilisateur connecté

    def get_success_url(self):
        return reverse("profile_detail", args=[self.request.user.username])
```

- **Aucun identifiant dans l'adresse** (`/comptes/profil/modifier/`) : `get_object()` renvoie toujours le profil de l'utilisateur connecté. Il est donc impossible de modifier le profil d'un autre, même en trafiquant la requête. Il n'y a pas besoin de `UserPassesTestMixin`.
- Après l'enregistrement, l'utilisateur revient sur sa page publique pour voir le résultat.

### Le formulaire (`accounts/forms.py`)

```python
MAX_AVATAR_SIZE = 2 * 1024 * 1024  # 2 Mo

class ProfileForm(forms.ModelForm):
    # Champs du modèle User, déclarés à la main (ils n'appartiennent pas à Profile).
    first_name = forms.CharField(label="Prénom", max_length=150, required=False)
    last_name = forms.CharField(label="Nom", max_length=150, required=False)
    bio = forms.CharField(label="Biographie", required=False, max_length=500, widget=forms.Textarea(...))

    class Meta:
        model = Profile
        fields = ("bio", "avatar")

    field_order = ["first_name", "last_name", "bio", "avatar"]

    def clean_avatar(self):
        avatar = self.cleaned_data.get("avatar")
        if isinstance(avatar, UploadedFile) and avatar.size > MAX_AVATAR_SIZE:
            raise forms.ValidationError("L'image est trop lourde (2 Mo au maximum).")
        return avatar
```

- Le formulaire est un `ModelForm` du **profil**. Le prénom et le nom appartiennent au modèle **User** : ils sont donc déclarés à la main, comme des champs ordinaires, et `field_order` les place en tête.
- `fields = ("bio", "avatar")` : l'utilisateur lié au profil n'est pas modifiable. Le nom d'utilisateur et l'e-mail ne font partie d'aucun champ : ils ne peuvent pas être changés, même en ajoutant ces champs à la main dans la requête.
- La biographie est limitée à 500 caractères dans le formulaire. Le modèle garde un `TextField`, donc la limite peut évoluer sans migration.
- `ImageField` vérifie déjà, avec Pillow, que le fichier est une vraie image. `clean_avatar()` ajoute la **limite de taille**.
```python
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        user = self.instance.user
        self.fields["first_name"].initial = user.first_name      # préremplissage
        self.fields["last_name"].initial = user.last_name

    def save(self, commit=True):
        profile = super().save(commit=False)                     # profil modifié, pas encore enregistré
        user = profile.user
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        if commit:
            with transaction.atomic():                           # tout ou rien
                user.save(update_fields=["first_name", "last_name"])
                profile.save()
        return profile
```

- `__init__()` préremplit le prénom et le nom avec les valeurs actuelles de l'utilisateur.
- `save()` met à jour **les deux modèles**. `UpdateView` appelle `form.save()` comme d'habitude : la vue n'a pas changé.
- `transaction.atomic()` : si l'enregistrement du profil échoue (par exemple une erreur d'écriture de l'avatar), la modification du prénom et du nom est annulée aussi. L'utilisateur ne se retrouve jamais avec une moitié de modification.
- `update_fields=["first_name", "last_name"]` : seules ces deux colonnes sont écrites en base. Le reste de l'utilisateur (mot de passe, e-mail…) n'est pas touché.

- **Pourquoi `isinstance(avatar, UploadedFile)` ?** On ne vérifie que les **nouveaux** fichiers envoyés. Un avatar déjà enregistré a lui aussi un attribut `size`, mais le lire obligerait à accéder au disque, ce qui planterait si le fichier avait disparu. Quand on retire l'avatar avec la case « Effacer », la valeur est `False`.

### L'avatar réutilisable (`templates/includes/avatar.html`)

```django
{% if avatar_user.profile.avatar %}
    <img src="{{ avatar_user.profile.avatar.url }}" alt="" class="avatar rounded-circle"
         style="--avatar-size: {{ size }}px;" width="{{ size }}" height="{{ size }}">
{% else %}
    <span class="avatar avatar-placeholder rounded-circle" style="--avatar-size: {{ size }}px;"
          aria-hidden="true">{{ avatar_user.username|first|upper }}</span>
{% endif %}
```

```django
{% include "includes/avatar.html" with avatar_user=article.author size=28 %}
```

- Un seul fichier pour toutes les tailles (22 px sur une carte, 120 px sur le profil) grâce à `{% include ... with ... %}`.
- La taille passe par une **variable CSS** (`--avatar-size`) : la feuille de style en déduit la largeur, la hauteur et la taille de l'initiale (`calc(var(--avatar-size) * 0.45)`).
- Sans avatar, on affiche l'**initiale** sur un disque de couleur plutôt qu'une image vide.
- `alt=""` et `aria-hidden="true"` : l'avatar est décoratif, car le nom d'utilisateur est toujours écrit à côté. Les lecteurs d'écran ne le lisent pas deux fois.
- **Attention au N+1** : `avatar_user.profile` déclencherait une requête par auteur. C'est pourquoi toutes les listes chargent `select_related("author__profile")`, et les commentaires aussi. Les tests de nombre de requêtes des phases 4 et 5 passent toujours.

### La carte d'article partagée et le lien « étiré » (`templates/blog/_article_card.html`)

```django
<a href="{{ article.get_absolute_url }}" class="stretched-link ...">{{ article.title }}</a>
...
<a href="{% url 'profile_detail' article.author.username %}" class="above-stretched-link ...">
    {% include "includes/avatar.html" with avatar_user=article.author size=22 %}
    {{ article.author.username }}</a>
```

```css
.above-stretched-link {
    position: relative;
    z-index: 2;
}
```

- `stretched-link` (Bootstrap) étend le lien du titre à **toute la carte** grâce à un pseudo-élément placé au-dessus d'elle (`z-index: 1`).
- Un second lien dans la carte (vers l'auteur) serait recouvert et donc inaccessible. `position: relative; z-index: 2` le fait passer au-dessus.
- La carte est utilisée par l'accueil **et** par la page d'auteur : une seule version à maintenir.

### Le nettoyage des avatars (`accounts/signals.py`)

C'est le même principe que pour les images de couverture (phase 4) :

- `pre_save` lit en base le nom de l'avatar actuel avant l'enregistrement ;
- `post_save` programme la suppression de l'ancien fichier s'il a été remplacé ou retiré ;
- `post_delete` programme la suppression du fichier quand le profil est supprimé, c'est-à-dire en cascade avec son utilisateur ;
- la suppression passe toujours par `transaction.on_commit()` : si la transaction est annulée, le fichier reste en place ;
- un fichier encore utilisé par un autre profil n'est jamais supprimé.

## 4. Notions Django expliquées simplement

- **`ListView` avec un objet principal** : on paginate une liste (les articles) et on ajoute un objet (l'auteur) au contexte avec `get_context_data()`.
- **`annotate(Count(..., filter=Q(...)))`** : un compteur conditionnel calculé en SQL, par exemple « nombre d'articles publiés ».
- **`select_related` sur deux niveaux** : `"author__profile"` suit la relation article → auteur → profil en une seule jointure.
- **Convertisseurs d'URL** : `<str:username>` accepte tout sauf `/`, alors que `<slug:...>` n'accepte que lettres, chiffres, tirets et tirets bas.
- **`get_object()` surchargé** : choisir soi-même l'objet modifié par une `UpdateView`, ici le profil de l'utilisateur connecté.
- **`{% include ... with ... %}`** : réutiliser un morceau de template en lui passant des paramètres.
- **`ClearableFileInput`** : le champ fichier par défaut de Django. Il affiche le fichier actuel et une case « Effacer » pour le retirer.
- **Formulaire sur deux modèles** : un `ModelForm` gère un seul modèle. On peut y ajouter des champs ordinaires et surcharger `save()` pour enregistrer aussi un modèle lié.
- **`field_order`** : l'ordre d'affichage des champs d'un formulaire.
- **`transaction.atomic()`** : un bloc « tout ou rien ». Si une erreur survient à l'intérieur, toutes les écritures du bloc sont annulées.
- **`UploadedFile`** : la classe des fichiers qui viennent d'être envoyés dans une requête, par opposition aux fichiers déjà enregistrés (`FieldFile`).

## 5. Commandes PowerShell

| Commande | Ce qu'elle fait | Résultat attendu |
|---|---|---|
| `python manage.py check` | Vérifie la configuration. | `System check identified no issues (0 silenced).` |
| `python manage.py makemigrations --check --dry-run` | Vérifie qu'aucune migration ne manque (le modèle n'a pas changé). | `No changes detected` |
| `python manage.py test accounts -v 2` | Lance les tests de l'application `accounts`, dont ceux des profils. | Chaque test suivi de `ok`. |
| `python manage.py test` | Lance tous les tests. | `OK` (162 tests à la fin de cette phase). |
| `python manage.py runserver` | Démarre le serveur. | Site sur <http://127.0.0.1:8000/>. |
| `Get-ChildItem media\avatars` | Liste les avatars enregistrés. | Les fichiers présents, à comparer avant et après un remplacement. |

## 6. Comment voir le résultat

1. Se connecter en **alice**. Dans la barre de navigation, à côté de son nom, une pastille avec son initiale « A » apparaît. Cliquer dessus : on arrive sur <http://127.0.0.1:8000/auteurs/alice/>.
2. La page affiche « Membre depuis … », « Aucune biographie pour le moment », les statistiques (au singulier pour 0 ou 1 : « 0 abonné ») et les articles publiés d'alice. Ses brouillons n'y sont pas.
3. Cliquer sur **Modifier mon profil**. Le formulaire est prérempli avec le prénom et le nom saisis à l'inscription. Ensuite :
   - modifier le prénom et le nom ;
   - écrire une biographie de deux lignes ;
   - choisir une image comme avatar ;
   - cliquer sur l'unique bouton **Enregistrer**.

   Retour sur la page publique avec le message « Votre profil a été mis à jour. », le nouveau nom complet sous le nom d'utilisateur, l'avatar rond et la biographie avec son retour à la ligne. Le nom d'utilisateur et l'e-mail n'apparaissent pas dans le formulaire : ils ne sont pas modifiables.
4. **Partout** : l'avatar d'alice apparaît dans la barre de navigation, sur ses cartes d'articles à l'accueil, en haut de ses articles et à côté de ses commentaires.
5. **Liens** : à l'accueil, cliquer sur le nom de l'auteur dans une carte mène à son profil ; cliquer ailleurs sur la carte ouvre l'article.
6. **Erreurs** :
   - une biographie de plus de 500 caractères est refusée ;
   - un faux fichier image (un `.txt` renommé en `.png`) est refusé ;
   - une image de plus de 2 Mo est refusée avec « L'image est trop lourde (2 Mo au maximum). ».
7. **Remplacement** : noter le fichier avec `Get-ChildItem media\avatars`, envoyer un autre avatar, relancer la commande : l'ancien fichier a disparu. Cocher **Effacer** puis enregistrer : l'initiale revient et le fichier est supprimé.
8. **Visiteur** : déconnecté, ouvrir <http://127.0.0.1:8000/auteurs/alice/>. La page est visible, sans le bouton « Modifier mon profil ».
9. **Autre utilisateur** : en bob, la page d'alice n'a pas non plus ce bouton. L'adresse `/comptes/profil/modifier/` ouvre toujours **son propre** profil.
10. **Profil inconnu** : <http://127.0.0.1:8000/auteurs/inconnu/> → 404.
11. **Mobile** : réduire la fenêtre. L'avatar passe au-dessus du texte et les statistiques se centrent, sans défilement horizontal.

## 7. Tests de la phase

Fichier : `accounts/tests.py`. La classe `ProfileTestCase` prépare alice (avec nom, prénom et biographie), bob et carol, des abonnements (bob et carol suivent alice, alice suit bob), un article publié et un brouillon d'alice.

| Classe | Ce qu'elle vérifie |
|---|---|
| `ProfileDetailViewTests` | Page visible par un visiteur (nom, nom complet, biographie avec retour à la ligne) ; statistiques exactes (1 article publié, 2 abonnés, 1 abonnement) ; libellés au singulier pour 0 et 1 ; seuls les articles publiés, même pour le propriétaire ; pas d'articles d'autres auteurs ; 6 articles par page ; message quand il n'y a aucun article ; 404 pour un utilisateur inconnu ou désactivé ; nom d'utilisateur avec `@` et `.` ; bouton « Modifier mon profil » réservé au propriétaire ; initiale à la place de l'avatar ; **3 requêtes SQL** quel que soit le nombre d'articles. |
| `AuthorLinksTests` | Liens vers les profils sur l'accueil, sur la page d'un article et dans les commentaires ; lien vers son propre profil dans la barre de navigation. |
| `ProfileUpdateViewTests` | Connexion obligatoire ; formulaire prérempli avec `multipart/form-data` ; modification de la biographie, redirection vers le profil et message ; seul son propre profil est modifié, même si un identifiant d'un autre profil est glissé dans la requête ; biographie trop longue refusée ; envoi d'un avatar dans `avatars/` ; faux fichier image refusé ; **image valide de plus de 2 Mo refusée**. |
| `ProfileNameUpdateTests` | Prénom et nom préremplis, champs dans l'ordre prévu ; prénom, nom et biographie enregistrés ensemble, nom complet affiché sur la page publique ; prénom et nom effaçables ; nom d'utilisateur et e-mail **non modifiables**, même ajoutés à la main dans la requête ; prénom trop long refusé ; le prénom et le nom d'un autre utilisateur ne sont jamais modifiés ; **annulation du prénom et du nom si l'enregistrement du profil échoue** (panne simulée avec `unittest.mock.patch`). |
| `AvatarCleanupTests` | Ancien fichier supprimé quand l'avatar est remplacé ou retiré ; fichier conservé si seule la biographie change ; fichier supprimé avec l'utilisateur ; **fichier conservé si la transaction est annulée**. |

Les tests d'images réutilisent `TempMediaRootMixin` et `make_image()` (définis dans `blog/tests.py`) : les fichiers vont dans un dossier temporaire, jamais dans `media/`. Pour le test de taille, une image PNG de 1000 × 1000 pixels aléatoires est générée. Ces pixels ne se compressent pas, donc le fichier dépasse bien 2 Mo tout en restant une image valide.

```powershell
python manage.py test accounts.tests.ProfileDetailViewTests accounts.tests.ProfileUpdateViewTests accounts.tests.AvatarCleanupTests -v 2
```

## 8. Questions possibles à l'oral

**Comment empêchez-vous un utilisateur de modifier le profil d'un autre ?**
L'adresse de modification ne contient aucun identifiant, et la vue renvoie toujours `request.user.profile`. Il n'existe aucun moyen de désigner un autre profil. Un test envoie même l'identifiant du profil d'alice en étant connecté en bob : seul le profil de bob change.

**Pourquoi les brouillons n'apparaissent-ils pas sur sa propre page de profil ?**
La page de profil est publique : elle doit montrer ce que les autres voient. Les brouillons sont réservés à la page « Mes articles ». Les compteurs ne comptent aussi que les articles publiés.

**Comment évitez-vous le problème N+1 avec les avatars ?**
Afficher un avatar demande l'accès `auteur.profile`. Sans précaution, cela ferait une requête par auteur affiché. Toutes les listes utilisent `select_related("author__profile")`, qui charge l'auteur et son profil par jointure. Les tests `assertNumQueries` le garantissent : 2 requêtes pour l'accueil et pour un article, 3 pour une page d'auteur.

**Pourquoi `distinct=True` dans les compteurs ?**
La requête fait plusieurs jointures (abonnés, abonnements, articles). Chaque jointure multiplie les lignes : sans `distinct`, deux abonnés et un article donneraient deux articles comptés. `distinct=True` compte les valeurs distinctes.

**Pourquoi un seul formulaire pour le prénom, le nom, la biographie et l'avatar ?**
Pour l'utilisateur, c'est une seule page « Mon profil » avec un seul bouton. Techniquement, les données sont dans deux modèles (`User` et `Profile`) : `ProfileForm.save()` enregistre les deux dans une même transaction, et un test simule une panne pour vérifier que rien n'est enregistré à moitié.

**Pourquoi le nom d'utilisateur et l'e-mail ne sont-ils pas modifiables ?**
Le nom d'utilisateur sert d'identifiant de connexion et apparaît dans l'adresse de la page publique (`/auteurs/alice/`) : le changer casserait les liens. L'e-mail est unique et sert à identifier le compte ; le modifier demanderait une vérification (confirmation par e-mail) qui sort du cadre du projet.

**Pourquoi limiter l'avatar à 2 Mo, et pourquoi le vérifier dans le formulaire ?**
Un avatar s'affiche en petit : une image lourde ralentirait toutes les pages et remplirait le disque. Le formulaire est l'endroit où l'utilisateur reçoit un message clair, avant tout enregistrement.

**Pourquoi l'adresse `/auteurs/<str:username>/` et pas `<slug:...>` ?**
Les noms d'utilisateur Django peuvent contenir `@`, `.` et `+`, que le convertisseur `slug` refuse. Avec `slug`, ces utilisateurs n'auraient pas de page.

**Que se passe-t-il pour les fichiers d'avatars quand on supprime un utilisateur ?**
Le profil est supprimé en cascade, ce qui envoie le signal `post_delete`. Le fichier est alors supprimé, mais seulement après la validation de la transaction (`on_commit`). Si la suppression échoue et que tout est annulé, le fichier reste. Un test le vérifie.
