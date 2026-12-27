import asyncio
from collections.abc import Iterator
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver

from agent_reclamation import serveur
from agent_reclamation.config import Reglages
from agent_reclamation.traitements.paiement.agent import CasPaiement
from agent_reclamation.traitements.paiement.graphe import Paiements
from agent_reclamation.traitements.paiement.modeles import IssuePaiement

from doubles_agent import (
    FICHE,
    ReclamationsEnMemoire,
    appel_outil,
    contexte,
    message,
    reclamation,
)
from doubles_paiement import BackOfficeSimule, commande, moyens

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


@pytest.fixture
def conseiller() -> Iterator[tuple[Paiements, BackOfficeSimule]]:
    paiements = Paiements(InMemorySaver())
    bo = BackOfficeSimule(commande(1071.96, 535.98))
    serveur.app.dependency_overrides = {
        serveur.lire_reglages: lambda: REGLAGES,
        serveur.fournir_paiements: lambda: paiements,
        serveur.fournir_moyens_paiement: lambda: moyens(bo),
    }
    yield paiements, bo
    serveur.app.dependency_overrides = {}


class DossiersSimules:
    def __init__(self) -> None:
        self.decisions: dict[str, IssuePaiement] = {}

    def enregistrer_decision(self, numero_commande: str, issue: IssuePaiement) -> None:
        self.decisions[numero_commande] = issue


@pytest.fixture
def dossiers() -> Iterator[DossiersSimules]:
    dossiers = DossiersSimules()
    serveur.app.dependency_overrides[serveur.fournir_dossiers] = lambda: dossiers
    yield dossiers


def mettre_en_pause(paiements: Paiements, bo: BackOfficeSimule) -> str:
    reponse = {
        "texte": "…",
        "montant_rembourse_annonce": None,
        "passages_utilises": [],
        "attend_le_client": False,
    }
    scenario = moyens(
        bo,
        appel_outil("rembourser_ecart", {"motif": "Double prélèvement"}),
        AIMessage("", tool_calls=[{"name": "ReponseAgent", "args": reponse, "id": "r1"}]),
    )
    cas = CasPaiement(commande=commande(1071.96, 535.98), fiche=FICHE, analyses=[])
    asyncio.run(paiements.traiter(cas, scenario))
    return cas.commande.number


def test_le_conseiller_voit_les_demandes_en_attente(
    conseiller: tuple[Paiements, BackOfficeSimule],
) -> None:
    numero = mettre_en_pause(*conseiller)

    with TestClient(serveur.app) as http:
        reponse = http.get("/demandes")

    ((demande,),) = reponse.json().values()
    assert list(reponse.json()) == [numero]
    assert (demande["type"], demande["montant"]) == ("remboursement", "535.98")


def test_la_decision_du_conseiller_reprend_le_traitement(
    conseiller: tuple[Paiements, BackOfficeSimule], dossiers: DossiersSimules
) -> None:
    numero = mettre_en_pause(*conseiller)

    with TestClient(serveur.app) as http:
        reponse = http.post(f"/demandes/{numero}/decision", json={"valide": True})

    assert reponse.status_code == 200
    assert reponse.json()["montant_rembourse"] == "535.98"
    assert conseiller[1].remboursements == [Decimal("535.98")]


def test_une_decision_sans_demande_en_attente_rend_404(
    conseiller: tuple[Paiements, BackOfficeSimule], dossiers: DossiersSimules
) -> None:
    with TestClient(serveur.app) as http:
        reponse = http.post("/demandes/BA-2026-999999/decision", json={"valide": True})

    assert reponse.status_code == 404


def test_un_remboursement_valide_est_ecrit_dans_le_dossier(
    conseiller: tuple[Paiements, BackOfficeSimule], dossiers: DossiersSimules
) -> None:
    numero = mettre_en_pause(*conseiller)

    with TestClient(serveur.app) as http:
        http.post(f"/demandes/{numero}/decision", json={"valide": True, "commentaire": "vu"})

    issue = dossiers.decisions[numero]
    assert issue.demandes == []
    assert issue.remboursement is not None
    assert (issue.remboursement.montant, issue.remboursement.commentaire) == (
        Decimal("535.98"),
        "vu",
    )


def test_un_refus_ne_laisse_aucun_remboursement_dans_le_dossier(
    conseiller: tuple[Paiements, BackOfficeSimule], dossiers: DossiersSimules
) -> None:
    numero = mettre_en_pause(*conseiller)

    with TestClient(serveur.app) as http:
        http.post(f"/demandes/{numero}/decision", json={"valide": False})

    issue = dossiers.decisions[numero]
    assert (issue.demandes, issue.remboursement) == ([], None)
