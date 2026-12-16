# main.py
# Point de départ du logiciel de vidéosurveillance (lot C - Babacar Diasse).
# Il crée tous les composants, les donne au contrôleur, puis ouvre la fenêtre.
#
# Pour lancer :  python main.py

import tkinter as tk

from configuration import Configuration
from journal import Journal
from controleur import Controleur
from interface import FenetrePrincipale

# Lot A (Ibrahima) : acquisition, alertes et notification
from acquisition import CameraHTTP, SourceImagesLocales
from alertes import GestionnaireAlertes
from notification import NotificateurCourriel

# ----------------------------------------------------------------------
# TEMPORAIRE : faux détecteur en attendant le lot B d'Ahmed.
# Quand detection.py sera prêt, remplacer la ligne par :
#   from detection import Detecteur
# ----------------------------------------------------------------------
from faux_composants import FauxDetecteur as Detecteur

# Pour tester sans caméra ni Internet, mettre UTILISER_FAUSSE_CAMERA = True
UTILISER_FAUSSE_CAMERA = False


def main():
    configuration = Configuration()
    configuration.charger()
    journal = Journal()
    journal.ecrire_info("Lancement du logiciel")

    # secrets.json contient les mots de passe (caméra et courriel).
    # Il est dans le .gitignore : il ne va jamais sur GitHub.
    secrets = configuration.charger_secrets()

    if UTILISER_FAUSSE_CAMERA:
        from faux_composants import FausseCamera
        source = FausseCamera()
    else:
        source = CameraHTTP(configuration.obtenir("url_camera"),
                            secrets.get("camera_utilisateur"),
                            secrets.get("camera_mot_de_passe"))

    detecteur = Detecteur(configuration.obtenir("seuil_pixel"),
                          configuration.obtenir("seuil_surface_pct"))
    alertes = GestionnaireAlertes(configuration.obtenir("dossier_alertes"),
                                  configuration.obtenir("delai_courriel_s"))

    # Le notificateur a besoin des identifiants du courriel dans secrets.json.
    # Sans eux, le logiciel marche quand même, mais sans courriels.
    if secrets.get("smtp_server") and secrets.get("smtp_username"):
        notificateur = NotificateurCourriel()
    else:
        notificateur = None
        journal.ecrire_info("Pas d'identifiants SMTP dans secrets.json : courriels désactivés")

    controleur = Controleur(configuration, journal, source, detecteur, alertes, notificateur)

    racine = tk.Tk()
    FenetrePrincipale(racine, controleur, configuration, SourceImagesLocales)
    racine.mainloop()

    journal.ecrire_info("Fermeture du logiciel")
    journal.fermer()


if __name__ == "__main__":
    main()
