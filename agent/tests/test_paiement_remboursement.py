from datetime import datetime
from decimal import Decimal

import pytest

from agent_reclamation.modeles.commande import Action, Commande
from agent_reclamation.ports import ActionRefusee
from agent_reclamation.traitements.paiement.remboursement import (
    AucunEcart,
    AValider,
    Rembourse,
    decider_remboursement,
    rembourser_ecart,
)

from doubles_commande import reponse_api

NUMERO = "BA-2026-000002"


class BackOfficeSimule:
    def __init__(self, commande: Commande | None) -> None:
        self._commande = commande
        self.remboursements: list[tuple[str, Decimal, str]] = []

    def commande(self, numero: str) -> Commande | None:
        return self._commande

    def rembourser(self, numero: str, montant: Decimal, motif: str) -> Action:
        self.remboursements.append((numero, montant, motif))
        return Action(
            type="refund", reason=motif, amount=montant, created_at=datetime(2026, 12, 20, 10)
        )

    def annuler(self, numero: str, motif: str) -> Action:
        raise AssertionError("pas d'annulation ici")


def back_office(paye: float, facture: float) -> BackOfficeSimule:
    return BackOfficeSimule(Commande.model_validate(reponse_api(paye, facture, 0)))


@pytest.mark.parametrize(
    ("ecart", "decision"),
    [
        pytest.param("23.00", Rembourse(Decimal("23.00")), id="sous-le-plafond"),
        pytest.param("50.00", Rembourse(Decimal("50.00")), id="pile-le-plafond"),
        pytest.param("50.01", AValider(Decimal("50.01")), id="au-dessus"),
        pytest.param("0", AucunEcart(Decimal("0")), id="rien-paye-en-trop"),
        pytest.param("-80", AucunEcart(Decimal("-80")), id="deja-trop-rembourse"),
    ],
)
def test_le_plafond_decide_qui_rembourse(ecart: str, decision: object) -> None:
    assert decider_remboursement(Decimal(ecart)) == decision


def test_un_trop_percu_sous_le_plafond_est_rembourse_d_apres_la_commande_relue() -> None:
    bo = back_office(paye=1154.91, facture=1131.91)

    decision = rembourser_ecart(bo, NUMERO, "Trop-perçu signalé")

    assert decision == Rembourse(Decimal("23.00"))
    assert bo.remboursements == [(NUMERO, Decimal("23.00"), "Trop-perçu signalé")]


def test_au_dessus_du_plafond_rien_n_est_rembourse() -> None:
    bo = back_office(paye=1071.96, facture=535.98)

    decision = rembourser_ecart(bo, NUMERO, "Double prélèvement")

    assert decision == AValider(Decimal("535.98"))
    assert bo.remboursements == []


def test_sans_ecart_rien_n_est_rembourse() -> None:
    bo = back_office(paye=207.98, facture=207.98)

    assert rembourser_ecart(bo, NUMERO, "Trop-perçu") == AucunEcart(Decimal("0"))
    assert bo.remboursements == []


def test_une_commande_introuvable_est_refusee() -> None:
    with pytest.raises(ActionRefusee, match="introuvable"):
        rembourser_ecart(BackOfficeSimule(None), NUMERO, "Trop-perçu")
