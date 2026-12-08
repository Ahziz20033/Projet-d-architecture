import json 
import smtplib
import ssl
import logging

from email.message import EmailMessage
from pathlib import Path

class NotificateurCourriel:
    def __init__(self, chemin_secrets=None):
        if chemin_secrets is None:
            chemin_secrets = Path(__file__).with_name("secrets.json")

        self.chemin_secrets = Path(chemin_secrets)

        with self.chemin_secrets.open(encoding="utf-8") as fichier:
            self._secrets = json.load(fichier)

    def _creer_message(self, sujet, texte, chemin_image, destinataires):
        message = EmailMessage()
        message["Subject"] = sujet
        message["From"] = self._secrets["smtp_username"]
        message["To"] = ", ".join(destinataires)
        message.set_content(texte)

        chemin_image = Path(chemin_image)
        with chemin_image.open("rb") as fichier:
            contenu_image = fichier.read()

        message.add_attachment(
            contenu_image,
            maintype="image",
            subtype="jpeg",
            filename=chemin_image.name
        )

        return message

    def envoyer(self, sujet, texte, chemin_image, destinataires):
        try:
            message = self._creer_message(
                sujet, texte, chemin_image, destinataires
            )

            with smtplib.SMTP(
                self._secrets["smtp_server"],
                self._secrets["smtp_port"],
                timeout=10
            ) as serveur:
                serveur.starttls(context=ssl.create_default_context())
                serveur.login(
                    self._secrets["smtp_username"],
                    self._secrets["smtp_password"]
                )
                try:
                    refus = serveur.send_message(message)
                except smtplib.SMTPRecipientsRefused as erreur:
                    refus = erreur.recipients               
                for adresse, (code, _) in refus.items():
                    logging.getLogger(__name__).warning(
                        "Courriel refusé pour %s (code SMTP %s)", adresse, code
                    )

                if not refus:
                    logging.getLogger(__name__).info("Courriel accepté par le serveur SMTP")
                return not refus


        except OSError as erreur:
            logging.getLogger(__name__).warning(
                "Échec de la notification : %s", type(erreur).__name__
            )
            return False