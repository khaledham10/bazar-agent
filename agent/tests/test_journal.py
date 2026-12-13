import asyncio
import io
import json
import logging

from test_graphe import contexte

from agent_reclamation import journal
from agent_reclamation.passage import passage

from doubles_agent import AnalyseurSimule, BoiteEnMemoire, appel_fiche, modele, paquet, recu


def lignes_du_passage(boite, analyseur=None, chat=None) -> list[dict]:
    tampon = io.StringIO()
    sortie = logging.StreamHandler(tampon)
    sortie.setFormatter(journal.FormatJson())
    racine = logging.getLogger()
    niveau = racine.level
    racine.addHandler(sortie)
    racine.setLevel(logging.INFO)
    try:
        asyncio.run(passage(contexte(boite, analyseur, chat)))
    finally:
        racine.removeHandler(sortie)
        racine.setLevel(niveau)
    return [json.loads(ligne) for ligne in tampon.getvalue().splitlines()]


def test_chaque_ligne_d_une_reclamation_porte_ses_identifiants() -> None:
    autre = paquet([recu("t", "text", 1)]) | {"commande": "BA-2026-000077"}
    boite = BoiteEnMemoire([paquet([recu("v", "audio", 1)]), autre])
    chat = modele(appel_fiche(), appel_fiche())

    lignes = lignes_du_passage(boite, chat=chat)

    assert {ligne["passage_id"] for ligne in lignes} == {lignes[0]["passage_id"]}
    par_commande: dict[str, set[str]] = {}
    for ligne in lignes:
        if "commande" in ligne:
            par_commande.setdefault(ligne["commande"], set()).add(ligne["traitement_id"])
    assert set(par_commande) == {"BA-2026-000003", "BA-2026-000077"}
    assert all(len(ids) == 1 for ids in par_commande.values())
    assert par_commande["BA-2026-000003"] != par_commande["BA-2026-000077"]


def test_une_ligne_par_etape_dans_l_ordre() -> None:
    boite = BoiteEnMemoire([paquet([recu("v", "audio", 1)])])

    lignes = lignes_du_passage(boite, AnalyseurSimule())

    etapes = [ligne["message"] for ligne in lignes if ligne.get("commande")]
    assert etapes == [
        "réclamation commencée",
        "message analysé",
        "commande lue",
        "modèle interrogé",
        "fiche enregistrée",
        "messages confirmés",
        "réclamation terminée",
    ]
    termine = next(ligne for ligne in lignes if ligne["message"] == "réclamation terminée")
    assert termine["statut"] == "traite"
    assert termine["severity"] == "INFO"
