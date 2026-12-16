import requests
import numpy as np

from acquisition import preparer_image, SourceImagesLocales, CameraHTTP
from pathlib import Path 
from datetime import datetime 



def test_preparer_image():
    pixels = preparer_image("images_test/test.jpg")

    assert pixels is not None
    assert pixels.shape == (480, 640)
    assert pixels.dtype == np.uint8


def test_preparer_image_invalide():
    pixels = preparer_image("images_test/Image_invalide.jpg")

    assert pixels is None


def test_source_images_locales():
    source = SourceImagesLocales("images_test")

    resultat = source.obtenir_image()

    assert resultat is not None

    image, heure = resultat

    assert image.shape == (480, 640)
    assert image.dtype == np.uint8
    assert source.index == 2

    
    assert source.obtenir_image() is None

def test_dossier_vide(tmp_path):
    source = SourceImagesLocales(tmp_path)

    assert len(source.images) == 0
    assert source.obtenir_image() is None
    assert source.index == 0


def test_camera_http_erreur_connexion(monkeypatch):
    def fausse_requete(*args, **kwargs):
        raise requests.exceptions.ConnectionError(
            "Caméra inaccessible"
        )

    monkeypatch.setattr(
        requests,
        "get",
        fausse_requete
    )

    camera = CameraHTTP("http://127.0.0.1:8000/test.jpg")

    resultat = camera.obtenir_image()

    assert resultat is None
    assert camera.connectee is False


def test_camera_http_image_valide(monkeypatch):
    # Lire les données JPEG de notre image de test
    contenu_image = Path("images_test/test.jpg").read_bytes()

    # Simuler une réponse HTTP réussie
    class FausseReponse:
        status_code = 200
        content = contenu_image

        def raise_for_status(self):
            pass

    # Remplacer temporairement requests.get()
    def fausse_requete(*args, **kwargs):
        return FausseReponse()

    monkeypatch.setattr(requests, "get", fausse_requete)

    # Tester notre classe CameraHTTP
    camera = CameraHTTP("http://127.0.0.1:8000/test.jpg")

    resultat = camera.obtenir_image()

    assert resultat is not None

    pixels, heure = resultat

    assert isinstance(heure, datetime)

    assert pixels.shape == (480, 640)
    assert pixels.dtype == np.uint8
    assert camera.connectee is True


def test_camera_http_image_invalide(monkeypatch):

    class FausseReponse:
        status_code = 200
        content = b"Ceci n'est pas une image JPEG"

        def raise_for_status(self):
            pass

    def fausse_requete(*args, **kwargs):
        return FausseReponse()

    monkeypatch.setattr(requests, "get", fausse_requete)

    camera = CameraHTTP("http://127.0.0.1:8000/image.jpg")

    resultat = camera.obtenir_image()

    assert resultat is None
    assert camera.connectee is False


def test_etat_camera_http(monkeypatch):
    # Simuler une image JPEG valide
    contenu = Path("images_test/test.jpg").read_bytes()

    class FausseReponse:
        content = contenu

        def raise_for_status(self):
            pass

    def fausse_requete(*args, **kwargs):
        return FausseReponse()

    monkeypatch.setattr(requests, "get", fausse_requete)

    camera = CameraHTTP("http://127.0.0.1:8000/test.jpg")

    # Avant la première acquisition
    assert camera.est_connectee() is False

    # Après une acquisition réussie
    resultat = camera.obtenir_image()

    assert resultat is not None
    assert camera.est_connectee() is True


def test_camera_http_erreur_404(monkeypatch):

    class FausseReponse:
        def raise_for_status(self):
            raise requests.exceptions.HTTPError(
                "404 Not Found"
            )

    def fausse_requete(*args, **kwargs):
        return FausseReponse()

    monkeypatch.setattr(requests, "get", fausse_requete)

    camera = CameraHTTP("http://127.0.0.1:8000/inexistant.jpg")

    resultat = camera.obtenir_image()

    assert resultat is None
    assert camera.est_connectee() is False


def test_camera_http_avec_mot_de_passe(monkeypatch):
    # La caméra Hikvision du labo demande un identifiant (authentification Digest)
    contenu = Path("images_test/test.jpg").read_bytes()
    authentifications = []

    class FausseReponse:
        status_code = 200
        content = contenu

        def raise_for_status(self):
            pass

    def fausse_requete(*args, **kwargs):
        authentifications.append(kwargs.get("auth"))
        return FausseReponse()

    monkeypatch.setattr(requests, "get", fausse_requete)

    camera = CameraHTTP("http://192.168.1.64/ISAPI/Streaming/channels/101/picture",
                        "admin", "motdepasse")
    assert camera.obtenir_image() is not None
    assert isinstance(authentifications[0], requests.auth.HTTPDigestAuth)


def test_camera_http_essaie_basic_si_digest_refuse(monkeypatch):
    contenu = Path("images_test/test.jpg").read_bytes()
    authentifications = []

    class Refus:
        status_code = 401

    class Reponse:
        status_code = 200
        content = contenu

        def raise_for_status(self):
            pass

    def fausse_requete(*args, **kwargs):
        authentifications.append(kwargs.get("auth"))
        return Refus() if len(authentifications) == 1 else Reponse()

    monkeypatch.setattr(requests, "get", fausse_requete)

    camera = CameraHTTP("http://192.168.1.64/image.jpg", "admin", "motdepasse")
    assert camera.obtenir_image() is not None
    assert authentifications[1] == ("admin", "motdepasse")      # 2e essai en Basic
