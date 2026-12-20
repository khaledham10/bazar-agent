from decimal import Decimal

import pytest

from agent_reclamation.modeles.commande import Commande
from agent_reclamation.traitements.paiement.annulation import (
    AnnulationImpossible,
    AnnulationPossible,
    verifier_annulation,
)

from doubles_commande import reponse_api


def commande(statut: str, paye: float = 80.0, rembourse: float = 0.0) -> Commande:
    reponse = reponse_api(paye, 80.0, rembourse) | {"status": statut}
    return Commande.model_validate(reponse)


def test_une_commande_payee_non_expediee_peut_etre_annulee_et_remboursee_du_reste() -> None:
    assert verifier_annulation(commande("paid", rembourse=10)) == AnnulationPossible(Decimal("70"))


@pytest.mark.parametrize(
    ("statut", "raison"),
    [("shipped", "déjà expédiée"), ("delivered", "déjà expédiée"), ("cancelled", "déjà annulée")],
)
def test_une_commande_partie_ou_annulee_ne_peut_pas_l_etre(statut: str, raison: str) -> None:
    verdict = verifier_annulation(commande(statut))

    assert isinstance(verdict, AnnulationImpossible) and raison in verdict.raison


def test_une_commande_introuvable_ne_peut_pas_etre_annulee() -> None:
    verdict = verifier_annulation(None)

    assert isinstance(verdict, AnnulationImpossible) and "introuvable" in verdict.raison
