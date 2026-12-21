# Documentation du projet

Documentation détaillée de la plateforme de blog, rédigée phase par phase. Chaque fichier de phase suit le même plan : objectif, fichiers, explication du code, notions Django, commandes, démonstration, tests et questions possibles à l'oral.

Projet réalisé en binôme par **Ahmed Ben Arfa** et **Hager Khlas** dans le cadre du cours de **Programmation web** à **ESPRIT**.

[← Retour au README du projet](../README.md)

## Pour commencer

- [Démarrage rapide](demarrage-rapide.md) : lancer le site après un téléchargement depuis GitHub, avec les données fictives de `seed_demo` (aussi au début du PDF complet et dans [`pdf/demarrage-rapide.pdf`](pdf/demarrage-rapide.pdf)).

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
| 9 | [Finitions](phase-9-finitions.md) | Recherche sans accents, pagination conservant la recherche, pages 404/403/500, favicon, commande `seed_demo`, captures d'écran |

## Version PDF

Tous les documents existent aussi en PDF dans le dossier [`pdf/`](pdf/) :

- [`documentation-complete.pdf`](pdf/documentation-complete.pdf) : page de garde, table des matières avec numéros de page et liens, le démarrage rapide, toutes les phases dans l'ordre, puis le guide de démonstration et le plan du site ;
- `demarrage-rapide.pdf`, un PDF par phase (`phase-1-installation.pdf`, …), `guide-demo.pdf`, `plan-du-site.pdf` et [`comptes-de-demonstration.pdf`](pdf/comptes-de-demonstration.pdf).

Pour les régénérer, depuis la racine du projet (environnement virtuel activé) :

```powershell
pip install -r requirements-dev.txt         # une seule fois : outils de génération
python scripts/build_docs_pdf.py            # régénère les PDF dont les sources ont changé
python scripts/build_docs_pdf.py --force    # régénère tous les PDF
```

- **Fonctionnement :** le script lit les fichiers `.md` de `docs/`, colore le code (Pygments) et dessine le diagramme du modèle de données (Mermaid). Il imprime ensuite les PDF avec un navigateur Chromium : **Microsoft Edge**, déjà présent sous Windows, convient. Sur une machine sans Edge ni Chrome : `python -m playwright install chromium`.
- **Hors ligne :** la bibliothèque Mermaid 11.17.2 est copiée dans [`scripts/vendor/mermaid/`](scripts/vendor/mermaid/), avec sa licence MIT, sa version et son empreinte. Aucune connexion Internet n'est nécessaire : le script bloque même toute requête réseau pendant l'impression.
- **Déterministe :**
  - la date (page de garde et métadonnées) est celle du **dernier commit qui a modifié les sources** du PDF, ou la date du jour si elles ont des modifications non commitées ;
  - un PDF n'est régénéré que si ses sources, le script, la bibliothèque ou cette date ont changé. Leurs empreintes sont enregistrées dans `docs/pdf/build-manifest.json`. Relancer le script sans rien modifier ne change donc aucun fichier.
- **Dépendances :** les outils de génération sont dans `requirements-dev.txt`, séparés de ceux du site.

## Démonstration

- [Guide de démonstration](guide-demo.md) : parcours complet de l'application, à suivre pas à pas lors d'une présentation.
- [Plan du site](plan-du-site.md) : toutes les adresses du site, avec un exemple cliquable et qui peut ouvrir chaque page (aussi en annexe du PDF complet et dans [`pdf/plan-du-site.pdf`](pdf/plan-du-site.pdf)).
- [Comptes de démonstration](comptes-de-demonstration.md) : les comptes fictifs créés par `seed_demo` (identifiants, contenus, choses à essayer), en PDF dans [`pdf/comptes-de-demonstration.pdf`](pdf/comptes-de-demonstration.pdf).
