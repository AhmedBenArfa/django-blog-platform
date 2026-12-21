# Phase 8 — Abonnements

[← Sommaire de la documentation](README.md)

## 1. Objectif de la phase

Permettre de suivre ses auteurs préférés et de retrouver leurs articles :

- un bouton **Suivre / Abonné** sur la page publique d'un auteur, en bascule, envoyé avec `fetch` **sans rechargement** (avec un fonctionnement de secours sans JavaScript) ;
- l'interdiction de **se suivre soi-même**, dans la vue comme en base ;
- les **listes publiques** des abonnés et des abonnements de chaque auteur ;
- le fil **« Mes abonnements »** : les articles publiés des auteurs suivis, du plus récent au plus ancien.

## 2. Fichiers créés ou modifiés

| Fichier | Rôle |
|---|---|
| `accounts/views.py` | Nouvelle vue fonction `toggle_follow`, nouvelle vue `FollowListView` (abonnés ou abonnements), fonctions `with_follow_counts()` et `is_followed_by()` ; la page d'auteur sait si l'utilisateur connecté le suit. |
| `accounts/author_urls.py` | Nouveau fichier de routes `/auteurs/…` : profil, abonnés, abonnements, suivre. |
| `config/urls.py` | Monte `accounts.author_urls` sous `auteurs/`. |
| `blog/views.py` | Nouvelle vue `FeedView` (fil « Mes abonnements »). |
| `blog/urls.py` | Nouvelle route `fil/` (`feed`). |
| `static/js/follow.js` | Envoi de l'abonnement avec `fetch`, mise à jour du bouton et du nombre d'abonnés. |
| `templates/accounts/profile_detail.html` | Bouton Suivre / Abonné, statistiques cliquables vers les listes, chargement de `follow.js`. |
| `templates/accounts/follow_list.html` | Page commune aux listes d'abonnés et d'abonnements (onglets). |
| `templates/blog/feed.html` | Fil « Mes abonnements ». |
| `templates/base.html` | Lien « Mes abonnements » dans la barre de navigation. |
| `static/css/style.css` | Survol des statistiques cliquables. |
| `accounts/tests.py`, `blog/tests.py` | Tests de la vue, du bouton, des listes et du fil. |

Le modèle `Follow` et ses contraintes (`unique_follow`, `prevent_self_follow`) existent depuis la phase 2 : aucune migration n'est nécessaire.

## 3. Explication du code

### Les routes des auteurs (`accounts/author_urls.py`, `config/urls.py`)

```python
# config/urls.py
path("auteurs/", include("accounts.author_urls")),

# accounts/author_urls.py
path("<str:username>/", views.ProfileDetailView.as_view(), name="profile_detail"),
path("<str:username>/abonnes/", views.FollowListView.as_view(relation="followers"), name="followers_list"),
path("<str:username>/abonnements/", views.FollowListView.as_view(relation="following"), name="following_list"),
path("<str:username>/suivre/", views.toggle_follow, name="toggle_follow"),
```

- Toutes les pages d'un auteur partagent le préfixe `/auteurs/<nom>/` : `/auteurs/alice/`, `/auteurs/alice/abonnes/`…
- **Une seule vue pour deux listes** : `as_view(relation="followers")` fixe un attribut de la classe pour cette route. La même vue affiche les abonnés ou les abonnements.

### La vue `toggle_follow` (`accounts/views.py`)

```python
@require_POST
def toggle_follow(request, username):
    author = get_object_or_404(User, username=username, is_active=True)
    profile_url = reverse("profile_detail", args=[author.username])

    if not request.user.is_authenticated:
        if is_fetch_request(request):
            return JsonResponse({"error": "...", "login_url": login_url}, status=401)
        return redirect_to_login(profile_url)

    if author == request.user:
        message = "Vous ne pouvez pas vous suivre vous-même."
        if is_fetch_request(request):
            return JsonResponse({"error": message}, status=400)
        messages.error(request, message)
        return redirect(profile_url)

    follow, created = Follow.objects.get_or_create(follower=request.user, following=author)
    if not created:
        follow.delete()
    following = created
    followers_count = Follow.objects.filter(following=author, follower__is_active=True).count()

    if is_fetch_request(request):
        return JsonResponse({"following": following, "followers_count": followers_count})
    ...
    return redirect(profile_url)
```

- **Même structure que `toggle_like`** (phase 6) : `@require_POST`, réponse JSON pour `fetch` et redirection pour le formulaire sans JavaScript, réponse 401 avec l'adresse de connexion pour une session expirée. `is_fetch_request()` est réutilisée depuis `blog/views.py`.
- **Se suivre soi-même** :
  - la vue répond **400** (« requête incorrecte ») avec un message clair ;
  - la contrainte `prevent_self_follow` de la base est une seconde protection, si la vue était contournée ;
  - de toute façon, le bouton n'est pas affiché sur son propre profil.
- **Bascule** avec `get_or_create` : la contrainte `unique_follow` empêche les doublons, même en cas de double clic simultané.
- Un compte désactivé ne peut pas être suivi (404), et le total ne compte que les abonnés **actifs**.

### Compteurs et état du bouton (`accounts/views.py`)

```python
def with_follow_counts(queryset):
    return queryset.annotate(
        followers_count=Count("followers", filter=Q(followers__follower__is_active=True), distinct=True),
        following_count=Count("following", filter=Q(following__following__is_active=True), distinct=True),
    )

def is_followed_by(user):
    if not user.is_authenticated:
        return Value(False)
    return Exists(Follow.objects.filter(follower=user, following=OuterRef("pk")))
```

```python
queryset = with_follow_counts(User.objects.select_related("profile")).annotate(
    published_count=Count("articles", filter=Q(articles__status=Article.Status.PUBLISHED), distinct=True),
    is_followed=is_followed_by(self.request.user),
)
```

- Les compteurs ne comptent que les comptes **actifs** : ils restent cohérents avec les listes, qui masquent les comptes désactivés.
- `is_followed` (sous-requête `EXISTS`) donne l'état initial du bouton **dans la même requête** que l'auteur, comme `with_user_like()` pour les « j'aime ».
- Ces deux fonctions sont réutilisées par la page d'auteur et par les listes.

### Les listes d'abonnés et d'abonnements (`accounts/views.py`)

```python
class FollowListView(ListView):
    template_name = "accounts/follow_list.html"
    paginate_by = 20
    relation = "followers"

    def get_queryset(self):
        self.author = get_object_or_404(with_follow_counts(User.objects.select_related("profile")), ...)
        if self.relation == "followers":
            follows = Follow.objects.filter(following=self.author, follower__is_active=True)
            self.person_field = "follower"
        else:
            follows = Follow.objects.filter(follower=self.author, following__is_active=True)
            self.person_field = "following"
        return follows.select_related(f"{self.person_field}__profile").order_by("-created_at", "-pk")
```

- On liste des objets `Follow` (qui contiennent la date de l'abonnement), et on en extrait la personne à afficher : l'abonné ou l'auteur suivi.
- `select_related(f"{person_field}__profile")` charge chaque personne et son avatar par jointure. Un test a d'ailleurs détecté qu'il manquait `select_related("profile")` pour l'avatar de l'auteur en haut de page : c'est corrigé, et la page fait **3 requêtes** quel que soit le nombre d'abonnés.
- La page est **publique**, comme les profils.

### Le fil « Mes abonnements » (`blog/views.py`)

```python
class FeedView(LoginRequiredMixin, ListView):
    template_name = "blog/feed.html"
    paginate_by = 6

    def get_queryset(self):
        followed_authors = Follow.objects.filter(follower=self.request.user).values("following")
        return (
            Article.objects.published()
            .filter(author__in=followed_authors)       # sous-requête SQL : auteurs suivis
            .select_related("author__profile")
            .with_counts()
            .order_by("-created_at", "-pk")
        )
```

- `values("following")` produit une **sous-requête** : `WHERE author_id IN (SELECT following_id FROM accounts_follow WHERE follower_id = …)`. Tout est calculé par la base en une requête.
- On réutilise le QuerySet des articles (`published()`, `with_counts()`) et la carte d'article partagée : le fil ressemble à l'accueil.
- Ses propres articles n'apparaissent pas, puisqu'on ne peut pas se suivre soi-même, et les brouillons non plus.
- `get_context_data()` ajoute le nombre d'abonnements pour adapter le message quand le fil est vide : « Vous ne suivez encore personne » ou « Les auteurs que vous suivez n'ont encore publié aucun article ».

### Le bouton (`templates/accounts/profile_detail.html`)

```django
{% if user == author %}
    <a href="{% url 'profile_edit' %}" …>Modifier mon profil</a>
{% elif user.is_authenticated %}
    <form method="post" action="{% url 'toggle_follow' author.username %}" data-follow-form>
        {% csrf_token %}
        <button type="submit" class="btn btn-sm {% if author.is_followed %}btn-primary{% else %}btn-outline-primary{% endif %}"
                aria-pressed="{{ author.is_followed|yesno:'true,false' }}">
            <i class="bi …"></i> <span data-follow-label>{% if author.is_followed %}Abonné{% else %}Suivre{% endif %}</span>
        </button>
    </form>
{% else %}
    <a href="{% url 'login' %}?next={{ request.path|urlencode }}" …>Suivre</a>
{% endif %}
```

- Trois cas : son propre profil (bouton de modification), un autre auteur (formulaire Suivre), un visiteur (lien vers la connexion avec retour sur le profil).
- Les statistiques « abonnés » et « abonnements » deviennent des liens vers les listes. `data-stat="followers"` et `data-stat-label="followers"` servent de repères au script.

### Le script (`static/js/follow.js`)

Il reprend la structure de `likes.js` (phase 6) :

- il intercepte l'envoi et lit le jeton CSRF dans le formulaire ;
- il appelle la vue avec `fetch`, en envoyant les en-têtes `X-CSRFToken` et `X-Requested-With` ;
- si la réponse est 401, il redirige vers la connexion ;
- en cas d'autre erreur, il revient à l'envoi classique du formulaire.

Sa partie propre est la mise à jour de la page :

```javascript
function updateFollowersCount(count) {
    document.querySelector("[data-stat=followers]").textContent = count;
    document.querySelector("[data-stat-label=followers]").textContent = count > 1 ? "abonnés" : "abonné";
}
```

Le libellé suit la même règle que le template : 0 et 1 au singulier, à partir de 2 au pluriel.

## 4. Notions Django expliquées simplement

- **`include()` d'un fichier de routes** : regrouper les adresses d'une même famille (`/auteurs/…`) dans un fichier dédié.
- **`as_view(attribut=valeur)`** : réutiliser une vue basée sur une classe pour plusieurs routes en changeant un attribut.
- **Sous-requête `__in`** : `filter(author__in=autre_queryset.values("champ"))` produit un `IN (SELECT …)` exécuté par la base.
- **`Count(..., filter=Q(...))`** : un compteur conditionnel, ici les comptes actifs uniquement.
- **Code HTTP 400** : « requête incorrecte », utilisé ici pour « on ne peut pas se suivre soi-même ».
- **Double protection** : la règle métier vérifiée dans la vue (message clair), et la contrainte en base (garantie absolue).
- **`CaptureQueriesContext`** : un outil de test qui enregistre les requêtes SQL exécutées, pour vérifier que leur nombre ne grandit pas avec les données.

## 5. Commandes PowerShell

| Commande | Ce qu'elle fait | Résultat attendu |
|---|---|---|
| `python manage.py check` | Vérifie la configuration. | `System check identified no issues (0 silenced).` |
| `python manage.py makemigrations --check --dry-run` | Vérifie qu'aucune migration ne manque. | `No changes detected` |
| `python manage.py test accounts.tests.FollowViewTests accounts.tests.FollowListViewTests blog.tests.FeedViewTests -v 2` | Lance les tests des abonnements. | Chaque test suivi de `ok`. |
| `python manage.py test` | Lance tous les tests. | `OK` (193 tests à la fin de cette phase). |
| `python manage.py findstatic js/follow.js` | Vérifie que Django trouve le script. | `Found 'js/follow.js' here: ...` |
| `python manage.py runserver` | Démarre le serveur. | Site sur <http://127.0.0.1:8000/>. |

## 6. Comment voir le résultat

Il faut trois comptes : **alice** (avec au moins un article publié), **bob** et **carol**.

1. En bob, ouvrir **Mes abonnements** dans la barre de navigation : « Vous ne suivez encore personne. ».
2. Ouvrir la page d'alice (`/auteurs/alice/`), puis les outils de développement (**F12**), onglet **Réseau**.
3. Cliquer sur **Suivre** :
   - le bouton devient bleu plein, avec « Abonné » et une icône cochée ;
   - le compteur passe à « 1 abonné » **sans rechargement** ;
   - la requête `suivre/` répond `{"following": true, "followers_count": 1}`.
4. Cliquer à nouveau : retour à « Suivre » et « 0 abonné ». Suivre à nouveau.
5. **Mes abonnements** : l'article d'alice apparaît, mais pas ses brouillons ni les articles des auteurs non suivis.
6. Sur la page d'alice, cliquer sur la statistique **abonné(s)** : la liste affiche bob, avec la date de l'abonnement. L'onglet **Abonnements** affiche les personnes qu'alice suit.
7. En carol, **sans JavaScript** (dans Chrome : F12, puis Ctrl+Maj+P, « Disable JavaScript ») : cliquer sur **Suivre** sur la page d'alice. La page se recharge avec « Vous suivez maintenant alice. » et « 2 abonnés » au pluriel.
8. En alice, sur sa propre page : pas de bouton « Suivre », seulement « Modifier mon profil ».
9. **Visiteur** : déconnecté, cliquer sur **Suivre** mène à la connexion, puis ramène sur la page de l'auteur.
10. **Protection** : ouvrir `/auteurs/alice/suivre/` dans la barre d'adresse (GET) → erreur **405**.
11. **Compte désactivé** : dans l'administration, décocher **Actif** sur carol. Elle disparaît de la liste des abonnés d'alice, qui affiche de nouveau « 1 abonné ». Recocher ensuite.

## 7. Tests de la phase

| Classe | Fichier | Ce qu'elle vérifie |
|---|---|---|
| `FollowViewTests` | `accounts/tests.py` | Bascule avec réponses JSON (`following`, `followers_count`) ; secours sans JavaScript avec messages ; **se suivre soi-même refusé** (400 en JSON, message d'erreur sans JavaScript, aucune ligne créée) ; visiteur : 401 avec l'adresse de connexion, ou redirection ; GET refusé (405) ; auteur inconnu ou désactivé (404) ; **jeton CSRF obligatoire** ; abonnés désactivés non comptés. |
| `FollowButtonTests` | `accounts/tests.py` | Lien de connexion pour un visiteur ; pas de bouton sur son propre profil ; états « Suivre » et « Abonné » (`aria-pressed`) ; script chargé et présent ; statistiques reliées aux listes ; compteur sans les comptes désactivés. |
| `FollowListViewTests` | `accounts/tests.py` | Abonnés du plus récent au plus ancien, avec liens vers les profils ; abonnements ; comptes désactivés masqués ; messages des listes vides ; 404 pour un auteur inconnu ; 20 personnes par page ; **3 requêtes SQL** quel que soit le nombre d'abonnés. |
| `FeedViewTests` | `blog/tests.py` | Connexion obligatoire ; seuls les articles publiés des auteurs suivis (pas les brouillons, ni les auteurs non suivis, ni ses propres articles) ; du plus récent au plus ancien ; un désabonnement retire les articles du fil ; les deux messages de fil vide ; 6 articles par page ; nombre de requêtes identique avec 1 ou 5 articles ; lien dans la barre de navigation. |

```powershell
python manage.py test accounts.tests.FollowViewTests accounts.tests.FollowButtonTests accounts.tests.FollowListViewTests blog.tests.FeedViewTests -v 2
```

## 8. Questions possibles à l'oral

**Comment empêchez-vous un utilisateur de se suivre lui-même ?**
À trois niveaux :

- le bouton n'est pas affiché sur son propre profil ;
- la vue `toggle_follow` répond 400 avec un message clair ;
- la contrainte `prevent_self_follow` de la base refuserait de toute façon la ligne.

Les deux premiers niveaux servent le confort de l'utilisateur, le troisième garantit l'intégrité des données.

**Comment le fil « Mes abonnements » est-il construit ?**
Avec une seule requête : les articles publiés dont l'auteur figure dans la sous-requête « personnes que je suis » (`author__in=Follow.objects.filter(follower=moi).values("following")`). On y ajoute les auteurs, leurs avatars et les compteurs par jointure, puis un tri du plus récent au plus ancien.

**Pourquoi réutiliser la même vue pour les abonnés et les abonnements ?**
Les deux pages sont identiques, à une relation près. `as_view(relation="followers")` et `as_view(relation="following")` évitent de dupliquer la vue et le template.

**Pourquoi ne compter que les comptes actifs ?**
Un compte désactivé par l'administrateur n'a plus de page publique et ne peut plus être suivi. Il serait incohérent de l'afficher dans une liste ou de le compter : les compteurs et les listes appliquent donc le même filtre.

**Quelles différences avec le « j'aime » de la phase 6 ?**
Le principe est le même : bascule, JSON pour `fetch`, secours sans JavaScript, 401 si la session a expiré, jeton CSRF. Il y a deux différences :

- un cas d'erreur métier en plus (se suivre soi-même → 400) ;
- la mise à jour d'un compteur placé ailleurs sur la page, avec l'accord singulier ou pluriel.

**Comment avez-vous vérifié l'absence de requêtes N+1 ?**
Avec `assertNumQueries` pour les listes (3 requêtes) et `CaptureQueriesContext` pour le fil, en comparant le nombre de requêtes avec 1 et avec 5 articles. Ce test a révélé une requête en trop (l'avatar de l'auteur en haut de la liste), corrigée avec `select_related("profile")`.
