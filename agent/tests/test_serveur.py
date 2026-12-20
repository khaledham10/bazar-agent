from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from agent_reclamation import serveur
from agent_reclamation.config import Reglages

from doubles_agent import ReclamationsEnMemoire, contexte, message, reclamation

REGLAGES = Reglages(project_id="metal-calculus-508111-p8", commit="abc1234")


@pytest.fixture
def depot() -> Iterator[ReclamationsEnMemoire]:
    depot = ReclamationsEnMemoire([reclamation([message("m1", "text", 1)])])
    serveur.app.dependency_overrides = {
        serveur.lire_reglages: lambda: REGLAGES,
        serveur.fournir_contexte: lambda: contexte(depot),
    }
    yield depot
    serveur.app.dependency_overrides = {}


def test_sante_ne_lit_rien(depot: ReclamationsEnMemoire) -> None:
    with TestClient(serveur.app) as http:
        reponse = http.get("/sante")

    assert reponse.json() == {
        "pret": True,
        "projet": "metal-calculus-508111-p8",
        "version": {"commit": "abc1234", "modele": "gemini-2.5-flash"},
        "abonnement": "projects/metal-calculus-508111-p8/subscriptions/sub_chat",
    }
    assert depot.confirmes == []


def test_passage_renvoie_le_bilan(depot: ReclamationsEnMemoire) -> None:
    with TestClient(serveur.app) as http:
        reponse = http.post("/passages")

    assert reponse.status_code == 200
    (resultat,) = reponse.json()["reclamations"]
    assert resultat["commande"] == "BA-2026-000003"
    assert resultat["statut"] == "traite"
    assert depot.confirmes == ["ack-m1"]
