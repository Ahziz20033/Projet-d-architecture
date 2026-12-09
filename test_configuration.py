# Tests du composant Configuration
from configuration import Configuration, VALEURS_PAR_DEFAUT


def test_valeurs_par_defaut_sont_valides(tmp_path):
    config = Configuration(fichier=str(tmp_path / "config.json"))
    assert config.valider(VALEURS_PAR_DEFAUT) == []


def test_fichier_absent_donne_valeurs_par_defaut(tmp_path):
    config = Configuration(fichier=str(tmp_path / "inexistant.json"))
    parametres = config.charger()
    assert parametres["intervalle_s"] == 1
    assert parametres["seuil_pixel"] == 30


def test_intervalle_negatif_refuse(tmp_path):
    config = Configuration(fichier=str(tmp_path / "config.json"))
    mauvais = dict(VALEURS_PAR_DEFAUT)
    mauvais["intervalle_s"] = -2
    erreurs = config.sauvegarder(mauvais)
    assert len(erreurs) == 1
    assert config.obtenir("intervalle_s") == 1        # l'ancienne valeur reste


def test_adresse_courriel_invalide_refusee(tmp_path):
    config = Configuration(fichier=str(tmp_path / "config.json"))
    mauvais = dict(VALEURS_PAR_DEFAUT)
    mauvais["destinataires"] = ["pas_une_adresse"]
    assert len(config.valider(mauvais)) == 1


def test_sauvegarder_puis_relire(tmp_path):
    fichier = str(tmp_path / "config.json")
    nouveaux = dict(VALEURS_PAR_DEFAUT)
    nouveaux["seuil_pixel"] = 45
    nouveaux["destinataires"] = ["test@uqac.ca"]
    assert Configuration(fichier=fichier).sauvegarder(nouveaux) == []

    relu = Configuration(fichier=fichier).charger()
    assert relu["seuil_pixel"] == 45
    assert relu["destinataires"] == ["test@uqac.ca"]
