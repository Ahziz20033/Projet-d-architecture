
import numpy as np
import pytest

from datetime import datetime
from pathlib import Path

from alertes import GestionnaireAlertes


def test_creer_alerte(tmp_path):
    # Créer un dossier temporaire pour le test
    gestionnaire = GestionnaireAlertes(tmp_path)

    # Simuler une image de détection
    image = np.zeros((480, 640), dtype=np.uint8)
    heure = datetime.now()

    # Créer l'alerte
    alerte = gestionnaire.creer_alerte(
        image, heure, 2.5
    )

    # Vérifier les informations
    assert alerte["description"] == "Mouvement détecté"
    assert alerte["heure"] == heure
    assert alerte["pourcentage"] == 2.5

    # Vérifier que l'image existe réellement
    chemin = Path(alerte["chemin_image"])

    assert chemin.exists()
    assert chemin.suffix == ".jpg"

def test_delai_courriel(tmp_path):
    from datetime import datetime, timedelta

    gestionnaire = GestionnaireAlertes(tmp_path)
    heure_envoi = datetime(2026, 12, 3, 14, 0, 0)

    assert gestionnaire.doit_envoyer_courriel(heure_envoi) is True

    gestionnaire.dernier_courriel = heure_envoi

    assert gestionnaire.doit_envoyer_courriel(
        heure_envoi + timedelta(seconds=5)
    ) is False

    assert gestionnaire.doit_envoyer_courriel(
        heure_envoi + timedelta(seconds=14)
    ) is False

    assert gestionnaire.doit_envoyer_courriel(
        heure_envoi + timedelta(seconds=15)
    ) is True

def test_enregistrer_envoi_reussi(tmp_path):
    from datetime import datetime, timedelta

    gestionnaire = GestionnaireAlertes(tmp_path)

    heure_envoi = datetime(2026, 12, 3, 14, 0, 0)

    gestionnaire.enregistrer_envoi_reussi(heure_envoi)

    assert gestionnaire.dernier_courriel == heure_envoi

    assert gestionnaire.doit_envoyer_courriel(
        heure_envoi
    ) is False

    assert gestionnaire.doit_envoyer_courriel(
        heure_envoi + timedelta(seconds=15)
    ) is True

def test_delai_courriel_personnalise(tmp_path):
    from datetime import datetime, timedelta

    gestionnaire = GestionnaireAlertes(tmp_path, delai_courriel=20)
    heure_envoi = datetime(2026, 12, 3, 14, 0, 0)
    gestionnaire.enregistrer_envoi_reussi(heure_envoi)

    assert gestionnaire.doit_envoyer_courriel(
        heure_envoi + timedelta(seconds=19)
    ) is False
    assert gestionnaire.doit_envoyer_courriel(
        heure_envoi + timedelta(seconds=20)
    ) is True

def test_delai_inferieur_au_minimum_refuse(tmp_path):
    with pytest.raises(ValueError):
        GestionnaireAlertes(tmp_path, delai_courriel=14)