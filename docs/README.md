# Documentation du projet

Documentation détaillée de la plateforme de blog, rédigée phase par phase. Chaque fichier de phase suit le même plan : objectif, fichiers, explication du code, notions Django, commandes, démonstration, tests et questions possibles à l'oral.

Projet réalisé en binôme par **Ahmed Ben Arfa** et **Hager Khlas** dans le cadre du cours de **Programmation web** à **ESPRIT**.

[← Retour au README du projet](../README.md)

## Phases

| Phase | Document | Contenu |
|---|---|---|
| 1 | [Installation et configuration](phase-1-installation.md) | Projet, applications, réglages, `.env`, gabarit Bootstrap |
| 2 | [Modèles de données](phase-2-modeles.md) | Profils, abonnements, articles, commentaires, « j'aime », contraintes, signal, administration |
| 3 | [Authentification](phase-3-authentification.md) | Inscription, connexion, déconnexion, CSRF, crispy-forms |
| 4 | [Articles (CRUD)](phase-4-articles.md) | Liste paginée, détail, création, modification, suppression, brouillons, permissions, nettoyage des images |
| 5 | [Commentaires](phase-5-commentaires.md) | Affichage, ajout sur la page de l'article, suppression par l'auteur du commentaire ou de l'article |
| 6 | [« J'aime » en JavaScript](phase-6-likes.md) | Vue JSON `toggle_like`, `fetch` avec jeton CSRF, compteur sans rechargement, secours sans JavaScript |
| 7 | [Profils](phase-7-profils.md) | Page publique d'un auteur, statistiques, modification de la biographie et de l'avatar, avatars partout, nettoyage des fichiers |
| 8 | [Abonnements](phase-8-abonnements.md) | Bouton Suivre en `fetch`, interdiction de se suivre soi-même, listes d'abonnés et d'abonnements, fil « Mes abonnements » |
| 9 | Finitions | *à venir* |

## Version PDF

Tous les documents existent aussi en PDF dans le dossier [`pdf/`](pdf/) :

- [`documentation-complete.pdf`](pdf/documentation-complete.pdf) : page de garde, table des matières avec numéros de page et liens, toutes les phases dans l'ordre, puis le guide de démonstration ;
- un PDF par phase (`phase-1-installation.pdf`, …) et `guide-demo.pdf`.

Pour les régénérer, depuis la racine du projet (environnement virtuel activé) :

```powershell
pip install -r requirements-dev.txt     # une seule fois : outils de génération
python scripts/build_docs_pdf.py        # régénère tous les PDF dans docs/pdf/
```

Le script lit les fichiers `.md` de `docs/`, colore le code (Pygments), dessine le diagramme Mermaid et imprime les PDF avec un navigateur Chromium : **Microsoft Edge**, déjà présent sous Windows, convient. Sur une machine sans Edge ni Chrome : `python -m playwright install chromium`. Une connexion Internet est nécessaire pendant la génération, car la bibliothèque Mermaid est chargée depuis un CDN. Les dépendances de génération sont dans `requirements-dev.txt`, séparées de celles du site.

## Démonstration

- [Guide de démonstration](guide-demo.md) : parcours complet de l'application, à suivre pas à pas lors d'une présentation.
