# Tests des petites fonctions de l'interface (sans ouvrir de fenêtre)
from datetime import datetime
from PIL import Image

from interface import redimensionner, texte_alerte


def test_redimensionner_garde_les_proportions():
    grande = Image.new("L", (1280, 960))
    petite = redimensionner(grande, 640, 480)
    assert petite.size == (640, 480)


def test_petite_image_pas_agrandie():
    image = Image.new("L", (320, 240))
    assert redimensionner(image, 640, 480).size == (320, 240)


def test_texte_alerte():
    alerte = {"heure": datetime(2026, 12, 8, 14, 32, 8),
              "description": "Mouvement détecté", "pourcentage": 4.8}
    assert texte_alerte(alerte) == "2026-12-08 14:32:08 - Mouvement détecté (4.8 %)"
