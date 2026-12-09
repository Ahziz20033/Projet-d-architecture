# Tests du composant Journal
from journal import Journal


def test_ecrire_une_ligne(tmp_path):
    fichier = str(tmp_path / "journal.txt")
    journal = Journal(fichier)
    journal.ecrire_info("Surveillance démarrée")
    journal.ecrire_erreur("Caméra déconnectée")
    journal.fermer()

    lignes = open(fichier, encoding="utf-8").read().splitlines()
    assert len(lignes) == 2
    assert "| INFO | Surveillance démarrée" in lignes[0]
    assert "| ERROR | Caméra déconnectée" in lignes[1]
    assert lignes[0][:4].isdigit()          # la ligne commence par l'année
