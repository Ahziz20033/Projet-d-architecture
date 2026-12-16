from pathlib import Path 
from PIL import Image
from datetime import datetime
from io import BytesIO 

import requests
import numpy as np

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
    def __init__(self, url):
        self.url = url
        self.connectee = False
        self.timeout = 5

    def obtenir_image(self):
        try:
            # Envoyer une requête HTTP à la caméra
            reponse = requests.get(
                self.url,
                timeout=self.timeout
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


        
       
       
