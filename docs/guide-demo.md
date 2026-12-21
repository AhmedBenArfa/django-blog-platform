# Guide de démonstration

[← Sommaire de la documentation](README.md)

Parcours complet de l'application, à dérouler devant un public. Il est complété à chaque phase : seules les fonctionnalités déjà réalisées y figurent.

Projet réalisé en binôme par **Ahmed Ben Arfa** et **Hager Khlas** dans le cadre du cours de **Programmation web** à **ESPRIT**.

## Préparation (avant la présentation)

```powershell
cd django-blog-platform
.\venv\Scripts\Activate.ps1
python manage.py migrate
python manage.py test          # montrer que tous les tests passent
python manage.py createsuperuser
python manage.py runserver
```

### Créer le superutilisateur (une seule fois)

Le guide détaillé (questions posées par la console, règles de mot de passe, messages d'erreur) se trouve dans le [README, section « Créer le superutilisateur »](../README.md#créer-le-superutilisateur-administrateur). En résumé :

1. Activer l'environnement virtuel : l'invite doit commencer par `(venv)`. Dans PowerShell, `.\venv\Scripts\Activate.ps1` ; dans l'invite de commandes `cmd.exe`, `venv\Scripts\activate.bat`. Sinon, l'erreur `No module named 'dotenv'` apparaît. Ensuite : `python manage.py createsuperuser`.
2. `Nom d’utilisateur (leave blank to use '…'):` → `admin`
3. `Adresse électronique:` → une adresse valide, par exemple `admin@exemple.com`
4. `Password:` puis `Password (again):` → le même mot de passe deux fois. **Rien ne s'affiche pendant la frappe**, c'est normal. Au moins 8 caractères, pas un mot de passe courant, pas uniquement des chiffres, pas trop proche du nom d'utilisateur.
5. Si Django affiche une règle non respectée puis `Bypass password validation and create user anyway? [y/N]:`, répondre `N` et choisir un meilleur mot de passe.
6. Message attendu : `Superuser created successfully.`

Vérifications avant la présentation :

- <http://127.0.0.1:8000/admin/> : la connexion fonctionne et les sections **Blog** et **Comptes** sont visibles ;
- **Comptes › Profils** : le profil de `admin` existe déjà (création automatique par le signal `post_save`) ;
- <http://127.0.0.1:8000/auteurs/admin/> : la page publique du superutilisateur s'affiche.

### Données de démonstration (facultatif)

Pour présenter un site déjà rempli : `python manage.py seed_demo`. Cette commande crée 5 auteurs (`sarra`, `youssef`, `ines`, `karim`, `lina`), avec le mot de passe de démonstration `demo-blog-2026`, ainsi que leurs articles, commentaires, « j'aime » et abonnements. On peut alors utiliser `youssef` à la place de `bob` dans les étapes ci-dessous. `python manage.py seed_demo --reset` remet ces données à zéro sans toucher aux autres comptes.

Préparer deux fenêtres de navigateur : une fenêtre normale et une fenêtre de navigation privée. On peut ainsi être connecté avec deux comptes différents en même temps.

Comptes utilisés dans ce guide :

| Compte | Rôle |
|---|---|
| `admin` | Superutilisateur créé avec `createsuperuser` |
| `alice` | Créé pendant la démonstration (fenêtre normale) |
| `bob` | Créé pendant la démonstration (fenêtre privée) |

## 1. Présentation générale (phase 1)

1. Présenter le projet et le binôme : une plateforme de blog multi-utilisateurs réalisée par Ahmed Ben Arfa et Hager Khlas pour le cours de Programmation web (ESPRIT), avec Django 5.2, SQLite et Bootstrap 5.3.
2. Ouvrir <http://127.0.0.1:8000/> : interface en français, Bootstrap, barre de navigation, pied de page.
3. Réduire la fenêtre : la barre de navigation se replie (affichage adapté aux mobiles).
4. Montrer `.env.example` et expliquer que la clé secrète n'est jamais dans le dépôt.

## 2. Inscription et connexion (phase 3)

1. Fenêtre normale : **Inscription**.
   - Montrer une erreur : mots de passe différents, puis mot de passe `12345678` (refusé car trop courant et entièrement numérique).
   - Créer le compte `alice` avec l'e-mail `alice@exemple.com` : connexion automatique et message de bienvenue.
2. Fenêtre privée : essayer de créer `bob` avec l'e-mail `ALICE@exemple.com` → « Un compte utilise déjà cette adresse e-mail. ». Créer ensuite `bob` avec `bob@exemple.com`.
3. Fenêtre normale : **Déconnexion** (message de confirmation), puis **Connexion** avec `alice`.
4. Montrer que l'adresse `/comptes/deconnexion/` ouverte directement (GET) renvoie une erreur 405 : la déconnexion n'est possible qu'en POST.

## 3. Administration et modèles (phase 2)

1. Se connecter sur <http://127.0.0.1:8000/admin/> avec `admin`.
2. *Comptes › Profils* : `admin`, `alice` et `bob` ont chacun un profil créé automatiquement.
3. *Blog › Articles* : créer un article « Été à Tunis » → slug `ete-a-tunis`, statut « Brouillon » par défaut. Créer un second article de même titre → `ete-a-tunis-2`.
4. *Comptes › Abonnements* : essayer d'abonner `alice` à elle-même → refusé par la contrainte de la base.
5. *Blog › J'aime* : ajouter deux fois le même « j'aime » → le second est refusé.
6. *Blog › Articles* : montrer les colonnes « j'aime » et « commentaires » (triables), les filtres, la recherche, et les commentaires affichés dans la fiche d'un article.
7. *Authentification et autorisation › Utilisateurs* : décocher **Actif** sur `bob`, puis ouvrir `/auteurs/bob/` → 404. Recocher **Actif** ensuite.

## 4. Articles (phase 4)

1. Fenêtre normale (alice) : **Écrire** → créer « Mon brouillon » en laissant le statut « Brouillon ».
2. **Écrire** → créer « Bienvenue sur mon blog » au statut **Publié**, avec une image de couverture.
3. **Accueil** : seule la carte « Bienvenue sur mon blog » apparaît, avec son image et ses compteurs.
4. **Mes articles** : les deux articles, avec un badge « Brouillon » ou « Publié ».
5. Fenêtre privée (bob) :
   - ouvrir l'adresse du brouillon d'alice (`/articles/mon-brouillon/`) → **404** : le brouillon reste invisible ;
   - ouvrir `/articles/bienvenue-sur-mon-blog/modifier/` → **403** : seul l'auteur peut modifier.
6. Fenêtre normale (alice) : modifier le titre de l'article publié → message de confirmation, l'adresse ne change pas.
7. Remplacer l'image, puis montrer dans le terminal (`Get-ChildItem media\covers`) que l'ancien fichier a disparu.
8. **Supprimer** le brouillon → page de confirmation → confirmer → retour à « Mes articles » avec un message.
9. (Facultatif) Publier plus de 6 articles pour montrer la pagination de l'accueil.

## 5. Commentaires (phase 5)

1. Fenêtre privée, **déconnecté** : ouvrir « Bienvenue sur mon blog ». Les commentaires sont lisibles et une invitation à se connecter remplace le formulaire.
2. Se connecter en bob depuis cette invitation : retour automatique sur l'article.
3. En bob, publier « Très bon article ! » → la page se recharge sur le commentaire avec un message de confirmation.
4. Essayer de publier un commentaire vide → message d'erreur, les autres commentaires restent affichés.
5. Publier `<b>test</b>` → le texte s'affiche tel quel : le HTML des utilisateurs n'est jamais interprété.
6. Fenêtre normale (alice, autrice de l'article) : répondre en commentaire → badge « Auteur » à côté de son nom.
7. En alice, supprimer le commentaire de bob (corbeille, puis confirmation) : l'autrice de l'article peut modérer sa discussion.
8. En bob, montrer qu'une corbeille n'apparaît que sur ses propres commentaires.

## 6. « J'aime » en JavaScript (phase 6)

1. Fenêtre privée (bob) : ouvrir « Bienvenue sur mon blog », puis ouvrir les outils de développement (F12), onglet **Réseau**.
2. Cliquer sur le cœur : il devient rouge plein et le compteur passe à 1, **sans rechargement de la page**. Montrer la requête `aimer/` et sa réponse JSON `{"liked": true, "likes_count": 1}`.
3. Cliquer à nouveau : le « j'aime » est retiré (bascule).
4. Aimer à nouveau, puis actualiser la page : l'état est conservé, car il vient du serveur.
5. Fenêtre normale (alice) : actualiser l'article, le compteur affiche le « j'aime » de bob.
6. (Facultatif) Désactiver JavaScript dans le navigateur : le bouton fonctionne toujours, en rechargeant la page avec un message.
7. Déconnecté : le cœur mène à la page de connexion, puis ramène sur l'article.
8. Fenêtre normale (alice) : ouvrir un de ses brouillons → aucun bouton cœur. On ne peut aimer qu'un article publié, même le sien.

## 7. Profils (phase 7)

1. Fenêtre normale (alice) : cliquer sur son nom dans la barre de navigation → sa page publique (`/auteurs/alice/`) avec ses statistiques et ses articles publiés, sans ses brouillons.
2. **Modifier mon profil** : modifier le prénom et le nom, écrire une biographie et choisir un avatar, puis un seul clic sur **Enregistrer** → retour sur la page avec le nouveau nom complet et le message de confirmation.
3. Revenir à l'accueil : l'avatar d'alice apparaît sur ses cartes d'articles et dans la barre de navigation.
4. Cliquer sur le nom d'un auteur dans une carte → sa page de profil ; cliquer ailleurs sur la carte → l'article.
5. Fenêtre privée (bob) : ouvrir la page d'alice → pas de bouton « Modifier mon profil ». La page de bob affiche son initiale à la place d'un avatar.
6. Montrer qu'une image de plus de 2 Mo est refusée avec un message clair.

## 8. Abonnements (phase 8)

1. Fenêtre privée (bob) : **Mes abonnements** → « Vous ne suivez encore personne. ».
2. Ouvrir la page d'alice et cliquer sur **Suivre** : le bouton devient « Abonné » et le compteur passe à « 1 abonné », **sans rechargement** (montrer la requête `suivre/` dans l'onglet Réseau).
3. **Mes abonnements** : l'article publié d'alice apparaît ; ses brouillons, non.
4. Sur la page d'alice, cliquer sur **abonné** → la liste de ses abonnés affiche bob ; onglet **Abonnements** pour la liste inverse.
5. Fenêtre normale (alice) : sur sa propre page, pas de bouton « Suivre » (on ne peut pas se suivre soi-même).
6. Cliquer de nouveau sur « Abonné » en bob : l'abonnement est retiré et le fil se vide.

## 9. Finitions (phase 9)

1. Montrer le **favicon** bleu « B » dans l'onglet du navigateur.
2. **Recherche** depuis la barre de navigation :
   - taper `ete` : « Un été à Sidi Bou Saïd » est trouvé, car les accents et les majuscules sont ignorés ;
   - taper `été django` : aucun résultat, car tous les mots doivent être présents.
3. Montrer que le lien de la page courante est mis en évidence dans la barre de navigation.
4. En youssef, ouvrir `/articles/bien-demarrer-avec-django-52/modifier/` (article de sarra) → page **403** personnalisée « Accès refusé ».
5. (Avec `DJANGO_DEBUG=False` dans `.env`) ouvrir une adresse inexistante → page **404** personnalisée.
6. Dans le terminal : `python manage.py seed_demo --reset` pour remettre les données de démonstration à zéro.

## 10. Pour conclure

- Revenir au terminal : `python manage.py test` → les 217 tests passent.
- Montrer la feuille de route du [README](../README.md) : les phases réalisées et celles à venir.
