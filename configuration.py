# configuration.py
# Composant : Configuration (lot C - Babacar Diasse)
# Rôle : lire, vérifier et sauvegarder les paramètres du logiciel.
# Les paramètres sont gardés dans le fichier config.json.
# Les identifiants du courriel sont gardés à part, dans secrets.json
# (ce fichier est dans le .gitignore, il ne va jamais sur GitHub).

import json
import os


# Valeurs utilisées quand le fichier config.json n'existe pas encore.
# Elles viennent du document de spécification des exigences.
VALEURS_PAR_DEFAUT = {
    "url_camera": "http://205.237.248.39/axis-cgi/jpg/image.cgi?resolution=640x480",
    "intervalle_s": 1,              # une image par seconde
    "seuil_pixel": 30,              # différence minimale d'un pixel (0 à 255)
    "seuil_surface_pct": 0.5,       # pourcentage de pixels changés pour une alerte
    "delai_courriel_s": 15,         # temps minimum entre deux courriels
    "courriels_actifs": True,
    "destinataires": [],
    "dossier_alertes": "alertes",
}


class Configuration:

    def __init__(self, fichier="config.json", fichier_secrets="secrets.json"):
        self.fichier = fichier
        self.fichier_secrets = fichier_secrets
        # On commence avec une copie des valeurs par défaut
        self.parametres = dict(VALEURS_PAR_DEFAUT)

    def charger(self):
        """Lit config.json. Si le fichier n'existe pas ou est invalide,
        on garde les valeurs par défaut. Retourne les paramètres."""
        if not os.path.exists(self.fichier):
            return self.parametres

        try:
            with open(self.fichier, "r", encoding="utf-8") as f:
                valeurs_lues = json.load(f)
        except (OSError, json.JSONDecodeError):
            # Fichier abîmé : on garde les valeurs par défaut
            return self.parametres

        # On fusionne : une valeur absente du fichier garde sa valeur par défaut
        nouveaux = dict(VALEURS_PAR_DEFAUT)
        nouveaux.update(valeurs_lues)

        # On accepte seulement des valeurs valides
        if len(self.valider(nouveaux)) == 0:
            self.parametres = nouveaux
        return self.parametres

    def valider(self, parametres):
        """Vérifie les paramètres. Retourne une liste de messages d'erreur.
        Une liste vide veut dire que tout est correct."""
        erreurs = []

        url = parametres.get("url_camera", "")
        if not (str(url).startswith("http://") or str(url).startswith("https://")):
            erreurs.append("L'adresse de la caméra doit commencer par http:// ou https://")

        if not self._est_nombre(parametres.get("intervalle_s")) or parametres["intervalle_s"] <= 0:
            erreurs.append("L'intervalle doit être un nombre plus grand que 0.")

        seuil_pixel = parametres.get("seuil_pixel")
        if not self._est_nombre(seuil_pixel) or seuil_pixel < 0 or seuil_pixel > 255:
            erreurs.append("Le seuil de pixel doit être entre 0 et 255.")

        seuil_surface = parametres.get("seuil_surface_pct")
        if not self._est_nombre(seuil_surface) or seuil_surface <= 0 or seuil_surface > 100:
            erreurs.append("Le seuil de surface doit être entre 0 et 100 %.")

        # GestionnaireAlertes (lot A) exige au moins 15 secondes
        delai = parametres.get("delai_courriel_s")
        if not self._est_nombre(delai) or delai < 15:
            erreurs.append("Le délai entre deux courriels doit être d'au moins 15 secondes.")

        for adresse in parametres.get("destinataires", []):
            if "@" not in adresse or "." not in adresse:
                erreurs.append("Adresse courriel invalide : " + str(adresse))

        return erreurs

    def sauvegarder(self, parametres):
        """Vérifie puis enregistre les paramètres dans config.json.
        Retourne la liste des erreurs (vide si tout est enregistré)."""
        erreurs = self.valider(parametres)
        if len(erreurs) > 0:
            return erreurs  # on ne sauvegarde rien : les anciennes valeurs restent

        self.parametres = dict(parametres)
        with open(self.fichier, "w", encoding="utf-8") as f:
            json.dump(self.parametres, f, indent=4, ensure_ascii=False)
        return []

    def obtenir(self, nom):
        """Retourne la valeur d'un seul paramètre."""
        return self.parametres.get(nom)

    def charger_secrets(self):
        """Lit secrets.json (serveur SMTP, port, utilisateur, mot de passe).
        Retourne un dictionnaire vide si le fichier n'existe pas."""
        if not os.path.exists(self.fichier_secrets):
            return {}
        try:
            with open(self.fichier_secrets, "r", encoding="utf-8") as f:
                return json.load(f)
        except (OSError, json.JSONDecodeError):
            return {}

    def _est_nombre(self, valeur):
        # bool est un type de nombre en Python, on l'exclut
        return isinstance(valeur, (int, float)) and not isinstance(valeur, bool)
