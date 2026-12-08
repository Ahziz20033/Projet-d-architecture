import json
from datetime import datetime
from pathlib import Path
from PIL import Image

import smtplib
import numpy as np

from unittest.mock import MagicMock
from alertes import GestionnaireAlertes
from notification import NotificateurCourriel


def test_image_alerte_jointe_au_courriel(tmp_path):
    # Créer une alerte à partir d'une image en niveaux de gris.
    gestionnaire = GestionnaireAlertes(tmp_path / "alertes")
    image = np.zeros((480, 640), dtype=np.uint8)
    heure = datetime(2026, 12, 3, 14, 0, 0)
    alerte = gestionnaire.creer_alerte(image, heure, 2.5)

    # Transmettre à la notification le chemin fourni par l'alerte.
    secrets = tmp_path / "secrets.json"
    secrets.write_text(
        json.dumps({"smtp_username": "camera@example.com"}),
        encoding="utf-8"
    )
    notificateur = NotificateurCourriel(secrets)
    message = notificateur._creer_message(
        "Alerte caméra",
        alerte["description"],
        alerte["chemin_image"],
        ["test@example.com"]
    )

    # Comparer la pièce jointe au fichier produit par le gestionnaire.
    chemin_image = Path(alerte["chemin_image"])
    pieces = list(message.iter_attachments())
    assert len(pieces) == 1
    assert pieces[0].get_filename() == chemin_image.name
    assert pieces[0].get_payload(decode=True) == chemin_image.read_bytes()

