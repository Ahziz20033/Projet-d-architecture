import json


from unittest.mock import MagicMock
from PIL import Image

from notification import NotificateurCourriel


def test_creer_message_avec_image(tmp_path):
    # 1. Préparer une configuration fictive et une petite image JPEG.
    secrets = tmp_path / "secrets.json"
    secrets.write_text(
        json.dumps({"smtp_username": "camera@example.com"}),
        encoding="utf-8"
    )
    image = tmp_path / "alerte.jpg"
    Image.new("L", (2, 2)).save(image)

    # 2. Construire le message.
    notificateur = NotificateurCourriel(secrets)
    destinataires = ["ahmed@example.com", "babacar@example.com"]
    message = notificateur._creer_message(
        "Alerte caméra", "Mouvement détecté", image, destinataires
    )

    # 3. Vérifier le contenu que recevra le destinataire.
    assert message["Subject"] == "Alerte caméra"
    assert message["From"] == "camera@example.com"
    assert message["To"] == ", ".join(destinataires)
    assert message.get_body().get_content().strip() == "Mouvement détecté"

    pieces = list(message.iter_attachments())
    assert len(pieces) == 1
    assert pieces[0].get_filename() == "alerte.jpg"
    assert pieces[0].get_content_type() == "image/jpeg"
    assert pieces[0].get_payload(decode=True) == image.read_bytes()

def test_envoyer_serveur_inaccessible(tmp_path, monkeypatch, caplog):
    secrets = tmp_path / "secrets.json"
    config = {
        "smtp_server": "smtp.example.com",
        "smtp_port": 587,
        "smtp_username": "camera@example.com",
        "smtp_password": "fictif"
    }
    secrets.write_text(json.dumps(config), encoding="utf-8")

    image = tmp_path / "alerte.jpg"
    Image.new("L", (2, 2)).save(image)

    def simuler_panne(*args, **kwargs):
        raise ConnectionRefusedError("Connexion refusée pour le test")

    monkeypatch.setattr("smtplib.SMTP", simuler_panne)

    notificateur = NotificateurCourriel(secrets)
    resultat = notificateur.envoyer(
        "Alerte caméra", "Mouvement détecté", image, ["test@example.com"]
    )
    assert resultat is False
    assert "Échec de la notification : ConnectionRefusedError" in caplog.messages

def test_envoyer_courriel_accepte(tmp_path, monkeypatch, caplog):
    caplog.set_level("INFO", logger="notification")
    secrets = tmp_path / "secrets.json"
    config = {
        "smtp_server": "smtp.example.com",
        "smtp_port": 587,
        "smtp_username": "camera@example.com",
        "smtp_password": "fictif"
    }
    secrets.write_text(json.dumps(config), encoding="utf-8")

    image = tmp_path / "alerte.jpg"
    Image.new("L", (2, 2)).save(image)

    # Simuler le serveur utilisé dans « with smtplib.SMTP(...) as serveur ».
    connexion = MagicMock()
    serveur = connexion.return_value.__enter__.return_value
    serveur.send_message.return_value = {}
    monkeypatch.setattr("smtplib.SMTP", connexion)

    notificateur = NotificateurCourriel(secrets)
    resultat = notificateur.envoyer(
        "Alerte caméra", "Mouvement détecté", image, ["test@example.com"]
    )

    serveur.starttls.assert_called_once()
    serveur.login.assert_called_once_with("camera@example.com", "fictif")
    serveur.send_message.assert_called_once()
    assert resultat is True
    assert "Courriel accepté par le serveur SMTP" in caplog.messages


def test_envoyer_refus_partiel(tmp_path, monkeypatch, caplog):
    secrets = tmp_path / "secrets.json"
    config = {
        "smtp_server": "smtp.example.com",
        "smtp_port": 587,
        "smtp_username": "camera@example.com",
        "smtp_password": "fictif"
    }
    secrets.write_text(json.dumps(config), encoding="utf-8")

    image = tmp_path / "alerte.jpg"
    Image.new("L", (2, 2)).save(image)

    # Le serveur simulé accepte Ahmed et refuse Babacar.
    connexion = MagicMock()
    serveur = connexion.return_value.__enter__.return_value
    serveur.send_message.return_value = {
        "babacar@example.com": (550, b"Adresse refusee")
    }
    monkeypatch.setattr("smtplib.SMTP", connexion)

    notificateur = NotificateurCourriel(secrets)
    destinataires = ["ahmed@example.com", "babacar@example.com"]
    resultat = notificateur.envoyer(
        "Alerte caméra", "Mouvement détecté", image, destinataires
    )

    # Un seul envoi pour les deux adresses, même en cas de refus partiel.
    serveur.send_message.assert_called_once()
    message = serveur.send_message.call_args.args[0]
    assert message["To"] == ", ".join(destinataires)
    assert resultat is False
    assert "Courriel refusé pour babacar@example.com (code SMTP 550)" in caplog.messages

def test_envoyer_tous_destinataires_refuses(tmp_path, monkeypatch, caplog):
    import smtplib

    secrets = tmp_path / "secrets.json"
    config = {
        "smtp_server": "smtp.example.com",
        "smtp_port": 587,
        "smtp_username": "camera@example.com",
        "smtp_password": "fictif"
    }
    secrets.write_text(json.dumps(config), encoding="utf-8")

    image = tmp_path / "alerte.jpg"
    Image.new("L", (2, 2)).save(image)

    refus = {
        "ahmed@example.com": (550, b"Adresse refusee"),
        "babacar@example.com": (551, b"Destinataire inconnu")
    }
    connexion = MagicMock()
    serveur = connexion.return_value.__enter__.return_value
    serveur.send_message.side_effect = smtplib.SMTPRecipientsRefused(refus)
    monkeypatch.setattr("smtplib.SMTP", connexion)

    notificateur = NotificateurCourriel(secrets)
    resultat = notificateur.envoyer(
        "Alerte caméra", "Mouvement détecté", image, list(refus)
    )

    assert resultat is False
    assert "Courriel refusé pour ahmed@example.com (code SMTP 550)" in caplog.messages
    assert "Courriel refusé pour babacar@example.com (code SMTP 551)" in caplog.messages
