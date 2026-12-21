# Phase 6 — « J'aime » en JavaScript

[← Sommaire de la documentation](README.md)

## 1. Objectif de la phase

Permettre d'aimer un article d'un simple clic, **sans recharger la page** :

- une vue `toggle_like` qui ajoute ou retire le « j'aime » (bascule) et répond en JSON ;
- un script `likes.js` en JavaScript natif qui appelle cette vue avec `fetch`, en envoyant le jeton CSRF ;
- un compteur et un bouton mis à jour instantanément ;
- un **fonctionnement de secours sans JavaScript** : le bouton reste un vrai formulaire qui recharge la page ;
- un « j'aime » **réservé aux articles publiés** : on peut aimer ses propres articles publiés, mais aucun brouillon, même le sien.

## 2. Fichiers créés ou modifiés

| Fichier | Rôle |
|---|---|
| `blog/models.py` | Nouvelle méthode `with_user_like(user)` du QuerySet : l'utilisateur aime-t-il déjà l'article ? |
| `blog/views.py` | Nouvelle vue fonction `toggle_like` ; le détail d'un article utilise `with_user_like`. |
| `blog/urls.py` | Nouvelle route `articles/<slug>/aimer/` (`toggle_like`). |
| `static/js/likes.js` | Envoi du « j'aime » avec `fetch` et mise à jour du bouton. |
| `templates/blog/article_detail.html` | Bouton « j'aime » (formulaire POST) ou lien de connexion pour un visiteur ; chargement de `likes.js`. |
| `blog/tests.py` | Tests de la vue (JSON, secours sans JavaScript, CSRF, permissions) et du bouton. |

Le modèle `Like` et sa contrainte `unique_like` existent depuis la phase 2 : aucune migration n'est nécessaire.

## 3. Explication du code

### Savoir si l'utilisateur aime déjà l'article (`blog/models.py`)

```python
def with_user_like(self, user):
    if not user.is_authenticated:
        return self.annotate(user_has_liked=models.Value(False))      # visiteur : toujours faux
    return self.annotate(
        user_has_liked=models.Exists(
            Like.objects.filter(article=models.OuterRef("pk"), user=user)
        )
    )
```

- `Exists(...)` produit une sous-requête SQL `EXISTS (...)` : la réponse (vrai ou faux) est calculée **dans la même requête** que l'article.
- `OuterRef("pk")` désigne l'identifiant de l'article de la requête principale.
- Pour un visiteur, on n'interroge pas la base : la valeur est simplement `False`.
- Grâce à cela, la page d'un article reste à **2 requêtes** (article + commentaires) pour un visiteur.

### La vue `toggle_like` (`blog/views.py`)

```python
def is_fetch_request(request):
    return request.headers.get("X-Requested-With") == "XMLHttpRequest"

@require_POST
def toggle_like(request, slug):
    article = get_object_or_404(Article.objects.published(), slug=slug)
    article_url = article.get_absolute_url()
```

- `@require_POST` : un GET reçoit une erreur 405. Une simple visite d'adresse ne peut donc jamais modifier les données.
- Seuls les articles **publiés** sont acceptés (`published()`, et non `visible_to()`). Un brouillon donne une 404, **même pour son auteur** : un « j'aime » exprime l'avis d'un lecteur sur un article public, il n'a pas de sens sur un texte encore en préparation. L'auteur peut en revanche aimer ses propres articles publiés.
- `is_fetch_request()` distingue l'appel de `likes.js` (qui envoie l'en-tête `X-Requested-With`) de l'envoi classique du formulaire. On ne se fie pas à l'en-tête `Accept`, parce que les navigateurs envoient `*/*` même pour un formulaire classique.

```python
    if not request.user.is_authenticated:
        if is_fetch_request(request):
            login_url = f"{resolve_url(settings.LOGIN_URL)}?{urlencode({'next': article_url})}"
            return JsonResponse({"error": "...", "login_url": login_url}, status=401)
        return redirect_to_login(article_url)
```

- **Pourquoi pas `@login_required` ?** Ce décorateur répond par une redirection. Or `fetch` suit les redirections **en silence** : le script recevrait le HTML de la page de connexion au lieu du JSON attendu. On répond donc **401** (« non authentifié ») avec l'adresse de connexion, et le script y envoie l'utilisateur.
- Pour l'envoi sans JavaScript, on garde la redirection classique vers la connexion, avec retour sur l'article.
- Ce cas se produit surtout quand la session a expiré pendant que la page était ouverte : un visiteur ne voit pas de formulaire, seulement un lien de connexion.

```python
    like, created = Like.objects.get_or_create(user=request.user, article=article)
    if not created:
        like.delete()
    liked = created
    likes_count = article.likes.count()

    if is_fetch_request(request):
        return JsonResponse({"liked": liked, "likes_count": likes_count})

    messages.success(...) if liked else messages.info(...)
    return redirect(f"{article_url}#like")
```

- **La bascule** : `get_or_create` crée le « j'aime » s'il n'existe pas (`created=True`). S'il existait déjà, on le supprime.
- **Double clic simultané** : si deux requêtes tentent de créer le même « j'aime », la contrainte `unique_like` refuse la seconde, et `get_or_create` relit alors la ligne existante au lieu de planter.
- La réponse JSON contient tout ce dont le script a besoin : le nouvel état et le nouveau total, recalculé en base (y compris les « j'aime » des autres utilisateurs).
- **Secours sans JavaScript** : un message, puis une redirection vers l'article, à l'ancre `#like`.

### Le bouton (`templates/blog/article_detail.html`)

```django
{% if not article.is_published %}
    {# Pas de « j'aime » sur un brouillon, même pour son auteur. #}
{% elif user.is_authenticated %}
    <form method="post" action="{% url 'toggle_like' article.slug %}" data-like-form>
        {% csrf_token %}
        <button type="submit"
                class="btn btn-sm {% if article.user_has_liked %}btn-danger{% else %}btn-outline-danger{% endif %}"
                aria-pressed="{{ article.user_has_liked|yesno:'true,false' }}">
            <i class="bi {% if article.user_has_liked %}bi-heart-fill{% else %}bi-heart{% endif %}" aria-hidden="true"></i>
            <span data-like-count aria-live="polite">{{ article.likes_count }}</span>
            <span class="visually-hidden">j'aime</span>
        </button>
    </form>
{% else %}
    <a href="{% url 'login' %}?next=…" class="btn btn-sm btn-outline-danger">…</a>
{% endif %}
...
{% block extra_js %}
    <script src="{% static 'js/likes.js' %}" defer></script>
{% endblock %}
```

- Sur un brouillon, le bouton n'est pas affiché du tout. La vue refuse aussi la requête (404) : masquer le bouton n'est qu'un confort, la règle est appliquée côté serveur.
- **Amélioration progressive** : le bouton est d'abord un vrai formulaire POST qui marche partout. Le JavaScript ne fait que l'améliorer.
- L'état initial (rouge plein ou contour, cœur plein ou vide) est calculé par le serveur grâce à `user_has_liked`.
- `data-like-form` et `data-like-count` sont des repères pour le script. On évite ainsi de dépendre des classes CSS, qui servent au style.
- **Accessibilité** : `aria-pressed` annonce un bouton à bascule, `aria-live="polite"` fait lire le nouveau total par les lecteurs d'écran, `visually-hidden` ajoute le mot « j'aime » pour eux seuls.
- `defer` : le script s'exécute une fois la page analysée, sans bloquer son affichage.

### Le script (`static/js/likes.js`)

```javascript
async function handleSubmit(event) {
    event.preventDefault();                         // on remplace l'envoi classique
    const form = event.currentTarget;
    const button = form.querySelector("button");
    const csrfToken = form.querySelector("input[name=csrfmiddlewaretoken]").value;

    button.disabled = true;                         // pas de double clic pendant la requête
    try {
        const response = await fetch(form.action, {
            method: "POST",
            headers: {
                "X-CSRFToken": csrfToken,
                "X-Requested-With": "XMLHttpRequest",
                "Accept": "application/json",
            },
            credentials: "same-origin",
        });
```

- `preventDefault()` empêche le rechargement de la page.
- **Jeton CSRF** : il est déjà présent dans le formulaire grâce à `{% csrf_token %}`. Le script le lit et l'envoie dans l'en-tête `X-CSRFToken`, que Django accepte à la place du champ de formulaire.
- `credentials: "same-origin"` envoie le cookie de session : la vue sait qui est connecté.
- `async` / `await` : on attend la réponse sans bloquer la page.

```javascript
        if (response.status === 401) {                  // session expirée
            const data = await response.json();
            window.location.href = data.login_url;
            return;
        }
        if (!response.ok) {
            throw new Error("Réponse inattendue du serveur : " + response.status);
        }
        const data = await response.json();
        updateButton(button, data.liked, data.likes_count);
    } catch (error) {
        console.error(error);
        form.submit();                                  // secours : envoi classique
    } finally {
        button.disabled = false;
    }
}
```

- 401 : redirection vers la connexion, puis retour sur l'article.
- Toute autre erreur (réseau, serveur…) : on bascule sur l'envoi classique du formulaire. `form.submit()` ne redéclenche pas l'événement `submit`, il n'y a donc pas de boucle.
- `finally` réactive le bouton dans tous les cas.

```javascript
function updateButton(button, liked, likesCount) {
    button.classList.toggle("btn-danger", liked);
    button.classList.toggle("btn-outline-danger", !liked);
    button.setAttribute("aria-pressed", liked ? "true" : "false");
    const icon = button.querySelector("i");
    icon.classList.toggle("bi-heart-fill", liked);
    icon.classList.toggle("bi-heart", !liked);
    button.querySelector("[data-like-count]").textContent = likesCount;
}
```

- `classList.toggle(nom, condition)` ajoute la classe si la condition est vraie et la retire sinon.
- `textContent` (et non `innerHTML`) : on insère du texte, jamais du HTML.
- L'ensemble du script est enveloppé dans une fonction exécutée immédiatement (`(function () { ... })();`) et en mode strict : aucune variable ne fuit dans la page.

## 4. Notions Django (et JavaScript) expliquées simplement

- **Vue fonction** : une simple fonction `def vue(request, ...)` qui renvoie une réponse. C'est plus direct qu'une classe pour une action ponctuelle comme « aimer ».
- **`@require_POST`** : un décorateur qui refuse toute autre méthode que POST (erreur 405).
- **`JsonResponse`** : une réponse au format JSON, avec l'en-tête `Content-Type: application/json`. Elle peut porter un code d'état (`status=401`).
- **`get_or_create`** : récupère un objet ou le crée s'il n'existe pas, et indique ce qui s'est passé (`created`).
- **`Exists` / `OuterRef`** : une sous-requête SQL qui répond par vrai ou faux pour chaque ligne de la requête principale.
- **Codes HTTP utilisés** : 200 (succès), 401 (non connecté), 403 (refusé, par exemple jeton CSRF absent), 404 (introuvable), 405 (méthode non autorisée).
- **CSRF avec `fetch`** : Django lit le jeton dans le champ `csrfmiddlewaretoken` d'un formulaire **ou** dans l'en-tête `X-CSRFToken`. Sans jeton, le middleware répond 403 avant même d'appeler la vue.
- **`fetch`** : la fonction du navigateur pour envoyer une requête HTTP depuis JavaScript sans recharger la page.
- **Amélioration progressive** : construire d'abord une page qui fonctionne sans JavaScript, puis l'améliorer avec JavaScript.

## 5. Commandes PowerShell

| Commande | Ce qu'elle fait | Résultat attendu |
|---|---|---|
| `python manage.py check` | Vérifie la configuration. | `System check identified no issues (0 silenced).` |
| `python manage.py makemigrations --check --dry-run` | Vérifie qu'aucune migration ne manque. | `No changes detected` |
| `python manage.py test blog.tests.LikeViewTests blog.tests.LikeButtonTests -v 2` | Lance les tests du « j'aime ». | Chaque test suivi de `ok`. |
| `python manage.py test` | Lance tous les tests. | `OK` (128 tests à la fin de cette phase). |
| `python manage.py findstatic js/likes.js` | Vérifie que Django trouve le script. | `Found 'js/likes.js' here: ...\static\js\likes.js` |
| `python manage.py runserver` | Démarre le serveur. | Site sur <http://127.0.0.1:8000/>. |

## 6. Comment voir le résultat

Préparer deux comptes : **alice** (autrice d'un article publié) et **bob**.

1. En bob, ouvrir l'article d'alice. À droite de la date, le bouton « cœur » est en contour, avec le compteur à 0.
2. Ouvrir les outils de développement du navigateur (**F12**), onglet **Réseau** (*Network*).
3. Cliquer sur le cœur :
   - le bouton devient rouge plein, le cœur se remplit, le compteur passe à 1 ;
   - la page **ne se recharge pas** : la barre de défilement ne bouge pas ;
   - dans l'onglet Réseau, une requête `aimer/` de type `fetch` apparaît. Sa réponse est `{"liked": true, "likes_count": 1}`, et ses en-têtes contiennent `X-CSRFToken`.
4. Cliquer à nouveau : retour au contour, compteur à 0, réponse `{"liked": false, "likes_count": 0}`.
5. Aimer à nouveau, puis actualiser la page (F5) : le bouton reste rouge, car l'état vient du serveur.
6. En alice : le compteur affiche 1, mais son bouton est en contour, puisque c'est bob qui aime.
7. **Sans JavaScript** : dans les outils de développement, désactiver JavaScript (dans Chrome : Ctrl+Maj+P, puis « Disable JavaScript »), puis recharger la page. Cliquer sur le cœur : la page se recharge avec le message « Vous aimez cet article. » et le compteur est à jour. Réactiver JavaScript ensuite.
8. **Visiteur** : déconnecté, le cœur est un lien. Le cliquer mène à la connexion, puis ramène sur l'article.
9. **Session expirée** : en bob, ouvrir l'article dans un onglet, se déconnecter dans un autre onglet, revenir au premier et cliquer sur le cœur. La page de connexion s'ouvre (réponse 401 de la vue).
10. **Protection** : ouvrir l'adresse `/articles/<slug>/aimer/` dans la barre d'adresse (GET) → erreur **405**.
11. **Brouillon** : en alice, ouvrir un de ses brouillons. Aucun bouton cœur n'est affiché (seul le nombre de commentaires reste). Ses articles publiés, eux, ont bien le bouton : elle peut les aimer.

## 7. Tests de la phase

Fichier : `blog/tests.py`.

| Classe | Ce qu'elle vérifie |
|---|---|
| `LikeViewTests` | Bascule avec réponses JSON (`liked`, `likes_count`) et en-tête `application/json` ; total incluant les « j'aime » des autres ; secours sans JavaScript (redirection vers `#like` et messages) ; visiteur : 401 avec l'adresse de connexion en JSON, ou redirection sans JavaScript ; GET refusé (405) ; brouillon d'un autre (404) ; **brouillon de l'auteur lui-même refusé (404, avec ou sans JavaScript)** ; l'auteur peut aimer son propre article publié ; article inexistant (404) ; **jeton CSRF obligatoire** : 403 sans jeton, succès avec le jeton dans l'en-tête `X-CSRFToken`. |
| `LikeButtonTests` | Un visiteur voit le compteur et un lien de connexion, sans formulaire ; état « non aimé » (`aria-pressed="false"`) ; état « aimé » (`aria-pressed="true"`, cœur plein) ; aucun bouton sur un brouillon, même pour son auteur ; bouton présent pour l'auteur sur son article publié ; le « j'aime » d'un autre utilisateur ne colore pas le bouton ; le script est chargé et existe bien dans les fichiers statiques. |

Deux points techniques :

- Le client de test de Django **désactive la vérification CSRF** par défaut. Le test `test_csrf_token_is_required` crée donc un client avec `Client(enforce_csrf_checks=True)` pour reproduire le comportement d'un vrai navigateur.
- Les tests simulent l'appel de `likes.js` en ajoutant l'en-tête `X-Requested-With: XMLHttpRequest` (`HTTP_X_REQUESTED_WITH` dans le client de test).

Le JavaScript lui-même n'est pas exécuté par les tests Django, qui ne lancent pas de navigateur. Son comportement se vérifie avec le scénario de la section 6.

```powershell
python manage.py test blog.tests.LikeViewTests blog.tests.LikeButtonTests -v 2
```

## 8. Questions possibles à l'oral

**Pourquoi un fonctionnement sans JavaScript ?**
Le script peut ne pas se charger : réseau lent, extension qui bloque, erreur. Le bouton reste un vrai formulaire POST qui marche partout. Le JavaScript ne fait qu'améliorer l'expérience : c'est l'amélioration progressive.

**Comment le jeton CSRF est-il envoyé avec `fetch` ?**
Le formulaire contient déjà le jeton (`{% csrf_token %}`). Le script le lit et l'envoie dans l'en-tête `X-CSRFToken`. Sans ce jeton, le middleware CSRF de Django répond 403 avant d'exécuter la vue. Un test le vérifie avec `enforce_csrf_checks=True`.

**Pourquoi répondre 401 au lieu d'utiliser `@login_required` ?**
`@login_required` répond par une redirection, que `fetch` suit sans prévenir : le script recevrait du HTML au lieu du JSON. Une réponse 401 avec l'adresse de connexion permet au script de rediriger l'utilisateur proprement.

**Que se passe-t-il si l'utilisateur clique deux fois très vite ?**
Le bouton est désactivé pendant la requête. Et même si deux requêtes arrivaient en même temps, la contrainte `unique_like` empêche le doublon en base, et `get_or_create` gère ce cas.

**Pourquoi le serveur renvoie-t-il le total, au lieu que le script fasse +1 ou −1 ?**
D'autres utilisateurs peuvent aimer l'article en même temps. Le serveur renvoie le vrai total, recalculé en base : l'affichage reste juste.

**Pourquoi ne peut-on pas aimer un brouillon, même le sien ?**
Un « j'aime » est la réaction d'un lecteur à un article public. Un brouillon n'est visible que par son auteur et peut encore changer complètement : un « j'aime » n'y aurait pas de sens. La vue n'accepte donc que `Article.objects.published()`, et le bouton est masqué sur les brouillons. En revanche, l'auteur peut aimer ses propres articles publiés : aucune règle métier ne l'interdit.

**Pourquoi une vue fonction plutôt qu'une vue basée sur une classe ?**
C'est une action simple (une méthode, une réponse JSON) sans formulaire ni template. Une fonction de quelques lignes est plus lisible qu'une classe générique détournée de son usage. C'est la convention du projet pour les actions AJAX.

**Comment le serveur sait-il si l'utilisateur aime déjà l'article, sans requête supplémentaire ?**
Grâce à `with_user_like()` : une sous-requête `EXISTS` ajoutée à la requête de l'article. Le résultat arrive avec l'article, dans la même requête SQL.

**Pourquoi utiliser `textContent` plutôt que `innerHTML` dans le script ?**
`textContent` insère du texte brut : même si la réponse contenait du HTML, il ne serait jamais interprété. C'est une bonne habitude contre les injections (XSS).
