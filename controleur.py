# controleur.py
# Composant : Contrôleur principal (lot C - Babacar Diasse, intégration)
# Rôle : le "chef d'orchestre". Il fait circuler les données :
#   acquisition -> détection -> alertes -> notification,
# et envoie les résultats à l'interface.
# La boucle de surveillance tourne dans un fil séparé (thread) pour que
# la fenêtre ne gèle jamais.
#
# Messages envoyés à l'interface (dans self.file_messages) :
#   {"type": "reference", "image": ...}                 -> demander de confirmer la référence
#   {"type": "image", "image": ..., "heure": ..., "pourcentage": ..., "etat": ...}
#   {"type": "alerte", "alerte": {...}}
#   {"type": "etat", "surveillance": bool, "camera": bool, "gpu": bool}
#   {"type": "message", "texte": "..."}

import queue
import threading
import time


class Controleur:

    def __init__(self, configuration, journal, source, detecteur, alertes, notificateur=None):
        # Les objets des autres composants sont donnés au contrôleur.
        # Il les garde et les utilise (losange plein dans le diagramme de classes).
        self.configuration = configuration
        self.journal = journal
        self.camera = source            # la vraie source (caméra)
        self.source = source            # la source utilisée en ce moment
        self.detecteur = detecteur
        self.alertes = alertes
        self.notificateur = notificateur   # None si pas de secrets.json

        self.file_messages = queue.Queue()   # pour parler à l'interface
        self.arret = threading.Event()       # sert à arrêter la boucle proprement
        self.fil = None                      # le fil de surveillance
        self.image_reference = None          # image en attente de confirmation
        self.camera_connectee = True
        self.mode_test = False

    # ------------------------------------------------------------------
    # Fonctions appelées par l'interface
    # ------------------------------------------------------------------

    def demarrer(self):
        """Bouton Démarrer : surveillance avec la caméra."""
        if self.est_active():
            self._envoyer_message("La surveillance est déjà active.")
            return
        self.mode_test = False
        self.source = self.camera
        self._demander_reference()

    def lancer_mode_test(self, source_test):
        """Bouton Mode test : même surveillance, mais avec les images d'un dossier.
        Grâce à l'interface SourceImages, le reste du code ne change pas."""
        self.arreter()
        self.mode_test = True
        self.source = source_test
        self.journal.ecrire_info("Mode test activé")
        self._demander_reference()

    def confirmer_reference(self, oui):
        """L'utilisateur a répondu à la question sur l'image de référence.
        Si oui, on lance la boucle de surveillance."""
        if not oui or self.image_reference is None:
            self.image_reference = None
            self._envoyer_message("Démarrage annulé.")
            return

        self.detecteur.definir_reference(self.image_reference)
        self.image_reference = None

        # On écrit dans le journal AVANT de lancer le fil, pour garder l'ordre des lignes
        self.journal.ecrire_info("Surveillance démarrée" + (" (mode test)" if self.mode_test else ""))
        self.arret.clear()
        self.fil = threading.Thread(target=self.boucle_surveillance, daemon=True)
        self.fil.start()
        self._envoyer_etat()

    def arreter(self):
        """Demande à la boucle de s'arrêter après l'image en cours."""
        if not self.est_active():
            return
        self.arret.set()
        self.fil.join(timeout=5)   # on attend la fin du fil (5 s maximum)
        self.journal.ecrire_info("Surveillance arrêtée")
        self._envoyer_etat()

    def est_active(self):
        return self.fil is not None and self.fil.is_alive()

    # ------------------------------------------------------------------
    # Boucle de surveillance (tourne dans le fil séparé)
    # ------------------------------------------------------------------

    def boucle_surveillance(self):
        while not self.arret.is_set():
            debut = time.time()
            try:
                self._un_cycle()
            except Exception as erreur:
                # Une erreur ne doit jamais faire planter le logiciel
                self.journal.ecrire_erreur("Erreur dans la boucle : " + str(erreur))
                self._envoyer_message("Erreur : " + str(erreur))

            # On attend le reste de l'intervalle (1 s par défaut).
            # arret.wait() se réveille tout de suite si on clique sur Arrêter.
            intervalle = self.configuration.obtenir("intervalle_s") or 1
            temps_restant = intervalle - (time.time() - debut)
            if temps_restant > 0:
                self.arret.wait(temps_restant)

        self._envoyer_etat()   # la boucle est finie : on met l'état à jour

    def _un_cycle(self):
        resultat = self.source.obtenir_image()

        # 1) Pas d'image
        if resultat is None:
            if self.mode_test:
                # En mode test, plus d'image veut dire : fin du dossier
                self._envoyer_message("Fin des images de test.")
                self.journal.ecrire_info("Fin du mode test")
                self.arret.set()
                return
            # Avec la caméra : déconnectée -> on réessaie dans 5 secondes
            if self.camera_connectee:
                self.camera_connectee = False
                self.journal.ecrire_erreur("Caméra déconnectée")
                self._envoyer_message("Caméra déconnectée. Nouvel essai dans 5 secondes.")
                self._envoyer_etat()
            self.arret.wait(5)
            return

        if not self.camera_connectee:
            self.camera_connectee = True
            self.journal.ecrire_info("Caméra reconnectée")
            self._envoyer_message("Caméra reconnectée.")
            self._envoyer_etat()

        # 2) Détection
        image, heure = resultat
        analyse = self.detecteur.analyser(image)

        # 3) On envoie l'image et le résultat à l'interface
        self.file_messages.put({
            "type": "image",
            "image": image,
            "heure": heure,
            "pourcentage": analyse["pourcentage"],
            "etat": analyse["etat"],
        })

        # 4) Début d'un épisode : on crée une alerte, puis on envoie le courriel
        if analyse["nouvelle_alerte"]:
            alerte = self.alertes.creer_alerte(image, heure, analyse["pourcentage"])
            self.file_messages.put({"type": "alerte", "alerte": alerte})
            self.journal.ecrire_info("Alerte : mouvement de %.1f %%" % analyse["pourcentage"])
            self._envoyer_courriel(alerte)

    # ------------------------------------------------------------------
    # Courriel d'alerte
    # ------------------------------------------------------------------

    def _envoyer_courriel(self, alerte):
        """Envoie le courriel si c'est permis. L'envoi se fait dans un autre fil
        pour ne pas ralentir la surveillance (le serveur peut prendre du temps)."""
        if self.notificateur is None:
            return
        if self.mode_test:
            return                                   # pas de vrai courriel en mode test
        if not self.configuration.obtenir("courriels_actifs"):
            return
        destinataires = self.configuration.obtenir("destinataires")
        if not destinataires:
            return
        if not self.alertes.doit_envoyer_courriel(alerte["heure"]):
            return                                   # moins de 15 s depuis le dernier courriel

        fil_courriel = threading.Thread(target=self._envoi_courriel,
                                        args=(alerte, list(destinataires)), daemon=True)
        fil_courriel.start()
        return fil_courriel

    def _envoi_courriel(self, alerte, destinataires):
        heure = alerte["heure"]
        sujet = "Alerte vidéosurveillance - mouvement détecté"
        texte = ("Un mouvement a été détecté le %s à %s (%.1f %% de l'image a changé).\n"
                 "L'image de l'alerte est en pièce jointe."
                 % (heure.strftime("%Y-%m-%d"), heure.strftime("%H:%M:%S"), alerte["pourcentage"]))
        try:
            reussi = self.notificateur.envoyer(sujet, texte, alerte["chemin_image"], destinataires)
        except Exception as erreur:
            reussi = False
            self.journal.ecrire_erreur("Erreur courriel : " + str(erreur))

        if reussi:
            self.alertes.enregistrer_envoi_reussi(heure)
            self.journal.ecrire_info("Courriel d'alerte envoyé")
        else:
            self.journal.ecrire_erreur("Le courriel d'alerte n'a pas pu être envoyé")
            self._envoyer_message("Le courriel d'alerte n'a pas pu être envoyé.")

    # ------------------------------------------------------------------
    # Petites fonctions d'aide
    # ------------------------------------------------------------------

    def _demander_reference(self):
        """Prend une première image et demande à l'utilisateur de la
        confirmer comme image de référence."""
        resultat = self.source.obtenir_image()
        if resultat is None:
            self._envoyer_message("Impossible d'obtenir une image. Vérifiez la caméra.")
            self.journal.ecrire_erreur("Démarrage impossible : aucune image reçue")
            return
        image, heure = resultat
        self.image_reference = image
        self.file_messages.put({"type": "reference", "image": image})

    def _envoyer_message(self, texte):
        self.file_messages.put({"type": "message", "texte": texte})

    def _envoyer_etat(self):
        self.file_messages.put({
            "type": "etat",
            "surveillance": self.est_active() and not self.arret.is_set(),
            "camera": self.camera_connectee,
            "gpu": self.detecteur.gpu_disponible(),
        })
