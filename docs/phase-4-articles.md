# Phase 4 — Articles (CRUD)

[← Sommaire de la documentation](README.md)

## 1. Objectif de la phase

Donner vie aux articles. CRUD signifie *Create, Read, Update, Delete* : créer, lire, modifier, supprimer.

- une page d'accueil qui liste les articles publiés, avec pagination ;
- une page de détail par article ;
- la création, la modification et la suppression (après confirmation) ;
- les brouillons : visibles uniquement par leur auteur ;
- les permissions : seul l'auteur modifie ou supprime son article ;
- le nettoyage des fichiers d'images de couverture devenus inutiles.

## 2. Fichiers créés ou modifiés

| Fichier | Rôle |
|---|---|
| `blog/models.py` | Ajout de `ArticleQuerySet` : `published()`, `visible_to(user)`, `with_counts()`. |
| `blog/forms.py` | `ArticleForm` : titre, contenu, image de couverture, statut. |
| `blog/views.py` | Les six vues des articles et le mixin `AuthorRequiredMixin`. |
| `blog/urls.py` | Les routes `/`, `/ecrire/`, `/mes-articles/`, `/articles/<slug>/`, `/modifier/`, `/supprimer/`. |
| `blog/signals.py` | Suppression des fichiers d'images de couverture remplacées, retirées ou d'articles supprimés. |
| `blog/apps.py` | Chargement des signaux au démarrage. |
| `templates/blog/article_list.html` | Accueil : cartes d'articles, compteurs, état vide. |
| `templates/blog/article_detail.html` | Détail : bandeau « Brouillon », boutons réservés à l'auteur. |
| `templates/blog/article_form.html` | Formulaire commun à la création et à la modification. |
| `templates/blog/article_confirm_delete.html` | Page de confirmation de suppression. |
| `templates/blog/my_articles.html` | Tableau des articles de l'utilisateur, brouillons compris. |
| `templates/includes/pagination.html` | Pagination Bootstrap réutilisable. |
| `templates/blog/home.html` | Supprimé : la page d'accueil provisoire est remplacée par la liste. |
| `templates/base.html` | Liens « Mes articles » et « Écrire » pour un utilisateur connecté. |
| `static/css/style.css` | Style des cartes et recadrage des images. |
| `blog/tests.py` | Tests des vues, des permissions, de la pagination, des images et du nettoyage. |

## 3. Explication du code

### Un QuerySet personnalisé (`blog/models.py`)

```python
class ArticleQuerySet(models.QuerySet):
    def published(self):
        return self.filter(status=Article.Status.PUBLISHED)

    def visible_to(self, user):
        if user.is_authenticated:
            return self.filter(Q(status=Article.Status.PUBLISHED) | Q(author=user))
        return self.published()

    def with_counts(self):
        return self.annotate(
            likes_count=models.Count("likes", distinct=True),
            comments_count=models.Count("comments", distinct=True),
        )

class Article(models.Model):
    ...
    objects = ArticleQuerySet.as_manager()
```

- `as_manager()` rend ces méthodes disponibles directement : `Article.objects.published()`.
- `visible_to(user)` formule **en un seul endroit** la règle « articles publiés, plus mes brouillons ». Le détail, la modification et la suppression s'en servent tous : impossible d'oublier la règle dans l'une des vues.
- `Q(...) | Q(...)` exprime un « OU » en SQL.
- Les méthodes s'enchaînent : `Article.objects.published().with_counts()`.

### La liste et l'ordre de tri (`blog/views.py`)

```python
class ArticleListView(ListView):
    template_name = "blog/article_list.html"
    context_object_name = "articles"
    paginate_by = 6

    def get_queryset(self):
        return (
            Article.objects.published()
            .select_related("author")          # auteur chargé par jointure
            .with_counts()                     # compteurs calculés en SQL
            .order_by("-created_at", "-pk")    # ordre explicite
        )
```

- `paginate_by = 6` : Django découpe la liste et lit le paramètre `?page=2`.
- **Pourquoi un `order_by` explicite ?** `with_counts()` produit une requête avec `GROUP BY`, et Django n'y applique pas le `Meta.ordering` du modèle. Sans tri explicite, l'ordre des articles ne serait pas garanti, et la pagination pourrait afficher un article deux fois ou en sauter un. Django l'avait d'ailleurs signalé par un avertissement `UnorderedObjectListWarning`.
- `-pk` départage deux articles créés à la même seconde.
- Résultat : **2 requêtes** quel que soit le nombre d'articles (une pour compter les pages, une pour la page). Un test le garantit.

### Le détail et les brouillons (`blog/views.py`)

```python
class ArticleDetailView(DetailView):
    def get_queryset(self):
        return Article.objects.visible_to(self.request.user).select_related("author").with_counts()
```

`DetailView` cherche l'article par son slug **dans ce queryset**. Le brouillon d'un autre auteur n'y figure pas : Django renvoie donc une **404**, exactement comme pour un article inexistant. On ne révèle même pas que le brouillon existe.

### La création (`blog/views.py`, `blog/forms.py`)

```python
class ArticleForm(forms.ModelForm):
    class Meta:
        model = Article
        fields = ("title", "content", "cover_image", "status")   # pas d'« author »

class ArticleCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    form_class = ArticleForm
    success_message = "Votre article « %(title)s » a bien été enregistré."

    def form_valid(self, form):
        form.instance.author = self.request.user   # l'auteur est imposé par le serveur
        return super().form_valid(form)
```

- L'auteur ne fait **pas** partie des champs du formulaire. Même si quelqu'un ajoute un champ `author` à la main dans la requête, il est ignoré : un test le vérifie.
- `LoginRequiredMixin` redirige un visiteur vers la connexion, avec `?next=/ecrire/` pour revenir ensuite.
- Après l'enregistrement, `CreateView` redirige vers `article.get_absolute_url()`, la page de l'article.

### Les permissions de l'auteur (`blog/views.py`)

```python
class AuthorRequiredMixin(UserPassesTestMixin):
    def get_queryset(self):
        return Article.objects.visible_to(self.request.user)   # brouillon d'un autre => 404

    def test_func(self):
        return self.get_object().author == self.request.user   # pas l'auteur => 403

class ArticleUpdateView(LoginRequiredMixin, AuthorRequiredMixin, SuccessMessageMixin, UpdateView): ...
class ArticleDeleteView(LoginRequiredMixin, AuthorRequiredMixin, DeleteView): ...
```

L'**ordre des mixins** compte, car chacun passe la main au suivant :

1. `LoginRequiredMixin` : un visiteur est redirigé vers la connexion ;
2. `AuthorRequiredMixin` cherche l'article dans `visible_to()`. Le brouillon d'un autre donne une **404** ;
3. `test_func()` : un article publié qui n'est pas le sien donne une **403**.

Cela s'applique aux requêtes GET (affichage du formulaire) **et** POST (envoi) : impossible de contourner la protection en envoyant directement un POST.

### La suppression avec confirmation (`blog/views.py`)

```python
class ArticleDeleteView(LoginRequiredMixin, AuthorRequiredMixin, DeleteView):
    success_url = reverse_lazy("my_articles")

    def form_valid(self, form):
        title = self.object.title                  # mémorisé avant la suppression
        response = super().form_valid(form)        # supprime l'article
        messages.success(self.request, f"L'article « {title} » a été supprimé.")
        return response
```

`DeleteView` affiche la page de confirmation en GET et ne supprime qu'en POST. Un simple lien ne peut donc jamais supprimer un article.

### Le nettoyage des images (`blog/signals.py`)

Django ne supprime jamais les fichiers envoyés. Sans ce nettoyage, `media/covers/` accumulerait les images d'articles supprimés et les anciennes images remplacées.

```python
def delete_cover_file_on_commit(storage, name):
    def delete_file():
        if not Article.objects.filter(cover_image=name).exists():   # fichier encore utilisé ?
            storage.delete(name)
    transaction.on_commit(delete_file)
```

- **Pourquoi `transaction.on_commit` ?** Si une erreur annule la transaction, la base revient en arrière et l'article garde son image. Le fichier doit donc toujours exister. `on_commit` ne lance la suppression qu'une fois la transaction définitivement validée ; si elle est annulée, la suppression programmée est abandonnée.
- La vérification `exists()` évite de supprimer un fichier encore utilisé par un autre article.

```python
@receiver(pre_save, sender=Article)
def remember_previous_cover(sender, instance, **kwargs):
    instance._previous_cover_name = None
    if instance.pk:                                  # modification (pas création)
        instance._previous_cover_name = (
            Article.objects.filter(pk=instance.pk).values_list("cover_image", flat=True).first()
        )

@receiver(post_save, sender=Article)
def delete_replaced_cover(sender, instance, created, **kwargs):
    previous = getattr(instance, "_previous_cover_name", None)
    if previous and previous != instance.cover_image.name:      # remplacée ou retirée
        delete_cover_file_on_commit(instance.cover_image.storage, previous)

@receiver(post_delete, sender=Article)
def delete_cover_with_article(sender, instance, **kwargs):
    if instance.cover_image:
        delete_cover_file_on_commit(instance.cover_image.storage, instance.cover_image.name)
```

- `pre_save` lit en base le nom de l'image **avant** l'enregistrement. Sur l'objet en mémoire, l'image a déjà été remplacée par celle du formulaire.
- La suppression est programmée en `post_save`, donc seulement si l'enregistrement a réussi.
- Si l'image a été retirée (case « Effacer » du formulaire), le nouveau nom est vide, différent de l'ancien : l'ancien fichier est supprimé.
- `post_delete` est aussi envoyé lors des suppressions en cascade : supprimer un utilisateur nettoie les images de tous ses articles.

### Les templates

```django
{# article_form.html : un seul template pour créer et modifier #}
{% if object %}Modifier « {{ object.title }} »{% else %}Écrire un article{% endif %}

<form method="post" enctype="multipart/form-data" novalidate>
```

- `object` n'existe qu'en modification : un seul template suffit pour les deux cas.
- `enctype="multipart/form-data"` est **obligatoire** pour envoyer un fichier. Sans lui, le navigateur n'envoie que le nom du fichier.

```django
{# article_detail.html : boutons réservés à l'auteur #}
{% if user == article.author %}
    <a href="{% url 'article_update' article.slug %}">Modifier</a>
    <a href="{% url 'article_delete' article.slug %}">Supprimer</a>
{% endif %}

{{ article.content|linebreaks }}
```

- Masquer les boutons améliore l'interface, mais ce n'est **pas** une sécurité : la vraie protection est dans les vues (403).
- `linebreaks` transforme les retours à la ligne en paragraphes. Le HTML saisi par l'utilisateur reste échappé, ce qui empêche l'injection de code (XSS).

```django
{# includes/pagination.html #}
{% if is_paginated %}
    ... {% for number in paginator.page_range %} ... {% endfor %} ...
{% endif %}
```

Ce fichier est inclus avec `{% include "includes/pagination.html" %}` dans toutes les listes paginées.

## 4. Notions Django expliquées simplement

- **Vues génériques basées sur des classes** : `ListView`, `DetailView`, `CreateView`, `UpdateView` et `DeleteView` contiennent déjà la logique habituelle. On ne réécrit que ce qui change (`get_queryset`, `form_valid`…).
- **`get_queryset()`** : la liste des objets que la vue a le droit de manipuler. Un objet absent de cette liste donne une 404.
- **Mixins** : de petites classes qui ajoutent un comportement à une vue. `LoginRequiredMixin` exige d'être connecté, `UserPassesTestMixin` exige que `test_func()` renvoie `True`.
- **403 ou 404 ?** 403 : « je sais ce que tu demandes, mais tu n'as pas le droit ». 404 : « cela n'existe pas (pour toi) ».
- **`ModelForm`** : un formulaire généré à partir d'un modèle. `fields` limite précisément ce que l'utilisateur peut modifier.
- **Pagination** : `paginate_by` fournit au template `page_obj`, `paginator` et `is_paginated`.
- **`select_related` / `annotate`** : charger les données liées et les compteurs en une seule requête.
- **Signaux `pre_save`, `post_save`, `post_delete`** : du code lancé autour de l'enregistrement et de la suppression.
- **Transactions et `on_commit`** : une transaction regroupe des opérations qui réussissent ou échouent ensemble. `on_commit` attend la réussite pour agir sur ce qui n'est pas dans la base (les fichiers).

## 5. Commandes PowerShell

| Commande | Ce qu'elle fait | Résultat attendu |
|---|---|---|
| `python manage.py check` | Vérifie la configuration. | `System check identified no issues (0 silenced).` |
| `python manage.py makemigrations --check --dry-run` | Vérifie qu'aucune migration ne manque (le QuerySet personnalisé n'en demande pas). | `No changes detected` |
| `python manage.py test blog -v 2` | Lance les tests du blog en détail. | Chaque test suivi de `ok`. |
| `python manage.py test` | Lance tous les tests. | `OK` (87 tests à la fin de cette phase). |
| `python manage.py runserver` | Démarre le serveur. | Accueil sur <http://127.0.0.1:8000/>. |
| `Get-ChildItem media\covers` | Liste les images de couverture enregistrées. | Les fichiers présents, à comparer avant et après une suppression. |

## 6. Comment voir le résultat

Utiliser deux navigateurs (ou une fenêtre privée) pour avoir deux comptes connectés : **alice** et **bob**.

1. **Création** : connecté en alice, cliquer sur **Écrire**. Créer « Mon brouillon » sans changer le statut (Brouillon), puis « Mon premier article » au statut **Publié** avec une image.
2. **Accueil** : <http://127.0.0.1:8000/> affiche seulement l'article publié, en carte avec son image et ses compteurs. Le brouillon n'y apparaît pas.
3. **Mes articles** : <http://127.0.0.1:8000/mes-articles/> affiche les deux articles avec un badge « Brouillon » (gris) ou « Publié » (vert).
4. **Brouillon protégé** : copier l'adresse du brouillon (par exemple `/articles/mon-brouillon/`) et l'ouvrir en tant que bob → **404**. En tant que visiteur déconnecté → **404** aussi.
5. **Permissions** : en tant que bob, ouvrir `/articles/mon-premier-article/modifier/` → **403**. Même résultat avec `/supprimer/`.
6. **Visiteur** : déconnecté, ouvrir <http://127.0.0.1:8000/ecrire/> → redirection vers la connexion. Après connexion, on revient sur le formulaire d'écriture.
7. **Modification** : en tant qu'alice, modifier le titre de l'article publié. Message de confirmation, et l'adresse (le slug) ne change pas.
8. **Remplacement d'image** : noter le fichier avec `Get-ChildItem media\covers`, envoyer une nouvelle image, relancer la commande : l'ancien fichier a disparu.
9. **Suppression** : cliquer sur **Supprimer** → page de confirmation. Cliquer sur **Annuler** : rien n'est supprimé. Recommencer et confirmer : retour à « Mes articles », message de confirmation, et l'image a disparu de `media\covers`.
10. **Pagination** : publier 7 articles. L'accueil affiche 6 cartes et des boutons de page. La page 2 affiche le septième.

## 7. Tests de la phase

Fichier : `blog/tests.py`. La classe `ArticleViewTestCase` prépare les données communes : alice, bob, un article publié et un brouillon d'alice.

| Classe | Ce qu'elle vérifie |
|---|---|
| `HomePageTests` | L'accueil utilise `article_list.html` et `base.html`, charge Bootstrap. |
| `ArticleListViewTests` | Seuls les articles publiés sont listés (pas même les brouillons de l'auteur) ; ordre du plus récent au plus ancien ; 6 articles par page ; compteurs ; **2 requêtes SQL** seulement (`assertNumQueries`) ; message quand il n'y a aucun article. |
| `ArticleDetailViewTests` | Article publié visible par tous ; brouillon en 404 pour un visiteur et pour un autre utilisateur, visible par son auteur ; boutons Modifier et Supprimer réservés à l'auteur ; slug inconnu en 404. |
| `ArticleCreateViewTests` | Redirection d'un visiteur vers la connexion ; formulaire avec `multipart/form-data` ; auteur imposé par le serveur (un champ `author` falsifié est ignoré) ; statut brouillon par défaut ; titre et contenu obligatoires ; envoi d'une image valide ; refus d'un faux fichier image. |
| `ArticleUpdateViewTests` | Visiteur redirigé ; 403 pour un autre utilisateur, en GET comme en POST, sans modification ; 404 sur le brouillon d'un autre ; l'auteur modifie et le slug ne change pas. |
| `ArticleDeleteViewTests` | Visiteur redirigé ; GET affiche la confirmation sans supprimer ; 403 et 404 pour les autres ; l'auteur supprime et est redirigé vers « Mes articles ». |
| `MyArticlesViewTests` | Connexion obligatoire ; brouillons et articles publiés de l'utilisateur seulement ; liens de navigation. |
| `CoverImageCleanupTests` | Fichier supprimé avec l'article (directement, par la vue et en cascade avec l'auteur) ; ancien fichier supprimé quand l'image est remplacée ou retirée ; fichier conservé si l'image ne change pas ; **fichier conservé si la transaction est annulée** ; fichier conservé s'il est encore utilisé par un autre article. |

Deux techniques de test importantes :

- `TempMediaRootMixin` redirige `MEDIA_ROOT` vers un dossier temporaire, supprimé à la fin. Les tests ne laissent aucun fichier dans `media/`.
- `self.captureOnCommitCallbacks(execute=True)` : chaque test tourne dans une transaction qui n'est jamais validée, donc les fonctions `on_commit` ne s'exécuteraient pas. Ce bloc les capture et les exécute, comme si la transaction avait été validée.

```powershell
python manage.py test blog.tests.ArticleUpdateViewTests blog.tests.CoverImageCleanupTests -v 2
```

## 8. Questions possibles à l'oral

**Pourquoi une 404 pour le brouillon d'un autre, mais une 403 pour modifier son article publié ?**
L'article publié est public : on sait qu'il existe, on refuse seulement l'action (403). Le brouillon est privé : répondre 403 confirmerait son existence, alors que la 404 ne révèle rien.

**Pourquoi l'auteur n'est-il pas un champ du formulaire ?**
Sinon, un utilisateur pourrait publier au nom d'un autre en modifiant la requête. L'auteur est imposé dans `form_valid()` à partir de la session, qui est la seule source fiable.

**Masquer les boutons Modifier et Supprimer suffit-il à protéger les articles ?**
Non. Un utilisateur peut taper l'adresse directement ou envoyer une requête à la main. La protection réelle est dans les vues (`AuthorRequiredMixin`), testée en GET et en POST.

**Pourquoi un `order_by` explicite alors que le modèle a déjà `ordering` ?**
Les requêtes avec agrégation (`annotate(Count(...))`) ignorent le `Meta.ordering`. Sans ordre stable, la pagination peut répéter ou sauter des articles. On trie donc explicitement, avec `-pk` pour départager deux dates identiques.

**Pourquoi supprimer les fichiers avec `transaction.on_commit` ?**
Un fichier n'est pas dans la base : une annulation de transaction ne le restaure pas. Si on supprimait le fichier immédiatement et que la transaction échouait, l'article existerait encore mais pointerait vers une image disparue. `on_commit` attend que la base soit définitivement à jour.

**Pourquoi lire l'ancienne image en `pre_save` mais la supprimer en `post_save` ?**
En `pre_save`, la base contient encore l'ancienne valeur : c'est le seul moment où on peut la lire. Mais on ne supprime qu'en `post_save`, une fois l'enregistrement réussi. Si l'enregistrement échoue, rien n'est supprimé.

**Qu'apporte le QuerySet personnalisé ?**
La règle de visibilité est écrite une seule fois et réutilisée par trois vues. Si la règle change, on ne la modifie qu'à un seul endroit, et elle se lit comme une phrase : `Article.objects.visible_to(user)`.

**Comment prouver qu'il n'y a pas de problème N+1 ?**
Avec `assertNumQueries(2)` : le test échoue si l'affichage de la liste déclenche plus de deux requêtes, quel que soit le nombre d'articles.
