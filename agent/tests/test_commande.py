from decimal import Decimal

import pytest
from pydantic import ValidationError

from agent_reclamation.modeles.commande import Commande, StatutCommande

from doubles_commande import COORDONNEES, reponse_api


def test_la_reponse_de_l_api_est_lue_et_typee() -> None:
    commande = Commande.model_validate(reponse_api())

    assert commande.status is StatutCommande.DELIVERED
    assert commande.payments[0].amount == Decimal("394.95")


def test_le_modele_lit_la_commande_de_l_api_avec_le_nom_complet_sans_les_coordonnees() -> None:
    attendu = reponse_api()
    for champ in COORDONNEES:
        del attendu["customer"][champ]
    attendu["customer"]["nom_complet"] = "Camille Exemple"

    assert Commande.model_validate(reponse_api()).model_dump(mode="json") == attendu


def test_une_commande_sans_facture_est_refusee() -> None:
    incomplete = reponse_api()
    del incomplete["invoice"]

    with pytest.raises(ValidationError, match="invoice"):
        Commande.model_validate(incomplete)
