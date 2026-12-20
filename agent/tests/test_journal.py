import asyncio
import io
import json
import logging

from langchain_core.language_models import BaseChatModel

from agent_reclamation import journal
from agent_reclamation.passage import passage, trace
from agent_reclamation.ports import Analyseur, Reclamations
from agent_reclamation.typage import JsonObject

from doubles_agent import (
    VERSION,
    AnalyseurSimule,
    ReclamationsEnMemoire,
    appel_fiche,
    contexte,
    message,
    modele,
    reclamation,
)


def lignes_du_passage(
    depot: Reclamations, analyseur: Analyseur | None = None, chat: BaseChatModel | None = None
) -> list[JsonObject]:
    tampon = io.StringIO()
    sortie = logging.StreamHandler(tampon)
    sortie.setFormatter(journal.FormatJson())
    racine = logging.getLogger()
    niveau = racine.level
    racine.addHandler(sortie)
    racine.setLevel(logging.INFO)
    try:
        asyncio.run(passage(contexte(depot, analyseur, chat)))
    finally:
        racine.removeHandler(sortie)
        racine.setLevel(niveau)
    return [json.loads(ligne) for ligne in tampon.getvalue().splitlines()]


def test_chaque_ligne_d_une_reclamation_porte_ses_identifiants() -> None:
    autre = reclamation([message("t", "text", 1)], numero_commande="BA-2026-000077")
    depot = ReclamationsEnMemoire([reclamation([message("v", "audio", 1)]), autre])
    chat = modele(appel_fiche(), appel_fiche())

    lignes = lignes_du_passage(depot, chat=chat)

    assert {ligne["passage_id"] for ligne in lignes} == {lignes[0]["passage_id"]}
    commandes = {ligne["commande"] for ligne in lignes if "commande" in ligne}
    assert commandes == {"BA-2026-000003", "BA-2026-000077"}
    termines = [ligne for ligne in lignes if ligne["message"] == "réclamation terminée"]
    assert sorted(ligne["commande"] for ligne in termines) == sorted(commandes)


def test_une_ligne_par_etape_dans_l_ordre() -> None:
    depot = ReclamationsEnMemoire([reclamation([message("v", "audio", 1)])])

    lignes = lignes_du_passage(depot, AnalyseurSimule())

    etapes = [ligne["message"] for ligne in lignes if ligne.get("commande")]
    assert etapes == [
        "réclamation commencée",
        "message analysé",
        "commande lue",
        "fiche rédigée",
        "dossier enregistré",
        "messages confirmés",
        "réclamation terminée",
    ]
    termine = next(ligne for ligne in lignes if ligne["message"] == "réclamation terminée")
    assert termine["statut"] == "traite"
    assert termine["severity"] == "INFO"


def test_trace_langsmith_porte_identifiants_et_version() -> None:
    with journal.identifiants(passage_id="p1", commande="BA-2026-000003"):
        config = trace(reclamation([message("m", "text", 1)]), VERSION)

    assert config["run_name"] == "reclamation BA-2026-000003"
    assert config["metadata"] == {
        "passage_id": "p1",
        "commande": "BA-2026-000003",
        "commit": "abc1234",
        "modele": "gemini-2.5-flash",
    }
    assert "commit:abc1234" in config["tags"]
