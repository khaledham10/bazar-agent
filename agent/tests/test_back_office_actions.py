import json
from decimal import Decimal

import httpx
import pytest

from agent_reclamation.acces.back_office import BackOfficeHttp
from agent_reclamation.traitements.paiement.ports import ActionRefusee

NUMERO = "BA-2026-000002"
ACTION = {"type": "refund", "reason": "Trop-perçu", "amount": 23.0,
          "created_at": "2026-12-20T10:00:00"}  # fmt: skip


def back_office(statut: int, corps: dict, recues: list[httpx.Request]) -> BackOfficeHttp:
    def repondre(requete: httpx.Request) -> httpx.Response:
        recues.append(requete)
        return httpx.Response(statut, json=corps)

    return BackOfficeHttp(httpx.Client(transport=httpx.MockTransport(repondre)), "https://bo")


def test_le_remboursement_envoie_le_montant_exact_et_le_motif() -> None:
    recues: list[httpx.Request] = []

    action = back_office(201, ACTION, recues).rembourser(NUMERO, Decimal("23"), "Trop-perçu")

    assert recues[0].method == "POST"
    assert str(recues[0].url) == f"https://bo/orders/{NUMERO}/refunds"
    assert json.loads(recues[0].content) == {"amount": "23.00", "reason": "Trop-perçu"}
    assert action.amount == Decimal("23")


def test_l_annulation_envoie_le_motif() -> None:
    recues: list[httpx.Request] = []
    annulation = ACTION | {"type": "cancellation", "amount": 394.95}

    back_office(201, annulation, recues).annuler(NUMERO, "Le client annule")

    assert str(recues[0].url) == f"https://bo/orders/{NUMERO}/cancellation"
    assert json.loads(recues[0].content) == {"reason": "Le client annule"}


def test_un_refus_metier_donne_la_raison_du_back_office() -> None:
    refus = {"detail": "Annulation refusée : la commande est déjà expédiée."}

    with pytest.raises(ActionRefusee, match="déjà expédiée"):
        back_office(409, refus, []).annuler(NUMERO, "Le client annule")


def test_une_panne_remonte_sans_nouvel_essai() -> None:
    recues: list[httpx.Request] = []

    with pytest.raises(httpx.HTTPStatusError):
        back_office(500, {"detail": "panne"}, recues).rembourser(NUMERO, Decimal("23"), "x")

    assert len(recues) == 1


def test_une_commande_inconnue_lors_d_une_action_est_une_erreur() -> None:
    with pytest.raises(httpx.HTTPStatusError):
        back_office(404, {"detail": "inconnue"}, []).annuler(NUMERO, "Le client annule")
