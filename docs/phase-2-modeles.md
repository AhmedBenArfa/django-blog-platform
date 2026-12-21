# Phase 2 — Modèles de données

[← Sommaire de la documentation](README.md)

## 1. Objectif de la phase

Décrire toutes les données de l'application sous forme de modèles Django, puis créer les tables correspondantes :

- `Profile` (bio, avatar) et `Follow` (abonnements) dans `accounts` ;
- `Article`, `Comment` et `Like` dans `blog` ;
- garantir les règles importantes **dans la base elle-même** (contraintes) ;
- créer automatiquement un profil pour chaque nouvel utilisateur ;
- rendre toutes les données gérables depuis l'interface d'administration.

## 2. Fichiers créés ou modifiés

| Fichier | Rôle |
|---|---|
| `accounts/models.py` | Modèles `Profile` et `Follow`, avec leurs contraintes. |
| `accounts/signals.py` | Création automatique du profil quand un utilisateur est créé. |
| `accounts/apps.py` | Chargement des signaux au démarrage (`ready()`), nom « Comptes » dans l'administration. |
| `accounts/admin.py` | Administration des profils et des abonnements. |
| `blog/models.py` | Modèles `Article` (avec génération du slug), `Comment` et `Like`. |
| `blog/apps.py` | Nom « Blog » dans l'administration. |
| `blog/admin.py` | Administration des articles (avec commentaires intégrés et compteurs), des commentaires et des « j'aime ». |
| `accounts/migrations/0001_initial.py`, `blog/migrations/0001_initial.py` | Migrations générées : la description des tables à créer. |
| `accounts/tests.py`, `blog/tests.py` | Tests des modèles, des contraintes, du signal et de l'administration. |

## 3. Explication du code

### Vue d'ensemble : le modèle de données

Le diagramme ci-dessous montre les six tables et leurs relations. `||--||` se lit « un pour un », `||--o{` « un pour plusieurs ». `PK` désigne la clé primaire, `FK` une clé étrangère et `UK` une valeur unique.

```mermaid
erDiagram
    USER ||--|| PROFILE : "possède"
    USER ||--o{ ARTICLE : "écrit"
    USER ||--o{ COMMENT : "rédige"
    USER ||--o{ LIKE : "donne"
    USER ||--o{ FOLLOW : "suit (follower)"
    USER ||--o{ FOLLOW : "est suivi (following)"
    ARTICLE ||--o{ COMMENT : "reçoit"
    ARTICLE ||--o{ LIKE : "reçoit"

    USER {
        int id PK
        string username UK
        string email
        string first_name
        string last_name
    }
    PROFILE {
        int id PK
        int user_id FK, UK
        text bio "facultatif"
        image avatar "facultatif, avatars/"
        datetime created_at
    }
    FOLLOW {
        int id PK
        int follower_id FK
        int following_id FK
        datetime created_at
    }
    ARTICLE {
        int id PK
        int author_id FK
        string title "200 caractères max"
        string slug UK "généré depuis le titre"
        text content
        image cover_image "facultatif, covers/"
        string status "draft (défaut) ou published"
        datetime created_at
        datetime updated_at
    }
    COMMENT {
        int id PK
        int article_id FK
        int author_id FK
        text content
        datetime created_at
    }
    LIKE {
        int id PK
        int user_id FK
        int article_id FK
        datetime created_at
    }
```

### Le profil, lié à l'utilisateur (`accounts/models.py`)

```python
class Profile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,      # le modèle User de Django
        on_delete=models.CASCADE,      # utilisateur supprimé => profil supprimé
        related_name="profile",        # accès inverse : user.profile
        verbose_name="utilisateur",
    )
    bio = models.TextField("biographie", blank=True)                       # facultatif
    avatar = models.ImageField("avatar", upload_to="avatars/", blank=True)  # media/avatars/
    created_at = models.DateTimeField("créé le", auto_now_add=True)         # rempli à la création
```

- **Pourquoi un modèle séparé plutôt que modifier `User` ?** Le modèle `User` intégré reste intact (authentification, administration, mots de passe). Les informations publiques vivent à côté, dans une relation « un pour un ».
- `settings.AUTH_USER_MODEL` plutôt que `User` directement : c'est la façon recommandée de désigner le modèle utilisateur.
- `blank=True` : le champ peut rester vide dans les formulaires.

### Les abonnements et leurs contraintes (`accounts/models.py`)

```python
class Follow(models.Model):
    follower = models.ForeignKey(User, on_delete=models.CASCADE, related_name="following")
    following = models.ForeignKey(User, on_delete=models.CASCADE, related_name="followers")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["follower", "following"], name="unique_follow"),
            models.CheckConstraint(
                condition=~Q(follower=F("following")),   # follower différent de following
                name="prevent_self_follow",
            ),
        ]
```

- Une ligne `Follow` signifie « `follower` suit `following` ». Les deux `related_name` se lisent naturellement : `alice.following` (ceux qu'Alice suit) et `bob.followers` (ceux qui suivent Bob).
- `UniqueConstraint` : impossible de suivre deux fois la même personne.
- `CheckConstraint` : `F("following")` désigne la valeur d'une autre colonne de la même ligne, et `~Q(...)` signifie « pas ». La base refuse donc toute ligne où quelqu'un se suit lui-même.
- **Pourquoi des contraintes en base ?** Même si une vue oublie une vérification, ou si deux requêtes arrivent en même temps, la base refuse les données incohérentes.

### L'article et son slug (`blog/models.py`)

```python
class Article(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Brouillon"          # valeur en base, libellé affiché
        PUBLISHED = "published", "Publié"

    title = models.CharField("titre", max_length=200)
    slug = models.SlugField("slug", max_length=200, unique=True, blank=True)
    status = models.CharField("statut", max_length=10,
                              choices=Status.choices, default=Status.DRAFT)

    class Meta:
        ordering = ["-created_at"]            # du plus récent au plus ancien
```

- `TextChoices` évite les chaînes magiques : on écrit `Article.Status.PUBLISHED` plutôt que `"published"`.
- Le statut par défaut est **brouillon** : rien n'est publié par accident.
- Le slug est `unique` (deux articles ne peuvent pas avoir la même adresse) et `blank=True` (il n'est jamais saisi par l'utilisateur, il est calculé).

```python
def save(self, *args, **kwargs):
    if not self.slug:                          # seulement à la création
        self.slug = self._generate_unique_slug()
    super().save(*args, **kwargs)

def _generate_unique_slug(self):
    max_length = self._meta.get_field("slug").max_length          # 200
    base = slugify(self.title)[:max_length].strip("-") or "article"

    slug = base
    counter = 2
    while Article.objects.filter(slug=slug).exclude(pk=self.pk).exists():
        suffix = f"-{counter}"
        slug = f"{base[: max_length - len(suffix)].rstrip('-')}{suffix}"
        counter += 1
    return slug
```

- `slugify("Été à Tunis !")` donne `"ete-a-tunis"` : minuscules, accents retirés, espaces remplacés par des tirets.
- Si le titre ne contient aucune lettre latine (par exemple un titre en arabe), `slugify` renvoie une chaîne vide. On prend alors `"article"`.
- La boucle cherche le premier slug libre : `titre`, puis `titre-2`, `titre-3`…
- La base est raccourcie avant d'ajouter le suffixe, pour que le slug ne dépasse jamais 200 caractères.
- **Pourquoi ne pas recalculer le slug quand le titre change ?** Le slug fait partie de l'adresse de l'article. Le changer casserait les liens déjà partagés.

### Commentaires et « j'aime » (`blog/models.py`)

```python
class Comment(models.Model):
    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name="comments")
    class Meta:
        ordering = ["created_at"]      # ordre chronologique : la discussion se lit de haut en bas

class Like(models.Model):
    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name="likes")
    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "article"], name="unique_like")]
```

Un utilisateur ne peut aimer un article qu'une seule fois : la contrainte le garantit en base.

### Le signal de création du profil (`accounts/signals.py`, `accounts/apps.py`)

```python
@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_user_profile(sender, instance, created, **kwargs):
    if created:                          # True seulement au premier enregistrement
        Profile.objects.create(user=instance)
```

```python
class AccountsConfig(AppConfig):
    def ready(self):
        from . import signals  # noqa: F401   (importer le module branche les récepteurs)
```

- `post_save` est envoyé après chaque enregistrement d'un utilisateur, y compris à chaque connexion (Django met alors à jour `last_login`). Le test `if created` évite de recréer un profil à chaque fois.
- Le signal fonctionne quelle que soit la façon de créer l'utilisateur : inscription, `createsuperuser`, administration.
- `ready()` est appelée une fois au démarrage : c'est l'endroit recommandé pour importer les signaux.

### L'administration sans requêtes inutiles (`blog/admin.py`)

```python
@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "status", "likes_count", "comments_count", "created_at")
    list_select_related = ("author",)        # auteur chargé dans la même requête
    readonly_fields = ("slug", "created_at", "updated_at")
    inlines = [CommentInline]                 # commentaires affichés dans la fiche de l'article

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            likes_total=Count("likes", distinct=True),
            comments_total=Count("comments", distinct=True),
        )
```

- Sans `list_select_related` ni `annotate`, afficher 100 articles déclencherait des centaines de requêtes : une par auteur et une par compteur. C'est le problème « N+1 ».
- `distinct=True` est indispensable quand on compte deux relations à la fois : sinon les jointures multiplient les lignes et faussent les nombres.
- Le slug est en lecture seule, puisqu'il est généré automatiquement.
- On n'intègre pas le profil dans la fiche utilisateur de l'administration : le signal et ce formulaire intégré créeraient chacun un profil, et Django lèverait une erreur de doublon.

## 4. Notions Django expliquées simplement

- **Modèle** : une classe Python qui correspond à une table. Chaque attribut `models.XxxField` correspond à une colonne.
- **ORM** : on manipule la base en Python (`Article.objects.filter(...)`), et Django écrit le SQL.
- **Relations** : `ForeignKey` relie plusieurs objets à un seul (plusieurs articles pour un auteur), `OneToOneField` relie un objet à un seul (un profil par utilisateur).
- **`related_name`** : le nom de l'accès inverse, par exemple `user.articles.all()`.
- **`on_delete=CASCADE`** : supprimer le parent supprime ses enfants.
- **Migrations** : `makemigrations` écrit un fichier décrivant les changements de modèles. `migrate` l'applique à la base. Ces fichiers sont versionnés.
- **Contraintes** : des règles appliquées par la base elle-même. Une violation lève une `IntegrityError`.
- **Signaux** : des notifications envoyées par Django (avant ou après un enregistrement, une suppression…), auxquelles on peut réagir.
- **ModelAdmin** : la configuration de l'affichage d'un modèle dans l'administration (colonnes, recherche, filtres).

## 5. Commandes PowerShell

| Commande | Ce qu'elle fait | Résultat attendu |
|---|---|---|
| `python manage.py makemigrations` | Compare les modèles aux migrations existantes et écrit les nouvelles. | `accounts\migrations\0001_initial.py` et `blog\migrations\0001_initial.py` (déjà présents dans le dépôt). |
| `python manage.py makemigrations --check --dry-run` | Vérifie qu'aucune migration ne manque, sans rien écrire. | `No changes detected` |
| `python manage.py migrate` | Crée les tables des nouveaux modèles. | `Applying accounts.0001_initial... OK`, `Applying blog.0001_initial... OK` |
| `python manage.py showmigrations accounts blog` | Liste les migrations et leur état. | `[X] 0001_initial` pour chaque application. |
| `python manage.py createsuperuser` | Crée un compte administrateur ; son profil est créé automatiquement. | `Superuser created successfully.` |
| `python manage.py test` | Lance tous les tests. | `OK` (30 tests à la fin de cette phase). |

## 6. Comment voir le résultat

1. `python manage.py createsuperuser`, puis `python manage.py runserver`.
2. Ouvrir <http://127.0.0.1:8000/admin/> et se connecter.
3. **Profil automatique** : dans *Comptes › Profils*, le profil de l'administrateur existe déjà, sans qu'on l'ait créé.
4. **Slug** : dans *Blog › Articles*, ajouter un article intitulé « Été à Tunis ». Le slug affiché est `ete-a-tunis` et le statut par défaut est « Brouillon ».
5. **Doublons** : ajouter un second article avec le même titre. Son slug est `ete-a-tunis-2`.
6. **Slug fixe** : modifier le titre du premier article. Son slug ne change pas.
7. **Contrainte d'abonnement** : créer un second utilisateur (*Authentification › Utilisateurs*), puis dans *Comptes › Abonnements* essayer d'abonner un utilisateur à lui-même. L'enregistrement est refusé.
8. **Contrainte de « j'aime »** : ajouter deux fois le même « j'aime » (même utilisateur, même article). Le second est refusé.
9. **Compteurs** : la liste des articles affiche les colonnes « j'aime » et « commentaires », que l'on peut trier.

## 7. Tests de la phase

| Classe | Fichier | Ce qu'elle vérifie |
|---|---|---|
| `ProfileSignalTests` | `accounts/tests.py` | Profil créé avec l'utilisateur (y compris un superutilisateur), jamais en double lors d'une mise à jour, supprimé avec l'utilisateur. |
| `FollowModelTests` | `accounts/tests.py` | `related_name` (`following`, `followers`), refus d'un double abonnement, refus de se suivre soi-même, abonnement réciproque autorisé. |
| `AccountsAdminTests` | `accounts/tests.py` | Les listes d'administration des profils et abonnements s'affichent. |
| `ArticleModelTests` | `blog/tests.py` | Slug (accents, doublons `-2`/`-3`, slug conservé quand le titre change, longueur maximale, valeur de secours `article`), unicité en base, statut brouillon par défaut, tri du plus récent au plus ancien. |
| `CommentModelTests` | `blog/tests.py` | `article.comments`, ordre chronologique, suppression en cascade avec l'article. |
| `LikeModelTests` | `blog/tests.py` | `article.likes`, refus d'un double « j'aime ». |
| `BlogAdminTests` | `blog/tests.py` | Les pages d'administration du blog (y compris les compteurs) s'affichent. |

Une contrainte attendue se teste ainsi :

```python
with self.assertRaises(IntegrityError), transaction.atomic():
    Follow.objects.create(follower=self.alice, following=self.alice)
```

`transaction.atomic()` est nécessaire : une erreur SQL invalide la transaction en cours, et le bloc atomique permet au test de continuer après l'erreur.

```powershell
python manage.py test accounts -v 2
python manage.py test blog.tests.ArticleModelTests -v 2
```

## 8. Questions possibles à l'oral

**Pourquoi les contraintes sont-elles dans la base plutôt que seulement dans le code Python ?**
Le code peut avoir un oubli, et deux requêtes simultanées peuvent passer la même vérification Python au même moment. La base, elle, refuse toujours une ligne invalide : c'est la dernière ligne de défense.

**Que se passe-t-il si deux personnes créent en même temps un article de même titre ?**
Les deux calculs de slug peuvent trouver le même slug libre. Le second enregistrement est alors refusé par la contrainte d'unicité (`IntegrityError`) : aucune donnée incohérente n'entre en base. Ce cas est très improbable pour un blog.

**Pourquoi `related_name` ?**
Sans lui, Django génère `article_set`. Avec `related_name="articles"`, on écrit `user.articles.all()`, ce qui est plus lisible. Pour `Follow`, il est même obligatoire : deux clés étrangères vers `User` produiraient sinon deux accès inverses de même nom.

**Pourquoi le test `if created` dans le signal ?**
`post_save` est aussi envoyé lors des mises à jour, par exemple à chaque connexion. Sans ce test, on tenterait de créer un second profil et la relation « un pour un » lèverait une erreur.

**Qu'est-ce que le problème N+1 ?**
Une requête pour la liste, puis une requête par élément pour charger ses informations liées. `select_related` (jointure) et `annotate(Count(...))` (compteurs calculés en SQL) ramènent tout en une seule requête.

**Pourquoi `TextChoices` pour le statut ?**
Les valeurs possibles sont définies à un seul endroit, l'administration affiche une liste déroulante avec des libellés en français, et une faute de frappe dans le code (`Status.PUBLISED`) provoque une erreur immédiate au lieu d'un bug silencieux.
