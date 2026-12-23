from decimal import Decimal

import pytest

from agent_reclamation.modeles.commande import Commande
from agent_reclamation.traitements.paiement.modeles import (
    AnnulationImpossible,
    AnnulationPossible,
    AucunEcart,
    AValider,
    Rembourse,
)
from agent_reclamation.traitements.paiement.regles import (
    calculer_ecart,
    decider_remboursement,
    verifier_annulation,
)

from doubles_commande import reponse_api


def commande(
    paye: float, facture: float, rembourse: float = 0, statut: str = "delivered"
) -> Commande:
    return Commande.model_validate(reponse_api(paye, facture, rembourse) | {"status": statut})


# Écart (RG-P1)


@pytest.mark.parametrize(
    ("paye", "facture", "rembourse", "ecart"),
    [
        pytest.param(1154.91, 1131.91, 0.0, "23.00", id="trop-percu"),
        pytest.param(1071.96, 535.98, 0.0, "535.98", id="double-prelevement"),
        pytest.param(1154.91, 1131.91, 23.0, "0", id="deja-rembourse"),
        pytest.param(207.98, 207.98, 0.0, "0", id="paiement-normal"),
        pytest.param(80.0, 80.0, 80.0, "-80", id="commande-annulee-et-remboursee"),
    ],
)
def test_l_ecart_est_le_paye_moins_le_facture_et_le_deja_rembourse(
    paye: float, facture: float, rembourse: float, ecart: str
) -> None:
    assert calculer_ecart(commande(paye, facture, rembourse)) == Decimal(ecart)


def test_l_ecart_est_exact_la_ou_le_float_ne_l_est_pas() -> None:
    assert 0.3 - 0.1 - 0.2 != 0
    assert calculer_ecart(commande(0.3, 0.1, 0.2)) == 0


# Plafond d'autonomie (RG-P2)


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


# Annulation (RG-P4)


def test_une_commande_payee_non_expediee_peut_etre_annulee_et_remboursee_du_reste() -> None:
    assert verifier_annulation(commande(80, 80, rembourse=10, statut="paid")) == AnnulationPossible(
        Decimal("70")
    )


@pytest.mark.parametrize(
    ("statut", "raison"),
    [("shipped", "déjà expédiée"), ("delivered", "déjà expédiée"), ("cancelled", "déjà annulée")],
)
def test_une_commande_partie_ou_annulee_ne_peut_pas_l_etre(statut: str, raison: str) -> None:
    verdict = verifier_annulation(commande(80, 80, statut=statut))

    assert isinstance(verdict, AnnulationImpossible) and raison in verdict.raison


def test_une_commande_introuvable_ne_peut_pas_etre_annulee() -> None:
    verdict = verifier_annulation(None)

    assert isinstance(verdict, AnnulationImpossible) and "introuvable" in verdict.raison
