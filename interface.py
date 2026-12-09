# interface.py
# Composant : Interface graphique (lot C - Babacar Diasse)
# Rôle : afficher la fenêtre Tkinter avec deux onglets (Surveillance et
# Configuration) et transmettre les commandes au contrôleur.
# L'interface ne fait aucun calcul.

import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from PIL import Image, ImageTk


LARGEUR_IMAGE = 640
HAUTEUR_IMAGE = 480


class FenetrePrincipale:

    def __init__(self, racine, controleur, configuration, creer_source_test):
        self.racine = racine
        self.controleur = controleur
        self.configuration = configuration
        # Fonction qui crée une source d'images à partir d'un dossier (mode test)
        self.creer_source_test = creer_source_test
        self.alertes = []            # liste des alertes de la session
        self.image_tk = None         # on garde l'image, sinon Tkinter l'efface

        self.racine.title("Système de vidéosurveillance")
        self.racine.protocol("WM_DELETE_WINDOW", self.fermer)

        onglets = ttk.Notebook(self.racine)
        onglets.pack(fill="both", expand=True, padx=8, pady=8)

        self.onglet_surveillance = ttk.Frame(onglets, padding=8)
        self.onglet_configuration = ttk.Frame(onglets, padding=8)
        onglets.add(self.onglet_surveillance, text="Surveillance")
        onglets.add(self.onglet_configuration, text="Configuration")

        self._construire_onglet_surveillance()
        self._construire_onglet_configuration()

        # On lit les messages du contrôleur toutes les 100 ms
        self.racine.after(100, self.lire_messages)

    # ------------------------------------------------------------------
    # Construction des onglets
    # ------------------------------------------------------------------

    def _construire_onglet_surveillance(self):
        cadre = self.onglet_surveillance

        # Zone de l'image (à gauche).
        # On y met tout de suite une image grise de 640 x 480 : avec une image,
        # Tkinter mesure la zone en pixels (avec du texte, il compterait en caractères).
        image_vide = Image.new("L", (LARGEUR_IMAGE, HAUTEUR_IMAGE), 220)
        self.image_tk = ImageTk.PhotoImage(image_vide)
        self.zone_image = tk.Label(cadre, image=self.image_tk, bg="#dddddd")
        self.zone_image.grid(row=0, column=0, rowspan=3, padx=(0, 10))

        self.texte_image = ttk.Label(cadre, text="Image reçue à : -     Changement : -")
        self.texte_image.grid(row=3, column=0, sticky="w", pady=(4, 0))

        # Boutons (sous l'image)
        boutons = ttk.Frame(cadre)
        boutons.grid(row=4, column=0, sticky="w", pady=6)
        ttk.Button(boutons, text="Démarrer", command=self.controleur.demarrer).pack(side="left", padx=2)
        ttk.Button(boutons, text="Arrêter", command=self.controleur.arreter).pack(side="left", padx=2)
        ttk.Button(boutons, text="Mode test", command=self.choisir_mode_test).pack(side="left", padx=2)

        # État du système (à droite)
        cadre_etat = ttk.LabelFrame(cadre, text="État du système", padding=8)
        cadre_etat.grid(row=0, column=1, sticky="new")
        self.etat_surveillance = ttk.Label(cadre_etat, text="Surveillance : arrêtée")
        self.etat_camera = ttk.Label(cadre_etat, text="Caméra : -")
        self.etat_gpu = ttk.Label(cadre_etat, text="GPU : -")
        self.etat_surveillance.pack(anchor="w")
        self.etat_camera.pack(anchor="w")
        self.etat_gpu.pack(anchor="w")

        # Historique des alertes (à droite)
        cadre_alertes = ttk.LabelFrame(cadre, text="Historique des alertes", padding=8)
        cadre_alertes.grid(row=1, column=1, sticky="nsew", pady=(8, 0))
        self.liste_alertes = tk.Listbox(cadre_alertes, width=50, height=15)
        self.liste_alertes.pack(fill="both", expand=True)
        self.liste_alertes.bind("<Double-Button-1>", self.ouvrir_alerte)
        ttk.Label(cadre_alertes, text="Double-clic : ouvrir l'image").pack(anchor="w")

        # Ligne de messages (en bas)
        self.texte_message = ttk.Label(cadre, text="", foreground="#555555")
        self.texte_message.grid(row=5, column=0, columnspan=2, sticky="w")

    def _construire_onglet_configuration(self):
        cadre = self.onglet_configuration
        p = self.configuration.parametres

        # Chaque ligne : (texte affiché, nom du paramètre)
        self.champs = {}
        lignes = [
            ("Adresse de la caméra", "url_camera"),
            ("Intervalle entre les images (s)", "intervalle_s"),
            ("Seuil de pixel (0 à 255)", "seuil_pixel"),
            ("Seuil de surface (%)", "seuil_surface_pct"),
            ("Délai entre deux courriels (s)", "delai_courriel_s"),
        ]
        for numero, (texte, nom) in enumerate(lignes):
            ttk.Label(cadre, text=texte).grid(row=numero, column=0, sticky="w", pady=3)
            champ = ttk.Entry(cadre, width=60)
            champ.insert(0, str(p[nom]))
            champ.grid(row=numero, column=1, sticky="w", pady=3)
            self.champs[nom] = champ

        numero = len(lignes)
        ttk.Label(cadre, text="Destinataires (séparés par des virgules)").grid(row=numero, column=0, sticky="w", pady=3)
        self.champ_destinataires = ttk.Entry(cadre, width=60)
        self.champ_destinataires.insert(0, ", ".join(p["destinataires"]))
        self.champ_destinataires.grid(row=numero, column=1, sticky="w", pady=3)

        self.courriels_actifs = tk.BooleanVar(value=p["courriels_actifs"])
        ttk.Checkbutton(cadre, text="Activer l'envoi des courriels",
                        variable=self.courriels_actifs).grid(row=numero + 1, column=1, sticky="w", pady=3)

        boutons = ttk.Frame(cadre)
        boutons.grid(row=numero + 2, column=1, sticky="w", pady=10)
        ttk.Button(boutons, text="Enregistrer", command=self.enregistrer_configuration).pack(side="left", padx=2)
        ttk.Button(boutons, text="Annuler", command=self.annuler_configuration).pack(side="left", padx=2)

    # ------------------------------------------------------------------
    # Fonctions d'affichage (appelées quand un message arrive)
    # ------------------------------------------------------------------

    def afficher_image(self, image, heure, pourcentage):
        photo = Image.fromarray(image)
        photo = redimensionner(photo, LARGEUR_IMAGE, HAUTEUR_IMAGE)
        self.image_tk = ImageTk.PhotoImage(photo)
        self.zone_image.config(image=self.image_tk)
        self.texte_image.config(text="Image reçue à : %s     Changement : %.1f %%"
                                     % (heure.strftime("%H:%M:%S"), pourcentage))

    def afficher_etat(self, surveillance, camera, gpu):
        self.etat_surveillance.config(text="Surveillance : " + ("active" if surveillance else "arrêtée"))
        self.etat_camera.config(text="Caméra : " + ("connectée" if camera else "déconnectée"))
        self.etat_gpu.config(text="GPU : " + ("utilisé" if gpu else "non disponible"))

    def ajouter_alerte(self, alerte):
        self.alertes.append(alerte)
        self.liste_alertes.insert("end", texte_alerte(alerte))
        self.liste_alertes.see("end")

    def demander_confirmation_reference(self, image):
        """Affiche l'image et demande si on l'utilise comme référence."""
        photo = redimensionner(Image.fromarray(image), LARGEUR_IMAGE, HAUTEUR_IMAGE)
        self.image_tk = ImageTk.PhotoImage(photo)
        self.zone_image.config(image=self.image_tk)
        return messagebox.askyesno("Image de référence",
                                   "Utiliser cette image comme image de référence ?\n"
                                   "La scène doit être vide (sans personne).")

    def lire_messages(self):
        """Lit tous les messages du contrôleur, puis se relance dans 100 ms."""
        while not self.controleur.file_messages.empty():
            message = self.controleur.file_messages.get()
            sorte = message["type"]

            if sorte == "image":
                self.afficher_image(message["image"], message["heure"], message["pourcentage"])
            elif sorte == "alerte":
                self.ajouter_alerte(message["alerte"])
            elif sorte == "etat":
                self.afficher_etat(message["surveillance"], message["camera"], message["gpu"])
            elif sorte == "reference":
                reponse = self.demander_confirmation_reference(message["image"])
                self.controleur.confirmer_reference(reponse)
            elif sorte == "message":
                self.texte_message.config(text=message["texte"])

        self.racine.after(100, self.lire_messages)

    # ------------------------------------------------------------------
    # Actions des boutons
    # ------------------------------------------------------------------

    def choisir_mode_test(self):
        dossier = filedialog.askdirectory(title="Choisir le dossier d'images de test")
        if not dossier:
            return
        try:
            source = self.creer_source_test(dossier)
        except OSError:
            messagebox.showerror("Mode test", "Impossible de lire ce dossier.")
            return
        if len(source.images) == 0:
            messagebox.showwarning("Mode test", "Ce dossier ne contient aucune image .jpg.")
            return
        self.controleur.lancer_mode_test(source)

    def ouvrir_alerte(self, evenement):
        selection = self.liste_alertes.curselection()
        if not selection:
            return
        chemin = self.alertes[selection[0]]["chemin_image"]
        if not os.path.exists(chemin):
            messagebox.showwarning("Alerte", "L'image de cette alerte a été supprimée.")
            return
        Image.open(chemin).show()   # ouvre l'image avec la visionneuse de l'ordinateur

    def enregistrer_configuration(self):
        nouveaux = dict(self.configuration.parametres)
        try:
            nouveaux["url_camera"] = self.champs["url_camera"].get().strip()
            nouveaux["intervalle_s"] = float(self.champs["intervalle_s"].get().replace(",", "."))
            nouveaux["seuil_pixel"] = int(self.champs["seuil_pixel"].get())
            nouveaux["seuil_surface_pct"] = float(self.champs["seuil_surface_pct"].get().replace(",", "."))
            nouveaux["delai_courriel_s"] = float(self.champs["delai_courriel_s"].get().replace(",", "."))
        except ValueError:
            messagebox.showerror("Configuration", "Les valeurs numériques sont invalides.")
            return

        texte = self.champ_destinataires.get()
        nouveaux["destinataires"] = [a.strip() for a in texte.split(",") if a.strip()]
        nouveaux["courriels_actifs"] = self.courriels_actifs.get()

        erreurs = self.configuration.sauvegarder(nouveaux)
        if erreurs:
            messagebox.showerror("Configuration", "\n".join(erreurs))
        else:
            messagebox.showinfo("Configuration", "Paramètres enregistrés.\n"
                                "Ils seront utilisés au prochain démarrage.")

    def annuler_configuration(self):
        """Remet dans les champs les valeurs enregistrées."""
        p = self.configuration.parametres
        for nom, champ in self.champs.items():
            champ.delete(0, "end")
            champ.insert(0, str(p[nom]))
        self.champ_destinataires.delete(0, "end")
        self.champ_destinataires.insert(0, ", ".join(p["destinataires"]))
        self.courriels_actifs.set(p["courriels_actifs"])

    def fermer(self):
        self.controleur.arreter()
        self.racine.destroy()


# ----------------------------------------------------------------------
# Petites fonctions sans fenêtre (faciles à tester avec PyTest)
# ----------------------------------------------------------------------

def redimensionner(photo, largeur_max, hauteur_max):
    """Réduit l'image pour qu'elle entre dans la zone, sans la déformer."""
    rapport = min(largeur_max / photo.width, hauteur_max / photo.height, 1)
    nouvelle_taille = (int(photo.width * rapport), int(photo.height * rapport))
    return photo.resize(nouvelle_taille)


def texte_alerte(alerte):
    """Texte d'une alerte dans la liste, ex. : 2026-12-08 14:32:08 - Mouvement détecté (4.8 %)
    L'alerte vient de GestionnaireAlertes.creer_alerte() (lot A) :
    {"heure": ..., "description": ..., "pourcentage": ..., "chemin_image": ...}"""
    return "%s - %s (%.1f %%)" % (alerte["heure"].strftime("%Y-%m-%d %H:%M:%S"),
                                  alerte["description"], alerte["pourcentage"])
