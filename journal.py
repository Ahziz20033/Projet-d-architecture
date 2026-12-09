# journal.py
# Composant : Journal (lot C - Babacar Diasse)
# Rôle : écrire les événements importants dans le fichier journal.txt,
# avec la date et l'heure. Tous les autres composants peuvent l'utiliser.
# Exemple de ligne : 2026-12-08 14:32:08 | INFO | Surveillance démarrée

import logging
from logging.handlers import RotatingFileHandler


class Journal:

    def __init__(self, fichier="journal.txt"):
        self.fichier = fichier
        # On crée un "logger" Python avec un nom unique pour ce fichier
        self.logger = logging.getLogger("videosurveillance." + fichier)
        self.logger.setLevel(logging.INFO)
        self.logger.propagate = False  # n'écrit pas aussi dans la console

        # On ajoute le fichier seulement une fois (sinon les lignes seraient doublées)
        if len(self.logger.handlers) == 0:
            # Taille limitée à 1 Mo, puis un nouveau fichier est commencé
            gestionnaire = RotatingFileHandler(fichier, maxBytes=1_000_000,
                                               backupCount=3, encoding="utf-8")
            format_ligne = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s",
                                             datefmt="%Y-%m-%d %H:%M:%S")
            gestionnaire.setFormatter(format_ligne)
            self.logger.addHandler(gestionnaire)

    def ecrire_info(self, message):
        """Écrit un événement normal (démarrage, arrêt, alerte...)."""
        self.logger.info(message)

    def ecrire_erreur(self, message):
        """Écrit une erreur (caméra déconnectée, courriel non envoyé...)."""
        self.logger.error(message)

    def fermer(self):
        """Ferme le fichier (utile à la fin du programme et dans les tests)."""
        for gestionnaire in list(self.logger.handlers):
            gestionnaire.close()
            self.logger.removeHandler(gestionnaire)
