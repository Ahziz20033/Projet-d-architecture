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


        
       
       

if __name__ == "__main__":

    # Test 1 : Lecture d'une image valide
    print("\n=== Test 1 : Image valide ===")

    pixels = preparer_image("images_test/test.jpg")

    if pixels is not None:
        print("Dimensions :", pixels.shape)
        print("Type :", pixels.dtype)
        print("Premier pixel :", pixels[0, 0])

    # Test 2 : Lecture d'une image invalide
    print("\n=== Test 2 : Image invalide ===")

    pixels_invalides = preparer_image(
        "images_test/Image_invalide.jpg"
    )

    print("Résultat :", pixels_invalides)

    # Test 3 : Lecture des images du dossier
    print("\n=== Test 3 : SourceImagesLocales ===")

    source = SourceImagesLocales("images_test")

    print("Dossier :", source.dossier)
    print("Nombre d'images :", len(source.images))
    print("Position initiale :", source.index)

    # Test 4 : Ignorer une image corrompue
    print("\n=== Test 4 : Première image valide ===")

    resultat = source.obtenir_image()

    if resultat is not None:
        image, heure = resultat

        print("Dimensions :", image.shape)
        print("Type :", image.dtype)
        print("Heure d'acquisition :", heure)
        print("Position après lecture :", source.index)

    # Test 5 : Fin du dossier
    print("\n=== Test 5 : Fin du dossier ===")

    deuxieme_lecture = source.obtenir_image()

    print("Deuxième lecture :", deuxieme_lecture)
    print("Position finale :", source.index)
if __name__ == "__main__":

    print("\n=== Test 6 : CameraHTTP ===")

    camera = CameraHTTP("http://127.0.0.1:8000/image.jpg")

    print("URL :", camera.url)
    print("Connectée :", camera.connectee)
    print("Timeout :", camera.timeout)

    print("\n=== Test 7 : Caméra inaccessible ===")

    camera = CameraHTTP("http://127.0.0.1:8000/image.jpg")

    resultat = camera.obtenir_image()

    print("Résultat :", resultat)
    print("Connectée :", camera.connectee)

    print("\n=== Test 8 : Acquisition HTTP ===")

    camera = CameraHTTP(
        "http://127.0.0.1:8000/test.jpg"
    )

    resultat = camera.obtenir_image()

    if resultat is not None:
        pixels, heure = resultat

        print("Dimensions :", pixels.shape)
        print("Type :", pixels.dtype)
        print("Heure d'acquisition :", heure)

    print("Caméra connectée :", camera.connectee)


    print("\n=== Test 9 : Image HTTP invalide ===")

    camera = CameraHTTP(
        "http://127.0.0.1:8000/Image_invalide.jpg"
    )

    resultat = camera.obtenir_image()

    print("Résultat :", resultat)
    print("Caméra connectée :", camera.connectee)


    print("\n=== Test 10 : État de la caméra ===")

    camera = CameraHTTP("http://127.0.0.1:8000/test.jpg")

    print("Avant acquisition :", camera.est_connectee())

    camera.obtenir_image()

    print("Après acquisition :", camera.est_connectee())
