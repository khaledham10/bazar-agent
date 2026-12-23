from decimal import Decimal

import pytest
from pydantic import ValidationError

from agent_reclamation.traitements.paiement.modeles import ReponseAgent


def test_le_montant_annonce_par_le_modele_est_lu_exactement() -> None:
    reponse = ReponseAgent.model_validate(
        {
            "texte": "Nous vous avons remboursé 23,00 €.",
            "montant_rembourse_annonce": "23.00",
            "passages_utilises": ["REM-4"],
            "attend_le_client": False,
        }
    )

    assert reponse.montant_rembourse_annonce == Decimal("23.00")


def test_un_montant_annonce_negatif_est_refuse() -> None:
    with pytest.raises(ValidationError):
        ReponseAgent(
            texte="…",
            montant_rembourse_annonce=Decimal("-5"),
            passages_utilises=[],
            attend_le_client=False,
        )


def test_chaque_champ_est_decrit_au_modele() -> None:
    proprietes = ReponseAgent.model_json_schema()["properties"]

    assert all("description" in champ for champ in proprietes.values())
