"""
detection.py - Lot B (Ahmed Aziz Ben Brahim)

Détection de mouvement : compare chaque nouvelle image à l'image de référence
et dit au contrôleur combien de pixels ont changé et s'il y a une alerte.

Version simple : on compte TOUS les pixels changés de l'image (pas encore les blocs).
Le comptage se fait sur le GPU (Numba CUDA). S'il n'y a pas de GPU NVIDIA,
le même calcul se fait avec NumPy sur le processeur, pour que le logiciel marche quand même.
"""

import numpy as np

# On essaie de charger Numba CUDA. Si ça échoue (pas de carte NVIDIA,
# pas de pilote, pas de paquet), on retient simplement que le GPU n'est pas disponible.
try:
    from numba import cuda
    GPU_OK = cuda.is_available()
except Exception:
    cuda = None
    GPU_OK = False


# Nombre d'images calmes de suite pour terminer un épisode d'alerte
N_CALME = 3
# Vitesse d'adaptation de la référence (5 % de la nouvelle image à chaque fois)
ALPHA = 0.05
# Si une alerte dure plus longtemps que ça (en images), on considère que la scène
# a vraiment changé (voiture garée, soleil qui sort) : elle devient la nouvelle référence.
DUREE_MAX_ALERTE = 30
# Taille d'un paquet de fils sur le GPU : 16 x 16 = 256 fils
FILS_PAR_BLOC = (16, 16)


# ----------------------------------------------------------------------
# Noyau GPU : ce code est exécuté par des milliers de fils EN MÊME TEMPS.
# Chaque fil s'occupe d'UN SEUL pixel.
# ----------------------------------------------------------------------
if GPU_OK:
    @cuda.jit
    def compter_pixels_changes(image, reference, seuil_pixel, compteur):
        # La position (ligne, colonne) du pixel dont CE fil s'occupe
        ligne, colonne = cuda.grid(2)

        # Le GPU lance parfois plus de fils qu'il n'y a de pixels :
        # les fils "en trop" ne font rien.
        if ligne < image.shape[0] and colonne < image.shape[1]:
            # reference est en nombres à virgule, donc pas de piège uint8 (50 - 100 = 206)
            ecart = abs(image[ligne, colonne] - reference[ligne, colonne])
            if ecart > seuil_pixel:
                # Ajout ATOMIQUE : plusieurs fils peuvent ajouter 1 au même moment
                # sans qu'aucun ajout ne soit perdu.
                cuda.atomic.add(compteur, 0, 1)


class Detecteur:
    """Compare les images à une référence et gère les épisodes d'alerte."""

    def __init__(self, seuil_pixel=30, seuil_surface=0.5):
        self.seuil_pixel = seuil_pixel          # écart minimal pour qu'un pixel soit "changé"
        self.seuil_surface = seuil_surface      # % minimal de pixels changés pour un mouvement
        self.reference = None                   # image de la scène normale (en float32)
        self.etat = "normal"                    # "normal" ou "alerte"
        self.images_calmes = 0                  # images de suite sous le seuil
        self.images_en_alerte = 0               # durée de l'épisode en cours

    def definir_reference(self, image):
        """Garde une COPIE de l'image, en nombres à virgule (pour l'adaptation)."""
        self.reference = image.astype(np.float32)   # astype fait déjà une copie
        self.etat = "normal"
        self.images_calmes = 0
        self.images_en_alerte = 0

    def gpu_disponible(self):
        return GPU_OK

    def analyser(self, image):
        """Renvoie {"pourcentage": float, "etat": "normal"/"alerte", "nouvelle_alerte": bool}."""

        # 1. Première image (ou taille différente) : elle devient la référence
        if self.reference is None or image.shape != self.reference.shape:
            self.definir_reference(image)
            return {"pourcentage": 0.0, "etat": "normal", "nouvelle_alerte": False}

        # 2. Compter les pixels changés
        if GPU_OK:
            pixels_changes = self._compter_gpu(image)
        else:
            pixels_changes = self._compter_cpu(image)

        # 3. Pourcentage de pixels changés
        pourcentage = 100.0 * pixels_changes / image.size

        # 4. Y a-t-il un mouvement ?
        mouvement = pourcentage > self.seuil_surface

        # 5. Épisodes : une seule alerte par épisode
        nouvelle_alerte = False
        if mouvement:
            self.images_calmes = 0
            if self.etat == "normal":
                self.etat = "alerte"
                nouvelle_alerte = True          # début d'un épisode
        elif self.etat == "alerte":
            self.images_calmes += 1
            if self.images_calmes >= N_CALME:
                self.etat = "normal"            # fin de l'épisode
                self.images_calmes = 0

        # 6. Alerte trop longue : la scène a changé pour de bon -> nouvelle référence
        if self.etat == "alerte":
            self.images_en_alerte += 1
            if self.images_en_alerte >= DUREE_MAX_ALERTE:
                self.definir_reference(image)   # remet aussi l'état à "normal"

        # 7. Référence adaptative : seulement quand tout est calme
        if self.etat == "normal":
            self.reference = (1 - ALPHA) * self.reference + ALPHA * image

        # 8. Résultat pour le contrôleur
        return {"pourcentage": pourcentage, "etat": self.etat, "nouvelle_alerte": nouvelle_alerte}

    # ------------------------------------------------------------------
    # Les deux façons de compter (même résultat)
    # ------------------------------------------------------------------

    def _compter_gpu(self, image):
        hauteur, largeur = image.shape

        # Copier les données dans la mémoire du GPU
        image_gpu = cuda.to_device(image)
        reference_gpu = cuda.to_device(self.reference)
        compteur_gpu = cuda.to_device(np.zeros(1, dtype=np.int32))

        # Combien de paquets de fils pour couvrir toute l'image (arrondi vers le haut)
        paquets = ((hauteur + FILS_PAR_BLOC[0] - 1) // FILS_PAR_BLOC[0],
                   (largeur + FILS_PAR_BLOC[1] - 1) // FILS_PAR_BLOC[1])

        # Lancer le noyau : un fil par pixel
        compter_pixels_changes[paquets, FILS_PAR_BLOC](image_gpu, reference_gpu,
                                                       self.seuil_pixel, compteur_gpu)

        # Rapatrier le seul nombre calculé
        return int(compteur_gpu.copy_to_host()[0])

    def _compter_cpu(self, image):
        ecart = np.abs(image.astype(np.float32) - self.reference)
        return int(np.count_nonzero(ecart > self.seuil_pixel))


if __name__ == "__main__":
    # Petit essai rapide : python detection.py
    detecteur = Detecteur()
    print("GPU disponible :", detecteur.gpu_disponible())

    fond = np.full((480, 640), 100, dtype=np.uint8)
    detecteur.definir_reference(fond)
    print("Image identique :", detecteur.analyser(fond))

    intrus = fond.copy()
    intrus[200:280, 300:380] = 255              # carré blanc de 80 x 80 (environ 2 %)
    print("Carré blanc     :", detecteur.analyser(intrus))
