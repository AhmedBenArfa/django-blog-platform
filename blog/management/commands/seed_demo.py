"""Commande « seed_demo » : remplit la base avec des données de démonstration.

    python manage.py seed_demo                 # crée les données (si elles n'existent pas déjà)
    python manage.py seed_demo --reset         # supprime puis recrée les données de démonstration
    python manage.py seed_demo --no-images     # sans images de couverture ni avatars
    python manage.py seed_demo --password XXX  # mot de passe des comptes de démonstration

Les comptes de démonstration sont reconnaissables à leur e-mail en @demo.blog.local :
--reset ne supprime qu'eux (avec leurs articles, commentaires, « j'aime » et abonnements),
jamais les autres comptes. Par sécurité, la commande refuse de s'exécuter quand DEBUG
est désactivé (site en production), sauf avec --force.
"""

import io
import random
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from PIL import Image, ImageDraw, ImageFont

from accounts.models import Follow
from blog.models import Article, Comment, Like

DEMO_EMAIL_DOMAIN = "demo.blog.local"
DEFAULT_PASSWORD = "demo-blog-2026"

# Auteurs : nom d'utilisateur, prénom, nom, biographie, couleur de l'avatar (None : initiale seule).
USERS = [
    ("sarra", "Sarra", "Ben Salem", "Développeuse web à Tunis. J'écris sur Django, Python et les bonnes pratiques du web.", "#6f42c1"),
    ("youssef", "Youssef", "Trabelsi", "Étudiant en génie logiciel, passionné de JavaScript et d'interfaces accessibles.", "#198754"),
    ("ines", "Inès", "Gharbi", "Photographe amatrice et voyageuse : récits de balades en Tunisie et ailleurs.", "#d63384"),
    ("karim", "Karim", "Mansour", "Administrateur systèmes. Bases de données, sécurité et un peu de cuisine le week-end.", None),
    ("lina", "Lina", "Haddad", "", None),
]

# Articles : auteur, titre, paragraphes, publié ?, âge en jours, couleurs de la couverture (None : sans image).
ARTICLES = [
    ("sarra", "Bien démarrer avec Django 5.2",
     ["Django est un framework web écrit en Python qui fournit l'essentiel dès le départ : un ORM, un système de templates, des formulaires et une interface d'administration.",
      "Pour un premier projet, commencez par créer un environnement virtuel, installez Django, puis lancez startproject et startapp. Chaque application regroupe une fonctionnalité : ses modèles, ses vues et ses templates.",
      "Mon conseil : écrivez des tests dès la première vue. Le client de test de Django permet de vérifier une page en quelques lignes."],
     True, 30, ("#0d6efd", "#6610f2")),
    ("sarra", "Les vues basées sur des classes, sans douleur",
     ["ListView, DetailView, CreateView… Les vues génériques évitent de réécrire toujours la même logique.",
      "Le secret est de savoir quelle méthode surcharger : get_queryset pour choisir les objets, form_valid pour agir après un formulaire valide, get_context_data pour ajouter des variables au template."],
     True, 21, ("#6610f2", "#d63384")),
    ("sarra", "Optimiser ses requêtes avec select_related",
     ["Le problème N+1 est l'ennemi silencieux des applications Django : une requête pour la liste, puis une requête par élément.",
      "select_related charge les relations « un pour un » et « plusieurs vers un » par jointure, prefetch_related les relations multiples. Et assertNumQueries permet de le vérifier dans les tests."],
     True, 9, ("#20c997", "#0d6efd")),
    ("youssef", "Fetch et CSRF : envoyer un formulaire sans recharger la page",
     ["L'API fetch du navigateur permet d'envoyer une requête POST en JavaScript natif, sans bibliothèque.",
      "Avec Django, il faut transmettre le jeton CSRF dans l'en-tête X-CSRFToken. Le plus simple est de le lire dans le champ caché généré par {% csrf_token %}.",
      "Et surtout : gardez un vrai formulaire HTML, pour que tout fonctionne aussi sans JavaScript."],
     True, 18, ("#fd7e14", "#dc3545")),
    ("youssef", "Accessibilité : trois réflexes pour vos boutons",
     ["Un bouton à bascule doit annoncer son état avec aria-pressed.",
      "Une icône décorative prend aria-hidden=\"true\", et un texte réservé aux lecteurs d'écran se cache visuellement avec la classe visually-hidden de Bootstrap.",
      "Enfin, un compteur mis à jour en JavaScript peut être annoncé grâce à aria-live=\"polite\"."],
     True, 6, ("#198754", "#20c997")),
    ("youssef", "Notes sur les tests de bout en bout",
     ["Brouillon : comparer les outils de test dans un vrai navigateur et lister les scénarios à couvrir."],
     False, 2, None),
    ("ines", "Un été à Sidi Bou Saïd",
     ["Les maisons blanches aux portes bleues, la vue sur le golfe de Tunis et l'odeur du jasmin : Sidi Bou Saïd reste un incontournable.",
      "Venez tôt le matin pour profiter des ruelles calmes, puis installez-vous en terrasse pour un thé aux pignons face à la mer.",
      "Côté photo, la lumière de fin d'après-midi rend les façades encore plus éclatantes."],
     True, 25, ("#0dcaf0", "#0d6efd")),
    ("ines", "Balade dans la médina de Tunis",
     ["Se perdre dans la médina fait partie du plaisir : souks des parfumeurs, des chéchias, des tissus…",
      "Pensez à lever les yeux : portes cloutées, arcs et céramiques racontent l'histoire de la ville."],
     True, 12, ("#ffc107", "#fd7e14")),
    ("ines", "Djerba en cinq étapes",
     ["Brouillon : itinéraire en cours d'écriture, photos à trier."],
     False, 1, None),
    ("karim", "Sauvegarder une base SQLite proprement",
     ["SQLite tient dans un seul fichier, mais on ne copie pas ce fichier pendant une écriture.",
      "La commande .backup de sqlite3, ou dumpdata côté Django, produit une sauvegarde cohérente. Testez aussi la restauration : une sauvegarde jamais restaurée n'est pas une sauvegarde."],
     True, 15, ("#6c757d", "#212529")),
    ("karim", "Les secrets n'ont rien à faire dans Git",
     ["Clés d'API, SECRET_KEY, mots de passe : tout cela va dans un fichier .env ignoré par Git, avec un .env.example versionné qui liste les variables attendues.",
      "Si un secret a déjà été poussé, le supprimer du dernier commit ne suffit pas : il faut le changer."],
     True, 4, ("#dc3545", "#6f42c1")),
    ("lina", "Mon premier article",
     ["Bonjour à toutes et à tous ! Je découvre cette plateforme et je compte y partager mes lectures.",
      "N'hésitez pas à me conseiller vos livres préférés en commentaire."],
     True, 3, None),
]

# Commentaires : (titre de l'article, auteur, texte, heures après la publication).
COMMENTS = [
    ("Bien démarrer avec Django 5.2", "youssef", "Merci, très clair ! Le conseil sur les tests dès le début est précieux.", 5),
    ("Bien démarrer avec Django 5.2", "lina", "Je débute justement, je vais suivre ces étapes.", 30),
    ("Bien démarrer avec Django 5.2", "sarra", "Avec plaisir ! N'hésitez pas si vous bloquez quelque part.", 32),
    ("Les vues basées sur des classes, sans douleur", "karim", "get_context_data, c'est ce qui m'avait manqué au début.", 8),
    ("Optimiser ses requêtes avec select_related", "youssef", "assertNumQueries, je ne connaissais pas. Adopté !", 3),
    ("Fetch et CSRF : envoyer un formulaire sans recharger la page", "sarra", "Excellent rappel sur le fonctionnement sans JavaScript.", 4),
    ("Fetch et CSRF : envoyer un formulaire sans recharger la page", "karim", "Et côté serveur, une réponse 401 plutôt qu'une redirection : bien vu.", 20),
    ("Un été à Sidi Bou Saïd", "lina", "Ça donne envie d'y retourner !", 6),
    ("Un été à Sidi Bou Saïd", "youssef", "Le thé aux pignons face à la mer, rien de mieux.", 9),
    ("Un été à Sidi Bou Saïd", "ines", "Merci à vous deux ! Prochain article : la médina.", 11),
    ("Balade dans la médina de Tunis", "sarra", "Les portes de la médina sont superbes en photo.", 7),
    ("Sauvegarder une base SQLite proprement", "sarra", "« Une sauvegarde jamais restaurée n'est pas une sauvegarde » : à afficher au mur.", 2),
    ("Les secrets n'ont rien à faire dans Git", "youssef", "Le point sur le secret déjà poussé est trop souvent oublié.", 5),
    ("Mon premier article", "ines", "Bienvenue Lina !", 1),
]

# « J'aime » : nom d'utilisateur → titres des articles aimés.
LIKES = {
    "sarra": ["Fetch et CSRF : envoyer un formulaire sans recharger la page", "Un été à Sidi Bou Saïd",
              "Sauvegarder une base SQLite proprement", "Accessibilité : trois réflexes pour vos boutons"],
    "youssef": ["Bien démarrer avec Django 5.2", "Optimiser ses requêtes avec select_related",
                "Un été à Sidi Bou Saïd", "Les secrets n'ont rien à faire dans Git"],
    "ines": ["Bien démarrer avec Django 5.2", "Mon premier article", "Fetch et CSRF : envoyer un formulaire sans recharger la page"],
    "karim": ["Bien démarrer avec Django 5.2", "Les vues basées sur des classes, sans douleur", "Balade dans la médina de Tunis"],
    "lina": ["Bien démarrer avec Django 5.2", "Un été à Sidi Bou Saïd", "Balade dans la médina de Tunis"],
}

# Abonnements : (abonné, auteur suivi).
FOLLOWS = [
    ("youssef", "sarra"), ("ines", "sarra"), ("karim", "sarra"), ("lina", "sarra"),
    ("sarra", "youssef"), ("karim", "youssef"),
    ("sarra", "ines"), ("lina", "ines"),
    ("sarra", "karim"), ("youssef", "karim"),
]


# --- Images générées ------------------------------------------------------------------


def hex_to_rgb(color):
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))


def png_bytes(image):
    buffer = io.BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()


def cover_image(start, end, seed):
    """Dégradé diagonal et quelques cercles translucides (1200 × 630)."""
    width, height = 1200, 630
    start, end = hex_to_rgb(start), hex_to_rgb(end)
    gradient = Image.linear_gradient("L").rotate(-45, expand=True).resize((width, height))
    image = Image.composite(Image.new("RGB", (width, height), end), Image.new("RGB", (width, height), start), gradient)
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    rng = random.Random(seed)
    for _ in range(6):
        radius = rng.randint(60, 220)
        x, y = rng.randint(0, width), rng.randint(0, height)
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=(255, 255, 255, rng.randint(25, 60)))
    return png_bytes(Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB"))


def avatar_image(color, letter):
    """Disque de couleur avec l'initiale (256 × 256)."""
    size = 256
    image = Image.new("RGB", (size, size), hex_to_rgb(color))
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=130)
    draw.text((size / 2, size / 2), letter.upper(), font=font, fill="white", anchor="mm")
    return png_bytes(image)


# --- Commande -------------------------------------------------------------------------------


class Command(BaseCommand):
    help = "Remplit la base avec des données de démonstration (auteurs, articles, commentaires, « j'aime », abonnements)."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true",
                            help="Supprime d'abord les données de démonstration existantes.")
        parser.add_argument("--no-images", action="store_true",
                            help="Ne génère ni images de couverture ni avatars.")
        parser.add_argument("--password", default=DEFAULT_PASSWORD,
                            help=f"Mot de passe des comptes de démonstration (défaut : {DEFAULT_PASSWORD}).")
        parser.add_argument("--force", action="store_true",
                            help="Autorise l'exécution même quand DEBUG est désactivé.")

    def handle(self, *args, **options):
        if not settings.DEBUG and not options["force"]:
            raise CommandError(
                "DEBUG est désactivé : seed_demo est réservée au développement. "
                "Ajoutez --force pour l'exécuter quand même."
            )

        demo_users = User.objects.filter(email__endswith=f"@{DEMO_EMAIL_DOMAIN}")
        if demo_users.exists():
            if not options["reset"]:
                self.stdout.write(self.style.WARNING(
                    "Les données de démonstration existent déjà. Utilisez --reset pour les recréer."
                ))
                return
            count = demo_users.count()
            # Suppression en cascade : articles, commentaires, « j'aime », abonnements, profils
            # (et leurs fichiers d'images, grâce aux signaux de nettoyage).
            with transaction.atomic():
                demo_users.delete()
            self.stdout.write(f"{count} comptes de démonstration supprimés.")

        with transaction.atomic():
            summary = self.create_data(options["password"], with_images=not options["no_images"])

        self.stdout.write(self.style.SUCCESS(
            "Données de démonstration créées : {users} auteurs, {articles} articles ({drafts} brouillons), "
            "{comments} commentaires, {likes} « j'aime », {follows} abonnements.".format(**summary)
        ))
        self.stdout.write(
            "Comptes : " + ", ".join(username for username, *_ in USERS)
            + f" — mot de passe de démonstration : {options['password']}"
        )

    def create_data(self, password, with_images):
        now = timezone.now()
        users = {}
        for index, (username, first_name, last_name, bio, avatar_color) in enumerate(USERS):
            if User.objects.filter(username=username).exists():
                raise CommandError(
                    f"Le nom d'utilisateur « {username} » est déjà pris par un compte qui n'est pas "
                    "un compte de démonstration : rien n'a été créé."
                )
            user = User.objects.create_user(
                username=username, email=f"{username}@{DEMO_EMAIL_DOMAIN}", password=password,
                first_name=first_name, last_name=last_name,
            )
            # Inscriptions échelonnées dans le passé, pour des dates « Membre depuis » réalistes.
            User.objects.filter(pk=user.pk).update(date_joined=now - timedelta(days=60 - index * 7))
            profile = user.profile  # créé automatiquement par le signal post_save
            profile.bio = bio
            if with_images and avatar_color:
                profile.avatar.save(f"{username}.png", ContentFile(avatar_image(avatar_color, first_name[0])), save=False)
            profile.save()
            users[username] = user

        articles = {}
        for index, (author, title, paragraphs, published, days_ago, colors) in enumerate(ARTICLES):
            article = Article(
                author=users[author], title=title, content="\n\n".join(paragraphs),
                status=Article.Status.PUBLISHED if published else Article.Status.DRAFT,
            )
            if with_images and colors:
                article.cover_image.save(f"demo-{index + 1}.png", ContentFile(cover_image(*colors, seed=index)), save=False)
            article.save()
            created = now - timedelta(days=days_ago, hours=index)
            Article.objects.filter(pk=article.pk).update(created_at=created, updated_at=created)
            article.created_at = created
            articles[title] = article

        for title, author, text, hours_after in COMMENTS:
            comment = Comment.objects.create(article=articles[title], author=users[author], content=text)
            Comment.objects.filter(pk=comment.pk).update(created_at=articles[title].created_at + timedelta(hours=hours_after))

        likes = [Like(user=users[username], article=articles[title]) for username, titles in LIKES.items() for title in titles]
        Like.objects.bulk_create(likes)
        Follow.objects.bulk_create([Follow(follower=users[a], following=users[b]) for a, b in FOLLOWS])

        return {
            "users": len(users),
            "articles": len(articles),
            "drafts": sum(1 for *_, published, _d, _c in ARTICLES if not published),
            "comments": len(COMMENTS),
            "likes": len(likes),
            "follows": len(FOLLOWS),
        }
