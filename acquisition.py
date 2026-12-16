from pathlib import Path 
from PIL import Image
from datetime import datetime
from io import BytesIO 

import requests
import numpy as np
from requests.auth import HTTPDigestAuth

def preparer_image(chemin):
    try:
        with Image.open(chemin) as image:
            image_gris = image.convert("L")
            image_gris = image_gris.resize((640, 480))
    

            pixels = np.array(image_gris, dtype=np.uint8)

            return pixels
        
    except (OSError, ValueError) as erreur:
        print(f"Erreur de lecture de l'image : {erreur}")
        return None  

class SourceImagesLocales:
    def __init__(self, dossier):
        self.dossier = Path(dossier)
        self.images = sorted(self.dossier.glob("*.jpg"))
        self.index = 0

    def obtenir_image(self):
        while self.index < len(self.images):
            chemin = self.images[self.index]
            self.index += 1

            pixels = preparer_image(chemin)
            if pixels is None:
                continue

            heure = datetime.now()
                   
            return pixels, heure 
        return None


class CameraHTTP:
    def __init__(self, url, utilisateur=None, mot_de_passe=None):
        self.url = url
        self.connectee = False
        self.timeout = 5
        # Identifiants de la caméra (ex. caméra Hikvision du labo).
        # Ils viennent de secrets.json, jamais du code.
        self.utilisateur = utilisateur
        self.mot_de_passe = mot_de_passe

    def obtenir_image(self):
        try:
            # Envoyer une requête HTTP à la caméra.
            # Si la caméra demande un mot de passe, on utilise l'authentification
            # "Digest" (celle des caméras Hikvision).
            authentification = None
            if self.utilisateur:
                authentification = HTTPDigestAuth(self.utilisateur, self.mot_de_passe)

            reponse = requests.get(
                self.url,
                timeout=self.timeout,
                auth=authentification
            )

            # Certaines caméras utilisent plutôt l'authentification "Basic" :
            # si la caméra refuse (code 401), on réessaie de cette façon.
            if self.utilisateur and getattr(reponse, "status_code", 200) == 401:
                reponse = requests.get(
                    self.url,
                    timeout=self.timeout,
                    auth=(self.utilisateur, self.mot_de_passe)
                )

            # Vérifier si la requête a réussi
            reponse.raise_for_status()

            # Lire l'image reçue en mémoire
            with Image.open(BytesIO(reponse.content)) as image:
                image_gris = image.convert("L")
                image_gris = image_gris.resize((640, 480))

                pixels = np.array(
                    image_gris,
                    dtype=np.uint8
                )

            # Enregistrer l'heure de réception
            heure = datetime.now()

            # La caméra a répondu correctement
            self.connectee = True

            return pixels, heure

        except requests.exceptions.RequestException as erreur:
            self.connectee = False
            print("Erreur de connexion :", erreur)
            return None

        except (OSError, ValueError) as erreur:
            self.connectee = False
            print("Erreur de décodage de l'image :", erreur)
            return None

    
    def est_connectee(self):
        return self.connectee


        
       
       
