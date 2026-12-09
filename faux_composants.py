# faux_composants.py
# FICHIER TEMPORAIRE (lot C - Babacar Diasse) pour tester sans les vrais composants.
#
#   FausseCamera  -> remplace CameraHTTP quand on n'a pas de caméra ou d'Internet
#                    (une image grise où un carré blanc passe de temps en temps)
#   FauxDetecteur -> sera remplacé par Detecteur (Ahmed, detection.py).
#                    Il fait le calcul avec NumPy sur le processeur ;
#                    le vrai fera le calcul sur le GPU avec Numba.
#
# Les faux composants ont les MÊMES fonctions que les vrais (voir le document
# Composantes). Pour passer aux vrais, on change seulement les imports dans main.py.

from datetime import datetime

import numpy as np


class FausseCamera:
    """Fabrique des images grises de 640 x 480.
    De temps en temps, un carré blanc apparaît pour simuler un mouvement."""

    def __init__(self, url=""):
        self.url = url
        self.compteur = 0

    def obtenir_image(self):
        self.compteur += 1
        image = np.full((480, 640), 100, dtype=np.uint8)   # image grise unie
        # Entre l'image 6 et l'image 9 de chaque cycle de 15, un "intrus" apparaît
        if self.compteur % 15 in (6, 7, 8, 9):
            x = 100 + (self.compteur % 15) * 30
            image[200:280, x:x + 60] = 255                 # carré blanc
        return image, datetime.now()

    def est_connectee(self):
        return True


class FauxDetecteur:
    """Compare l'image à la référence avec NumPy.
    analyser(image) renvoie un dictionnaire :
        {"pourcentage": float, "etat": "normal" ou "alerte", "nouvelle_alerte": bool}
    Le vrai Detecteur d'Ahmed doit renvoyer exactement les mêmes clés."""

    def __init__(self, seuil_pixel=30, seuil_surface=0.5):
        self.seuil_pixel = seuil_pixel
        self.seuil_surface = seuil_surface
        self.reference = None
        self.etat = "normal"

    def definir_reference(self, image):
        self.reference = image.copy()
        self.etat = "normal"

    def analyser(self, image):
        if self.reference is None or image.shape != self.reference.shape:
            self.definir_reference(image)
            return {"pourcentage": 0.0, "etat": "normal", "nouvelle_alerte": False}

        difference = np.abs(image.astype(np.int16) - self.reference.astype(np.int16))
        pixels_changes = np.count_nonzero(difference > self.seuil_pixel)
        pourcentage = 100.0 * pixels_changes / image.size

        nouvelle_alerte = False
        if pourcentage > self.seuil_surface:
            if self.etat == "normal":
                nouvelle_alerte = True                    # début d'un épisode
            self.etat = "alerte"
        else:
            self.etat = "normal"

        return {"pourcentage": pourcentage, "etat": self.etat, "nouvelle_alerte": nouvelle_alerte}

    def gpu_disponible(self):
        return False                                      # le faux détecteur n'utilise pas le GPU
