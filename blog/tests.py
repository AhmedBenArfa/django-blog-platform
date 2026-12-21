from django.test import TestCase
from django.urls import reverse


class HomePageTests(TestCase):
    """Vérifie la page d'accueil provisoire et le gabarit de base."""

    def test_home_page_status_and_templates(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "blog/home.html")
        self.assertTemplateUsed(response, "base.html")

    def test_base_template_loads_bootstrap_and_icons(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, "bootstrap@5.3")
        self.assertContains(response, "bootstrap-icons")
        self.assertContains(response, '<html lang="fr">', html=False)
