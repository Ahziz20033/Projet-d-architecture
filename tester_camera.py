# tester_camera.py
# Petit outil pour le labo : vérifie que la caméra répond AVANT de lancer main.py.
# Il essaie les adresses d'image habituelles des caméras Hikvision
# et dit laquelle fonctionne.
#
# Pour lancer :  python tester_camera.py

import json
from io import BytesIO

import requests
from requests.auth import HTTPDigestAuth
from PIL import Image

ADRESSE_IP = "192.168.1.64"

# Adresses qui renvoient UNE image JPEG sur les caméras Hikvision
CHEMINS = [
    "/ISAPI/Streaming/channels/101/picture",   # flux principal
    "/ISAPI/Streaming/channels/102/picture",   # flux secondaire (plus petit, plus rapide)
    "/Streaming/channels/1/picture",           # anciens modèles
]


def lire_identifiants():
    try:
        with open("secrets.json", "r", encoding="utf-8") as f:
            secrets = json.load(f)
        return secrets.get("camera_utilisateur"), secrets.get("camera_mot_de_passe")
    except (OSError, json.JSONDecodeError):
        print("secrets.json introuvable : essai sans mot de passe.")
        return None, None


def essayer(url, utilisateur, mot_de_passe):
    for nom, auth in [("Digest", HTTPDigestAuth(utilisateur, mot_de_passe) if utilisateur else None),
                      ("Basic", (utilisateur, mot_de_passe) if utilisateur else None)]:
        try:
            reponse = requests.get(url, timeout=5, auth=auth)
        except requests.exceptions.RequestException as erreur:
            print("   Pas de réponse :", type(erreur).__name__)
            return False
        if reponse.status_code == 401:
            print("   Refusé avec", nom, "(code 401 : identifiant ou mot de passe)")
            continue
        if reponse.status_code != 200:
            print("   Code", reponse.status_code)
            return False
        try:
            image = Image.open(BytesIO(reponse.content))
            print("   OK avec", nom, "- image de", image.size[0], "x", image.size[1])
            image.save("image_camera.jpg")
            return True
        except OSError:
            print("   La réponse n'est pas une image.")
            return False
    return False


def main():
    utilisateur, mot_de_passe = lire_identifiants()
    print("Test de la caméra", ADRESSE_IP, "avec l'utilisateur", utilisateur)
    for chemin in CHEMINS:
        url = "http://" + ADRESSE_IP + chemin
        print("\nEssai :", url)
        if essayer(url, utilisateur, mot_de_passe):
            print("\n>>> Cette adresse fonctionne. Mettez-la dans l'onglet Configuration")
            print("    (ou dans config.json, \"url_camera\") :")
            print("    " + url)
            print("    L'image reçue est enregistrée dans image_camera.jpg")
            return
    print("\nAucune adresse n'a fonctionné. Vérifiez :")
    print(" - que le câble réseau est branché et que la caméra est allumée ;")
    print(" - que l'ordinateur a une adresse 192.168.1.x (voir les instructions) ;")
    print(" - que http://" + ADRESSE_IP + " s'ouvre dans le navigateur ;")
    print(" - l'identifiant et le mot de passe dans secrets.json.")


if __name__ == "__main__":
    main()
