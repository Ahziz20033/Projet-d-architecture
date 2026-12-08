from pathlib import Path
from datetime import datetime, timedelta
from PIL import Image 

import numpy as np 

class GestionnaireAlertes:
    def __init__(self, dossier="alertes", delai_courriel=15):
        self.dossier = Path(dossier)

        #créer le dossier s'il n'existe 
        self.dossier.mkdir(
            parents=True,
            exist_ok=True 
        )
        if delai_courriel < 15:
            raise ValueError("Le délai doit être d'au moins 15 secondes.")

        self.delai_courriel = delai_courriel
        self.dernier_courriel = None
    def creer_alerte(self, image, heure, pourcentage):
        nom_fichier = heure.strftime("%Y-%m-%d_%H-%M-%S") + ".jpg"
        chemin = self.dossier / nom_fichier

        image_pil = Image.fromarray(image)
        image_pil.save(chemin, format="JPEG")

        
        alerte = {
            "heure": heure,
            "description": "Mouvement détecté",
            "pourcentage": pourcentage,
            "chemin_image": str(chemin)
        }

        return alerte

    def doit_envoyer_courriel(self, heure):
        if self.dernier_courriel is None:
            return True

        duree = heure - self.dernier_courriel

        return duree.total_seconds() >= self.delai_courriel

    def enregistrer_envoi_reussi(self, heure):
        self.dernier_courriel = heure 
    

if __name__ == "__main__":
    gestionnaire = GestionnaireAlertes()

    # Test 1 : Création du dossier
    print("\n=== Test 1 : Dossier des alertes ===")
    print("Dossier :", gestionnaire.dossier)
    print("Le dossier existe :", gestionnaire.dossier.exists())

    # Test 2 : Création d'une alerte
    print("\n=== Test 2 : Création d'une alerte ===")

    image_test = np.zeros((480, 640), dtype=np.uint8)
    heure = datetime.now()

    alerte = gestionnaire.creer_alerte(
        image_test, heure, 2.5
    )

    print("Description :", alerte["description"])
    print("Heure :", alerte["heure"])
    print("Pourcentage :", alerte["pourcentage"])
    print("Image enregistrée :", alerte["chemin_image"])
    print(
        "Fichier existant :",
        Path(alerte["chemin_image"]).exists()
    )

    # Test 3 : Premier courriel
    print("\n=== Test 3 : Premier courriel ===")

    print(
        "Envoi autorisé :",
        gestionnaire.doit_envoyer_courriel(datetime.now())
    )

    # Test 4 : Délai entre courriels
    print("\n=== Test 4 : Délai entre courriels ===")

    heure_envoi = datetime.now()
    gestionnaire.dernier_courriel = heure_envoi

    heure_5s = heure_envoi + timedelta(seconds=5)
    heure_15s = heure_envoi + timedelta(seconds=15)

    print(
        "Après 5 secondes :",
        gestionnaire.doit_envoyer_courriel(heure_5s)
    )

    print(
        "Après 15 secondes :",
        gestionnaire.doit_envoyer_courriel(heure_15s)
    )
    print("\n=== Test : Enregistrement d'un envoi réussi ===")

    nouveau_gestionnaire = GestionnaireAlertes()
    heure_envoi = datetime.now()

    nouveau_gestionnaire.enregistrer_envoi_reussi(heure_envoi)

    print(
        "Heure enregistrée :",
        nouveau_gestionnaire.dernier_courriel
    )
    print(
        "Nouvel envoi immédiat autorisé :",
        nouveau_gestionnaire.doit_envoyer_courriel(heure_envoi)
    )