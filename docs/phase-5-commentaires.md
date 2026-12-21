# Phase 5 — Commentaires

[← Sommaire de la documentation](README.md)

## 1. Objectif de la phase

Permettre aux lecteurs de réagir sous les articles :

- afficher les commentaires sous chaque article, du plus ancien au plus récent ;
- proposer un formulaire d'ajout aux utilisateurs connectés, et une invitation à se connecter aux visiteurs ;
- réafficher la page avec les erreurs (et le texte saisi) si le commentaire est invalide ;
- permettre la suppression d'un commentaire par **son auteur** ou par **l'auteur de l'article**, et par personne d'autre.

## 2. Fichiers créés ou modifiés

| Fichier | Rôle |
|---|---|
| `blog/forms.py` | Ajout de `CommentForm` : un seul champ, le texte (2 000 caractères au maximum). |
| `blog/views.py` | `ArticleDetailView` gère maintenant l'ajout de commentaires (POST) ; nouvelle vue `CommentDeleteView`. |
| `blog/urls.py` | Nouvelle route `commentaires/<id>/supprimer/` (`comment_delete`). |
| `templates/blog/article_detail.html` | Section « Commentaires » : liste, boutons de suppression, formulaire ou invitation à se connecter. |
| `static/css/style.css` | Retour à la ligne des mots très longs dans les commentaires. |
| `blog/tests.py` | Tests de l'affichage, de l'ajout et de la suppression des commentaires. |

Le modèle `Comment` existait depuis la phase 2 : aucune migration n'est nécessaire.

## 3. Explication du code

### Le formulaire (`blog/forms.py`)

```python
class CommentForm(forms.ModelForm):
    content = forms.CharField(
        label="Votre commentaire",
        max_length=2000,
        widget=forms.Textarea(attrs={"rows": 3, "placeholder": "Écrivez votre commentaire…"}),
    )

    class Meta:
        model = Comment
        fields = ("content",)      # ni l'article ni l'auteur
```

- Le champ est redéclaré pour ajouter une **longueur maximale** : le modèle utilise un `TextField` sans limite.
- `CharField` retire les espaces au début et à la fin (`strip=True` par défaut). Un commentaire fait uniquement d'espaces devient vide, donc refusé comme champ obligatoire.
- Comme pour les articles, l'article et l'auteur ne sont pas des champs du formulaire : on ne peut pas les falsifier.

### Ajout d'un commentaire sur la page de l'article (`blog/views.py`)

```python
class ArticleDetailView(FormMixin, DetailView):
    form_class = CommentForm

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)          # contient aussi « form »
        context["comments"] = self.object.comments.select_related("author")
        return context
```

- `DetailView` affiche l'article. `FormMixin` ajoute la gestion d'un formulaire : `get_form()`, `form_valid()`, `form_invalid()`, et la variable `form` dans le template.
- C'est le schéma recommandé par la documentation de Django pour combiner un objet et un formulaire sur la même page.
- `select_related("author")` charge les auteurs des commentaires dans la même requête.

```python
    def post(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.path)      # ?next=/articles/<slug>/
        self.object = self.get_object()                 # 404 si l'article n'est pas visible
        form = self.get_form()
        if form.is_valid():
            return self.form_valid(form)
        return self.form_invalid(form)                  # réaffiche la page avec les erreurs
```

- **Visiteur** : redirection vers la connexion. Après connexion, il revient sur la page de l'article.
- `get_object()` utilise le même queryset que l'affichage (`visible_to`). Personne ne peut donc commenter le brouillon d'un autre : il reçoit une 404.
- `form_invalid()` (fourni par `FormMixin`) réaffiche la page de l'article avec le formulaire en erreur, les commentaires existants et le texte déjà saisi. Rien n'est perdu.

```python
    def form_valid(self, form):
        form.instance.article = self.object           # article de la page
        form.instance.author = self.request.user      # utilisateur connecté
        comment = form.save()
        messages.success(self.request, "Votre commentaire a été publié.")
        return redirect(f"{self.object.get_absolute_url()}#comment-{comment.pk}")
```

- Article et auteur sont imposés par le serveur.
- On **redirige** après l'enregistrement (schéma *Post/Redirect/Get*). Si l'utilisateur actualise la page, le navigateur ne renvoie pas le formulaire, ce qui évite un doublon.
- L'ancre `#comment-<id>` fait défiler la page jusqu'au nouveau commentaire.

### Suppression d'un commentaire (`blog/views.py`)

```python
class CommentDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    http_method_names = ["post"]            # un GET renvoie une erreur 405

    def get_queryset(self):
        visible_articles = Article.objects.visible_to(self.request.user)
        return Comment.objects.filter(article__in=visible_articles).select_related("article")

    def test_func(self):
        comment = self.get_object()
        user = self.request.user
        return user == comment.author or user == comment.article.author

    def get_success_url(self):
        return f"{self.object.article.get_absolute_url()}#comments"
```

- **La règle métier tient en une ligne** dans `test_func()` : l'auteur du commentaire ou l'auteur de l'article. Pour tout autre utilisateur connecté, Django renvoie une 403.
- `http_method_names = ["post"]` : la suppression ne se fait jamais par un simple lien. Il n'y a pas de page de confirmation séparée : la confirmation est demandée par le navigateur (voir le template).
- `get_queryset()` reprend la règle de visibilité : un commentaire posé sur un brouillon que l'utilisateur ne peut pas voir donne une 404.
- Après la suppression, l'utilisateur revient sur l'article, à la section des commentaires.

### Le template (`templates/blog/article_detail.html`)

```django
{% for comment in comments %}
    <div id="comment-{{ comment.pk }}" class="card mb-3 shadow-sm comment">
        <strong>{{ comment.author.username }}</strong>
        {% if comment.author == article.author %}<span class="badge text-bg-primary">Auteur</span>{% endif %}
        · {{ comment.created_at|date:"j F Y à H:i" }}

        {% if user == comment.author or user == article.author %}
            <form method="post" action="{% url 'comment_delete' comment.pk %}"
                  onsubmit="return confirm('Supprimer ce commentaire ?');">
                {% csrf_token %}
                <button type="submit" class="btn btn-sm btn-outline-danger">…</button>
            </form>
        {% endif %}

        {{ comment.content|linebreaksbr }}
    </div>
{% empty %}
    <p class="text-muted">Aucun commentaire pour le moment. Soyez le premier à réagir !</p>
{% endfor %}
```

- `{% empty %}` s'affiche quand la liste est vide.
- Le badge « Auteur » distingue les réponses de l'auteur de l'article.
- Le bouton de suppression n'est affiché qu'aux personnes autorisées. C'est du confort : la vraie protection est `test_func()` côté serveur.
- `onsubmit="return confirm(...)"` demande une confirmation. Si l'utilisateur clique sur « Annuler », le formulaire n'est pas envoyé.
- `linebreaksbr` conserve les retours à la ligne. Le texte reste échappé : un commentaire contenant `<script>` s'affiche tel quel, sans être exécuté (protection contre le XSS).

```django
{% if user.is_authenticated %}
    <form method="post" action="{{ article.get_absolute_url }}#comment-form" id="comment-form" novalidate>
        {% csrf_token %}
        {{ form|crispy }}
        <button type="submit" class="btn btn-primary">Publier le commentaire</button>
    </form>
{% else %}
    <a href="{% url 'login' %}?next={{ article.get_absolute_url|urlencode }}">Connectez-vous</a> …
{% endif %}
```

- Le formulaire est envoyé à l'adresse de l'article. L'ancre `#comment-form` ramène l'utilisateur au formulaire si une erreur s'affiche.
- Pour un visiteur, le lien de connexion contient `next` : il revient sur l'article après s'être connecté.

## 4. Notions Django expliquées simplement

- **`FormMixin`** : ajoute la gestion d'un formulaire à n'importe quelle vue. Combiné à `DetailView`, il permet d'afficher un objet et un formulaire sur la même page.
- **Post/Redirect/Get** : après un POST réussi, on redirige vers une page en GET. Actualiser la page ne renvoie donc pas le formulaire.
- **`redirect_to_login(next)`** : construit la redirection vers `LOGIN_URL` avec le paramètre `next`.
- **`http_method_names`** : liste des méthodes HTTP acceptées par une vue. Les autres reçoivent une 405.
- **`UserPassesTestMixin`** : une règle d'autorisation écrite dans `test_func()`. Un utilisateur connecté qui ne la respecte pas reçoit une 403.
- **`{% for %}…{% empty %}`** : une boucle avec un contenu de remplacement quand la liste est vide.
- **Échappement automatique** : Django remplace `<`, `>`, `&`… dans les variables affichées. Le texte des utilisateurs ne peut donc pas injecter de HTML ni de JavaScript.

## 5. Commandes PowerShell

| Commande | Ce qu'elle fait | Résultat attendu |
|---|---|---|
| `python manage.py check` | Vérifie la configuration. | `System check identified no issues (0 silenced).` |
| `python manage.py makemigrations --check --dry-run` | Vérifie qu'aucune migration ne manque (le modèle n'a pas changé). | `No changes detected` |
| `python manage.py test blog.tests.CommentCreateTests blog.tests.CommentDeleteTests -v 2` | Lance les tests d'ajout et de suppression des commentaires. | Chaque test suivi de `ok`. |
| `python manage.py test` | Lance tous les tests. | `OK` (109 tests à la fin de cette phase). |
| `python manage.py runserver` | Démarre le serveur. | Site sur <http://127.0.0.1:8000/>. |

## 6. Comment voir le résultat

Il faut trois comptes : **alice** (autrice d'un article publié), **bob** et **carol**. Utiliser une fenêtre normale et une fenêtre privée, en changeant de compte quand c'est nécessaire.

1. **Visiteur** : déconnecté, ouvrir un article publié d'alice. La section « Commentaires » affiche « Aucun commentaire pour le moment » et une invitation à se connecter, sans formulaire.
2. Cliquer sur **Connectez-vous** et se connecter en bob : retour automatique sur l'article.
3. **Ajout** : en bob, écrire « Très bon article ! » et publier. La page se recharge sur le commentaire avec l'alerte « Votre commentaire a été publié. ».
4. **Erreur** : publier un commentaire vide (ou seulement des espaces) → message d'erreur sous le champ, et les autres commentaires restent affichés.
5. **Actualiser** la page après un ajout (F5) : aucun doublon n'est créé.
6. **Sécurité de l'affichage** : publier `<b>gras</b>` → le texte s'affiche tel quel, sans mise en gras.
7. **Réponse de l'autrice** : en alice, commenter son propre article. Le badge « Auteur » apparaît à côté de son nom.
8. **Boutons de suppression** :
   - en bob, une corbeille n'apparaît que sur ses propres commentaires ;
   - en alice (autrice de l'article), une corbeille apparaît sur **tous** les commentaires ;
   - en carol, aucune corbeille n'apparaît sur les commentaires des autres.
9. **Suppression** : en alice, cliquer sur la corbeille d'un commentaire de bob → fenêtre « Supprimer ce commentaire ? ». Cliquer sur **Annuler** : rien ne se passe. Recommencer et cliquer sur **OK** : le commentaire disparaît et une alerte le confirme.
10. **Protection côté serveur** : ouvrir directement l'adresse `/commentaires/<id>/supprimer/` dans la barre d'adresse (requête GET) → erreur **405**.
11. **Compteur** : l'accueil et « Mes articles » affichent le nombre de commentaires à jour.

## 7. Tests de la phase

Fichier : `blog/tests.py`. La classe `CommentViewTestCase` reprend les données de la phase 4 (alice, bob, un article publié et un brouillon d'alice) et ajoute carol ainsi qu'un commentaire de bob.

| Classe | Ce qu'elle vérifie |
|---|---|
| `CommentDisplayTests` | Ordre chronologique ; un visiteur voit les commentaires et l'invitation à se connecter, sans formulaire ; un utilisateur connecté voit le formulaire ; message quand il n'y a aucun commentaire ; contenu échappé (`<script>` non exécuté) ; bouton de suppression visible pour l'auteur du commentaire et l'auteur de l'article, invisible pour les autres ; **2 requêtes SQL** seulement, quel que soit le nombre de commentaires. |
| `CommentCreateTests` | Visiteur redirigé vers la connexion, avec retour sur l'article ; commentaire créé avec le bon auteur et le bon article, et redirection vers son ancre ; message de confirmation ; auteur et article impossibles à falsifier ; commentaire vide refusé avec réaffichage de la page ; commentaire trop long refusé, texte saisi conservé ; brouillon d'un autre impossible à commenter (404) ; l'auteur peut commenter son propre brouillon. |
| `CommentDeleteTests` | Suppression par l'auteur du commentaire, puis par l'auteur de l'article ; 403 pour un autre utilisateur ; visiteur redirigé vers la connexion ; GET refusé (405) ; 404 pour un commentaire posé sur un brouillon invisible ou pour un commentaire inexistant. Dans chaque cas de refus, le test vérifie que le commentaire existe toujours. |

```powershell
python manage.py test blog.tests.CommentDisplayTests blog.tests.CommentCreateTests blog.tests.CommentDeleteTests -v 2
```

## 8. Questions possibles à l'oral

**Pourquoi l'ajout de commentaire se fait-il sur l'adresse de l'article plutôt que sur une adresse séparée ?**
En cas d'erreur, il faut réafficher la page complète : l'article, les commentaires et le formulaire avec son message d'erreur. Avec `FormMixin` + `DetailView`, la même vue sait afficher la page et traiter le formulaire, sans dupliquer de code.

**Pourquoi rediriger après l'ajout d'un commentaire ?**
C'est le schéma *Post/Redirect/Get*. Sans redirection, actualiser la page renverrait le POST et créerait un doublon. Après la redirection, la page affichée est un simple GET.

**Qui peut supprimer un commentaire, et où est-ce vérifié ?**
Son auteur et l'auteur de l'article. La règle est vérifiée dans `CommentDeleteView.test_func()`, côté serveur. Masquer le bouton dans le template n'est qu'un confort : un utilisateur pourrait envoyer le POST à la main, et il recevrait alors une 403.

**Pourquoi la suppression d'un commentaire n'a-t-elle pas de page de confirmation, contrairement aux articles ?**
Un commentaire est un contenu court : une confirmation dans le navigateur (`confirm()`) suffit et évite de quitter la page. La suppression reste protégée : POST uniquement, jeton CSRF, vérification des droits.

**Comment est-on protégé contre un commentaire contenant du code JavaScript ?**
Django échappe automatiquement les variables dans les templates : `<script>` devient `&lt;script&gt;` et s'affiche comme du texte. Un test vérifie ce comportement.

**Pourquoi limiter un commentaire à 2 000 caractères ?**
Pour éviter les abus (textes gigantesques) et garder des commentaires lisibles. La limite est dans le formulaire. Le modèle garde un `TextField`, la limite peut donc évoluer sans migration.

**Combien de requêtes SQL pour afficher un article avec 50 commentaires ?**
Deux : une pour l'article (avec son auteur et ses compteurs), une pour les commentaires (avec leurs auteurs grâce à `select_related`). Le test `test_no_n_plus_one_queries_on_comments` le garantit.
