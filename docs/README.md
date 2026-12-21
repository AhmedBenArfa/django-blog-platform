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

## Démonstration

- [Guide de démonstration](guide-demo.md) : parcours complet de l'application, à suivre pas à pas lors d'une présentation.
