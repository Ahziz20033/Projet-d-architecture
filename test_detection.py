"""Tests du Detecteur (lot B). Lancer avec : python -m pytest test_detection.py"""

import numpy as np

from detection import Detecteur, N_CALME


def fond():
    """Image grise unie de 640 x 480."""
    return np.full((480, 640), 100, dtype=np.uint8)


def avec_carre(taille=80):
    """Fond avec un carré blanc (80 x 80 = 6 400 pixels, environ 2 % de l'image)."""
    image = fond()
    image[200:200 + taille, 300:300 + taille] = 255
    return image


def test_images_identiques_donnent_zero_pourcent():
    detecteur = Detecteur()
    detecteur.definir_reference(fond())
    resultat = detecteur.analyser(fond())
    assert resultat["pourcentage"] == 0.0
    assert resultat["etat"] == "normal"
    assert resultat["nouvelle_alerte"] is False


def test_carre_blanc_de_2_pourcent_declenche_une_alerte():
    detecteur = Detecteur()
    detecteur.definir_reference(fond())
    resultat = detecteur.analyser(avec_carre())
    assert abs(resultat["pourcentage"] - 100 * 6400 / 307200) < 0.01
    assert resultat["etat"] == "alerte"
    assert resultat["nouvelle_alerte"] is True


def test_petit_changement_sous_le_seuil_ne_declenche_rien():
    detecteur = Detecteur()
    detecteur.definir_reference(fond())
    resultat = detecteur.analyser(avec_carre(taille=10))   # 100 pixels, environ 0,03 %
    assert resultat["etat"] == "normal"


def test_ecart_sous_seuil_pixel_est_ignore():
    detecteur = Detecteur(seuil_pixel=30)
    detecteur.definir_reference(fond())
    image = np.full((480, 640), 120, dtype=np.uint8)       # écart de 20 partout
    assert detecteur.analyser(image)["pourcentage"] == 0.0


def test_image_plus_sombre_est_detectee():
    """Vérifie le piège uint8 : 50 - 100 ne doit pas devenir 206."""
    detecteur = Detecteur()
    detecteur.definir_reference(fond())
    image = fond()
    image[0:80, 0:80] = 50                                 # carré plus sombre
    assert detecteur.analyser(image)["nouvelle_alerte"] is True


def test_memes_images_donnent_toujours_le_meme_resultat():
    resultats = []
    for _ in range(3):
        detecteur = Detecteur()
        detecteur.definir_reference(fond())
        resultats.append(detecteur.analyser(avec_carre()))
    assert resultats[0] == resultats[1] == resultats[2]


def test_un_mouvement_qui_dure_ne_cree_qu_une_seule_alerte():
    detecteur = Detecteur()
    detecteur.definir_reference(fond())
    alertes = [detecteur.analyser(avec_carre())["nouvelle_alerte"] for _ in range(5)]
    assert alertes == [True, False, False, False, False]


def test_retour_a_normal_apres_plusieurs_images_calmes():
    detecteur = Detecteur()
    detecteur.definir_reference(fond())
    detecteur.analyser(avec_carre())                       # début de l'épisode
    for _ in range(N_CALME - 1):
        assert detecteur.analyser(fond())["etat"] == "alerte"
    assert detecteur.analyser(fond())["etat"] == "normal"
    # Un nouveau mouvement crée maintenant une NOUVELLE alerte
    assert detecteur.analyser(avec_carre())["nouvelle_alerte"] is True


def test_la_reference_ne_change_pas_pendant_une_alerte():
    detecteur = Detecteur()
    detecteur.definir_reference(fond())
    detecteur.analyser(avec_carre())
    assert np.all(detecteur.reference == 100)              # gelée : l'intrus n'y entre pas


def test_premiere_image_sans_reference_devient_la_reference():
    detecteur = Detecteur()
    resultat = detecteur.analyser(fond())
    assert resultat == {"pourcentage": 0.0, "etat": "normal", "nouvelle_alerte": False}
    assert detecteur.reference is not None


def test_changement_permanent_devient_la_nouvelle_reference():
    """Une voiture se gare et reste : après DUREE_MAX_ALERTE images, elle fait
    partie du décor, et l'intrus suivant est bien détecté."""
    from detection import DUREE_MAX_ALERTE
    detecteur = Detecteur()
    detecteur.definir_reference(fond())
    voiture = avec_carre()
    alertes = [detecteur.analyser(voiture)["nouvelle_alerte"] for _ in range(DUREE_MAX_ALERTE + 5)]
    assert alertes.count(True) == 1
    assert detecteur.etat == "normal"
    intrus = voiture.copy()
    intrus[0:80, 0:80] = 255
    assert detecteur.analyser(intrus)["nouvelle_alerte"] is True
