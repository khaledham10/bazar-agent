from decimal import Decimal

import pytest

from agent_reclamation.modeles.commande import Commande
from agent_reclamation.traitements.paiement.ecart import calculer_ecart

from doubles_commande import reponse_api


def commande(paye: float, facture: float, rembourse: float) -> Commande:
    return Commande.model_validate(reponse_api(paye, facture, rembourse))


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
