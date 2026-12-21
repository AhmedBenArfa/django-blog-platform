# Phase 9 — Finitions

[← Sommaire de la documentation](README.md)

## 1. Objectif de la phase

Rendre l'application complète, agréable et présentable :

- une **recherche d'articles** dans le titre et le contenu, qui ne tient compte ni des majuscules ni des accents ;
- une **pagination partout**, qui conserve la recherche d'une page à l'autre ;
- des **pages d'erreur personnalisées** (404, 403, 500) ;
- un **favicon**, l'icône de l'onglet du navigateur ;
- une **navigation cohérente** : champ de recherche et lien actif mis en évidence ;
- une commande **`seed_demo`** qui génère des données de démonstration ;
- un **README complet** avec des captures d'écran, et les tests finaux.

## 2. Fichiers créés ou modifiés

| Fichier | Rôle |
|---|---|
| `blog/search.py` | Fonction SQLite `normalize_text()` (minuscules, sans accents) et fonction `search_articles()`. |
| `blog/apps.py` | Charge `search.py` au démarrage pour enregistrer la fonction SQLite. |
| `blog/views.py` | Nouvelle vue `SearchView`. |
| `blog/urls.py` | Nouvelle route `recherche/` (`search`). |
| `templates/blog/search.html` | Page de recherche : formulaire, nombre de résultats, cartes, pagination. |
| `templates/includes/pagination.html` | Liens de pagination construits avec `{% querystring %}`, pour garder `?q=…`. |
| `templates/base.html` | Champ de recherche, lien actif (`aria-current`), liens vers le favicon. |
| `templates/404.html`, `templates/403.html`, `templates/500.html` | Pages d'erreur personnalisées. |
| `static/favicon.svg`, `static/favicon.ico` | Icône du site : SVG pour les navigateurs récents, ICO multi-tailles (16 à 64 px) pour les autres. |
| `config/urls.py` | Route `/favicon.ico`, redirigée vers le fichier statique. |
| `blog/management/commands/seed_demo.py` | Commande de génération des données de démonstration. |
| `docs/screenshots/*.png` | Captures d'écran utilisées par le README. |
| `blog/tests.py` | Tests de la recherche, des finitions et de la commande `seed_demo`. |
| `README.md` | Version finale : fonctionnalités, feuille de route complète, captures d'écran, données de démonstration. |

## 3. Explication du code

### Une recherche qui ignore les accents (`blog/search.py`)

Avec SQLite, le filtre `icontains` n'ignore la casse que pour les lettres **ASCII** : rechercher « été » ne trouverait pas « Été », et « ete » ne trouverait pas « été ». Pour un site en français, ce n'est pas acceptable. On apprend donc à SQLite une nouvelle fonction, écrite en Python :

```python
def normalize_text(text):
    """« Été à Tunis » → « ete a tunis » (minuscules, sans accents)."""
    if text is None:
        return None
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


@receiver(connection_created)
def register_sqlite_functions(sender, connection, **kwargs):
    if connection.vendor == "sqlite":
        connection.connection.create_function("normalize_text", 1, normalize_text, deterministic=True)
```

- `casefold()` met en minuscules, de façon plus complète que `lower()`.
- `unicodedata.normalize("NFKD", …)` décompose « é » en « e » suivi d'un accent combinant, que l'on supprime ensuite.
- Le signal `connection_created` est envoyé à **chaque nouvelle connexion** à la base. On y déclare la fonction auprès de SQLite avec `create_function`, et le SQL peut ensuite l'appeler comme une fonction native.

```python
class NormalizeText(Func):
    function = "normalize_text"
    output_field = TextField()


def search_articles(queryset, query):
    terms = normalize_text(query).split()
    if not terms:
        return queryset.none()
    queryset = queryset.annotate(
        normalized_title=NormalizeText("title"),
        normalized_content=NormalizeText("content"),
    )
    for term in terms:   # chaque mot doit être présent (ET)
        queryset = queryset.filter(
            Q(normalized_title__contains=term) | Q(normalized_content__contains=term)
        )
    return queryset
```

- `Func` permet d'utiliser une fonction SQL dans l'ORM : `NormalizeText("title")` produit `normalize_text("blog_article"."title")`.
- On compare des textes **normalisés des deux côtés** : la recherche et la colonne.
- Chaque mot de la recherche doit apparaître dans le titre **ou** le contenu : « été tunis » trouve les articles qui contiennent les deux mots.
- Les caractères `%` et `_` saisis par l'utilisateur sont échappés par Django : ils ne servent pas de jokers SQL. Un test le vérifie.
- Une autre base de données n'aurait pas cette fonction : `search_articles()` revient alors à un simple `icontains`.

### La vue de recherche (`blog/views.py`)

```python
class SearchView(ListView):
    template_name = "blog/search.html"
    paginate_by = 6

    def get_queryset(self):
        self.query = self.request.GET.get("q", "").strip()[:100]
        articles = (
            Article.objects.published()
            .select_related("author__profile").with_counts().order_by("-created_at", "-pk")
        )
        return search_articles(articles, self.query)
```

- La recherche passe par **GET** (`/recherche/?q=tunis`) : elle ne modifie rien, et l'adresse des résultats peut être partagée ou mise en favori.
- On ne cherche que dans les articles **publiés**, même pour l'auteur d'un brouillon.
- La requête est limitée à 100 caractères.

### Une pagination qui garde la recherche (`templates/includes/pagination.html`)

```django
<a class="page-link" href="{% querystring page=number %}">{{ number }}</a>
```

- `{% querystring %}` (nouveauté de Django 5.1) reprend les paramètres de l'adresse actuelle et ne remplace que `page`. Sur `/recherche/?q=tunis`, le lien de la page 2 devient `?q=tunis&page=2`. Avec l'ancien `href="?page=2"`, la recherche était perdue.
- Ce fichier est inclus par toutes les listes : accueil, recherche, « Mes articles », fil, profils, abonnés et abonnements.

### La barre de navigation (`templates/base.html`)

```django
{% with current=request.resolver_match.url_name %}
    <a class="nav-link {% if current == 'home' %}active{% endif %}"
       {% if current == 'home' %}aria-current="page"{% endif %} href="{% url 'home' %}">Accueil</a>
    ...
    <form method="get" action="{% url 'search' %}" role="search">
        <input type="search" name="q" placeholder="Rechercher…" maxlength="100">
    </form>
{% endwith %}
```

- `request.resolver_match.url_name` donne le nom de la route affichée (`home`, `feed`…), ce qui permet de mettre en évidence le lien de la page courante.
- `aria-current="page"` annonce aussi ce lien actif aux lecteurs d'écran.
- Le champ de recherche est présent sur toutes les pages.

### Les pages d'erreur (`templates/404.html`, `403.html`, `500.html`)

- Django utilise automatiquement `404.html` (page introuvable) et `403.html` (accès refusé) s'ils existent dans les templates. Ces deux pages étendent `base.html` : elles gardent la barre de navigation et proposent des liens utiles (accueil, recherche, connexion).
- La 404 apparaît aussi pour le brouillon d'un autre, et la 403 quand on tente de modifier l'article d'un autre.
- `500.html` est **autonome** (elle n'étend pas `base.html`) : en cas d'erreur du serveur, Django l'affiche sans données de requête, et elle doit fonctionner même si l'erreur vient d'un template commun.
- Avec `DEBUG=True`, Django affiche à la place sa page technique de 404, plus utile pendant le développement. La page personnalisée apparaît avec `DEBUG=False`, et les tests la vérifient.

### Le favicon (`static/favicon.svg`, `static/favicon.ico`, `config/urls.py`)

```django
<link rel="icon" href="{% static 'favicon.svg' %}" type="image/svg+xml">
<link rel="icon" href="{% static 'favicon.ico' %}" sizes="any">
```

```python
path("favicon.ico", RedirectView.as_view(url=static_url("favicon.ico"), permanent=True)),
```

- Le SVG (un « B » blanc sur un carré bleu arrondi) reste net à toutes les tailles. L'ICO contient les tailles 16, 32, 48 et 64 pixels pour les navigateurs qui ne lisent pas le SVG.
- Les navigateurs demandent aussi `/favicon.ico` d'eux-mêmes, par exemple sur les pages de l'administration, qui n'utilisent pas `base.html`. Cette adresse renvoyait une 404, visible dans la console du navigateur depuis la phase 6 : elle redirige maintenant vers le fichier statique.

### Les données de démonstration (`blog/management/commands/seed_demo.py`)

```powershell
python manage.py seed_demo                 # crée les données
python manage.py seed_demo --reset         # supprime puis recrée les données de démonstration
python manage.py seed_demo --no-images     # sans images
python manage.py seed_demo --password XXX  # autre mot de passe pour les comptes de démonstration
```

- **Ce qui est créé :**
  - 5 auteurs (sarra, youssef, ines, karim, lina), avec nom, biographie et pour certains un avatar ;
  - 12 articles, dont 2 brouillons, avec des couvertures générées par Pillow (dégradés et cercles) ;
  - 14 commentaires, 17 « j'aime » et 10 abonnements ;
  - des dates étalées sur deux mois.
- **Une commande personnalisée** est une classe `Command` placée dans `management/commands/`. `add_arguments()` déclare les options et `handle()` fait le travail.
- **Tout ou rien :** la création se fait dans `transaction.atomic()`. En cas de problème, rien n'est enregistré.
- **Dates :** `created_at` est rempli automatiquement (`auto_now_add`). Pour l'antidater, on le modifie ensuite avec `update()`, qui ne passe pas par `save()`.
- **Sécurité :**
  - les comptes de démonstration ont un e-mail en `@demo.blog.local`, et `--reset` ne supprime **que** ces comptes ;
  - si un nom d'utilisateur de démonstration est déjà pris par un vrai compte, la commande s'arrête sans rien créer ;
  - elle refuse de s'exécuter si `DEBUG` est désactivé (site en production), sauf avec `--force`.
- **Mot de passe :** ces comptes ont un mot de passe **de démonstration** (`demo-blog-2026` par défaut, modifiable avec `--password`). Il est affiché à la fin de la commande et ne sert qu'à la démonstration locale.
- **Pas de doublons :** relancer la commande sans `--reset` ne crée rien de plus.

### Les captures d'écran du README (`docs/screenshots/`)

Les captures ont été prises sur un serveur de démonstration lancé avec des réglages temporaires : une base SQLite et un dossier `media` jetables, remplis par `seed_demo`. La base et les fichiers du projet ne sont pas touchés. On y voit l'accueil, un article avec ses commentaires, un profil, le fil « Mes abonnements », la recherche, le formulaire d'écriture et l'affichage sur mobile.

## 4. Notions Django expliquées simplement

- **`connection_created`** : un signal envoyé à chaque ouverture de connexion à la base, utile pour la configurer, ici pour ajouter une fonction à SQLite.
- **`Func`** : utiliser une fonction SQL (existante ou ajoutée) dans les requêtes de l'ORM.
- **`{% querystring %}`** : construire une adresse à partir des paramètres actuels en en remplaçant quelques-uns (Django 5.1+).
- **`request.resolver_match`** : informations sur la route qui a traité la requête (nom, paramètres).
- **Templates d'erreur** : `404.html`, `403.html` et `500.html` à la racine des templates sont utilisés automatiquement par Django.
- **`RedirectView`** : une vue générique qui redirige vers une autre adresse (301 si `permanent=True`).
- **Commandes de gestion** : `python manage.py <nom>` lance une classe `Command` du dossier `management/commands/` d'une application.
- **`call_command`** : lancer une commande de gestion depuis Python, par exemple dans un test.

## 5. Commandes PowerShell

| Commande | Ce qu'elle fait | Résultat attendu |
|---|---|---|
| `python manage.py check` | Vérifie la configuration. | `System check identified no issues (0 silenced).` |
| `python manage.py makemigrations --check --dry-run` | Vérifie qu'aucune migration ne manque. | `No changes detected` |
| `python manage.py seed_demo` | Crée les données de démonstration. | `Données de démonstration créées : 5 auteurs, 12 articles (2 brouillons), 14 commentaires, 17 « j'aime », 10 abonnements.` |
| `python manage.py seed_demo --reset` | Recrée les données de démonstration (les autres comptes ne sont pas touchés). | `5 comptes de démonstration supprimés.` puis le même message. |
| `python manage.py test blog.tests.SearchTests blog.tests.SiteFinishingTests blog.tests.SeedDemoCommandTests -v 2` | Lance les tests de la phase. | Chaque test suivi de `ok`. |
| `python manage.py test` | Lance tous les tests. | `OK` (217 tests à la fin du projet). |
| `python scripts/build_docs_pdf.py` | Régénère les PDF de la documentation. | La liste des PDF générés dans `docs\pdf\`. |

Dans l'invite de commandes `cmd.exe`, activer d'abord l'environnement avec `venv\Scripts\activate.bat`. Les commandes `python manage.py …` sont ensuite identiques.

## 6. Comment voir le résultat

1. `python manage.py seed_demo`, puis `python manage.py runserver`.
2. **Accueil** : des articles avec leurs couvertures, auteurs, avatars et compteurs. Le favicon bleu « B » apparaît dans l'onglet.
3. **Recherche** :
   - taper `ete` dans le champ de la barre de navigation : « Un été à Sidi Bou Saïd » est trouvé, malgré les accents ;
   - essayer `TUNIS`, puis `medina` : majuscules et accents sont ignorés ;
   - essayer `été django` : aucun résultat, car aucun article ne contient les deux mots ;
   - sur une recherche avec plusieurs pages de résultats, la page 2 conserve `?q=…` dans l'adresse.
4. **Connexion** avec un compte de démonstration, par exemple `youssef` avec le mot de passe `demo-blog-2026` :
   - **Mes abonnements** affiche les articles de sarra et karim ;
   - le lien de la page courante est mis en évidence dans la barre de navigation.
5. **Page 404** : avec `DEBUG=True`, Django affiche sa page technique. Pour voir la page personnalisée, mettre `DJANGO_DEBUG=False` dans `.env`, relancer `runserver`, puis ouvrir <http://127.0.0.1:8000/page-inexistante/>. Avec `DEBUG=False`, Django ne sert plus les fichiers statiques : la page s'affiche avec Bootstrap (chargé depuis le CDN), mais sans `style.css`. Remettre ensuite `DJANGO_DEBUG=True`.
6. **Page 403** : en youssef, ouvrir `/articles/bien-demarrer-avec-django-52/modifier/` (article de sarra) → « Accès refusé ».
7. **Favicon** : ouvrir <http://127.0.0.1:8000/admin/>. L'onglet affiche aussi l'icône, grâce à la redirection de `/favicon.ico`.
8. **Remise à zéro** : `python manage.py seed_demo --reset` recrée les données de démonstration sans toucher aux autres comptes, comme le superutilisateur.

## 7. Tests de la phase

Fichier : `blog/tests.py`.

| Classe | Ce qu'elle vérifie |
|---|---|
| `SearchTests` | Recherche dans le titre et le contenu ; **insensible aux majuscules et aux accents** (`ÉTÉ`, `ete`, `Medina`, `generiques`…) ; tous les mots doivent être présents ; les brouillons ne sont jamais trouvés, même par leur auteur ; `%` et `_` ne sont pas des jokers ; recherche vide (formulaire seul) ; nombre de résultats et message « aucun résultat » ; **la pagination conserve `?q=`** ; champ de recherche dans la barre de navigation. |
| `SiteFinishingTests` | Fichiers du favicon présents et déclarés dans les pages ; `/favicon.ico` redirige (301) vers le fichier statique ; page 404 personnalisée (adresse inconnue et brouillon d'un autre) ; page 403 personnalisée ; `500.html` s'affiche sans requête ; lien actif de la navigation. |
| `SeedDemoCommandTests` | Création des 5 auteurs, 12 articles (dont 2 brouillons), commentaires, « j'aime » et abonnements, avec profils et mot de passe de démonstration ; mot de passe personnalisé ; images de couverture et avatars générés ; pas de doublons au second lancement ; `--reset` ne touche que les comptes de démonstration et supprime leurs fichiers ; arrêt sans rien créer en cas de conflit de nom ; refus quand `DEBUG` est désactivé, sauf avec `--force`. |

Les tests de la commande utilisent `call_command()` et `TempMediaRootMixin` : les images générées vont dans un dossier temporaire.

```powershell
python manage.py test
```

Les **217 tests** du projet passent.

## 8. Questions possibles à l'oral

**Pourquoi ne pas simplement utiliser `icontains` pour la recherche ?**
Avec SQLite, `icontains` ne gère la casse que pour les lettres ASCII et ne gère pas les accents. « ete » ne trouverait pas « été », ni « ÉTÉ » « été ». En ajoutant à SQLite une fonction Python qui normalise le texte, on compare des textes sans majuscules ni accents des deux côtés. Les tests couvrent ces cas.

**La recherche est-elle rapide ?**
Elle parcourt tous les articles publiés et normalise leur texte : c'est largement suffisant pour un blog de quelques milliers d'articles. Pour un très gros volume, on passerait à une recherche plein texte : FTS5 avec SQLite, ou la recherche de `django.contrib.postgres` avec PostgreSQL.

**Pourquoi la recherche utilise-t-elle GET et pas POST ?**
Elle ne modifie aucune donnée. En GET, l'adresse des résultats (`/recherche/?q=tunis`) peut être partagée, mise en favori, et la pagination la conserve.

**Comment Django choisit-il la page 404 personnalisée ?**
Quand une vue lève `Http404` (par exemple `get_object_or_404`) et que `DEBUG` vaut `False`, Django affiche le template `404.html`. De même, `PermissionDenied` affiche `403.html`. La page 500 est autonome, car elle doit s'afficher même si le reste du site est en panne.

**À quoi sert la commande `seed_demo`, et comment évite-t-elle d'abîmer de vraies données ?**
Elle remplit la base de contenus réalistes pour une démonstration ou des captures d'écran. Elle ne supprime que les comptes en `@demo.blog.local`, s'arrête si un nom est déjà pris, travaille dans une transaction (tout ou rien) et refuse de tourner quand `DEBUG` est désactivé.

**Pourquoi deux fichiers pour le favicon ?**
Le SVG reste net à toutes les tailles, mais certains navigateurs ou contextes (marque-pages, anciennes versions) attendent un ICO. Et la redirection de `/favicon.ico` évite une erreur 404 sur les pages qui ne déclarent pas d'icône, comme l'administration.

**Comment avez-vous vérifié l'application dans son ensemble ?**
Il y a trois niveaux :

- **217 tests automatiques**, sur les modèles, les vues, les permissions, les réponses JSON, le nombre de requêtes et les fichiers ;
- `python manage.py check` ;
- à chaque phase avec JavaScript, un essai dans un vrai navigateur, sur une base temporaire : clics, absence de rechargement, fonctionnement sans JavaScript, erreurs de la console.
