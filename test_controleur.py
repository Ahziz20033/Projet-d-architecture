# Tests du Contrôleur (lot C) avec les vrais composants du lot A
# (GestionnaireAlertes, SourceImagesLocales) et des faux pour le reste.
import time
from pathlib import Path

from configuration import Configuration
from journal import Journal
from controleur import Controleur
from alertes import GestionnaireAlertes
from acquisition import SourceImagesLocales
from faux_composants import FausseCamera, FauxDetecteur


class FauxNotificateur:
    """Remplace NotificateurCourriel : il note les envois au lieu d'envoyer."""
    def __init__(self, reussite=True):
        self.envois = []
        self.reussite = reussite

    def envoyer(self, sujet, texte, chemin_image, destinataires):
        self.envois.append((sujet, chemin_image, destinataires))
        return self.reussite


class CameraEnPanne:
    def obtenir_image(self):
        return None

    def est_connectee(self):
        return False


def creer_controleur(tmp_path, notificateur=None):
    config = Configuration(fichier=str(tmp_path / "config.json"))
    config.parametres["intervalle_s"] = 0.05           # rapide pour le test
    config.parametres["destinataires"] = ["test@uqac.ca"]
    journal = Journal(str(tmp_path / "journal.txt"))
    alertes = GestionnaireAlertes(tmp_path / "alertes", 15)
    controleur = Controleur(config, journal, FausseCamera(), FauxDetecteur(), alertes, notificateur)
    return controleur, journal


def lire_tout(controleur):
    messages = []
    while not controleur.file_messages.empty():
        messages.append(controleur.file_messages.get())
    return messages


def test_demarrer_demande_la_reference(tmp_path):
    controleur, journal = creer_controleur(tmp_path)
    controleur.demarrer()
    messages = lire_tout(controleur)
    assert messages[0]["type"] == "reference"
    assert not controleur.est_active()                 # pas encore démarré
    journal.fermer()


def test_refus_de_la_reference(tmp_path):
    controleur, journal = creer_controleur(tmp_path)
    controleur.demarrer()
    controleur.confirmer_reference(False)
    assert not controleur.est_active()
    journal.fermer()


def test_demarrer_puis_arreter_avec_une_alerte(tmp_path):
    controleur, journal = creer_controleur(tmp_path)
    controleur.demarrer()
    controleur.confirmer_reference(True)
    assert controleur.est_active()

    time.sleep(1.2)                                    # environ 20 images
    controleur.arreter()
    assert not controleur.est_active()

    messages = lire_tout(controleur)
    alertes = [m["alerte"] for m in messages if m["type"] == "alerte"]
    assert len(alertes) >= 1                           # la fausse caméra fait un "intrus"
    assert Path(alertes[0]["chemin_image"]).exists()   # image enregistrée par le lot A
    journal.fermer()


def test_un_seul_courriel_en_15_secondes(tmp_path):
    notificateur = FauxNotificateur()
    controleur, journal = creer_controleur(tmp_path, notificateur)
    controleur.demarrer()
    controleur.confirmer_reference(True)
    time.sleep(1.7)                                    # au moins 2 alertes
    controleur.arreter()
    time.sleep(0.1)                                    # laisse finir le fil du courriel

    nb_alertes = sum(1 for m in lire_tout(controleur) if m["type"] == "alerte")
    assert nb_alertes >= 2
    assert len(notificateur.envois) == 1               # le délai de 15 s bloque les autres
    sujet, chemin_image, destinataires = notificateur.envois[0]
    assert destinataires == ["test@uqac.ca"]
    journal.fermer()


def test_courriel_desactive(tmp_path):
    notificateur = FauxNotificateur()
    controleur, journal = creer_controleur(tmp_path, notificateur)
    controleur.configuration.parametres["courriels_actifs"] = False
    controleur.demarrer()
    controleur.confirmer_reference(True)
    time.sleep(1.2)
    controleur.arreter()
    assert notificateur.envois == []
    journal.fermer()


def test_camera_deconnectee_ne_plante_pas(tmp_path):
    controleur, journal = creer_controleur(tmp_path)
    controleur.demarrer()
    controleur.confirmer_reference(True)
    controleur.source = CameraEnPanne()                # on "débranche" la caméra
    time.sleep(0.3)
    controleur.arreter()                               # s'arrête sans attendre les 5 s
    textes = [m.get("texte", "") for m in lire_tout(controleur)]
    assert any("déconnectée" in t for t in textes)
    journal.fermer()


def test_mode_test_avec_le_dossier_images_test(tmp_path):
    controleur, journal = creer_controleur(tmp_path)
    source = SourceImagesLocales(Path(__file__).with_name("images_test"))
    controleur.lancer_mode_test(source)
    controleur.confirmer_reference(True)
    time.sleep(0.5)                                    # le dossier n'a qu'une image valide

    assert not controleur.est_active()                 # arrêt automatique à la fin
    textes = [m.get("texte", "") for m in lire_tout(controleur)]
    assert "Fin des images de test." in textes
    journal.fermer()
