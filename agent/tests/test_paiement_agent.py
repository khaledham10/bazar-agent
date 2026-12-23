import json
from decimal import Decimal

import pytest
from langchain_core.messages import AIMessage
from langgraph.errors import GraphRecursionError

from agent_reclamation.modeles.analyse import Analyse
from agent_reclamation.modeles.valeurs import Langue, TypeMessage
from agent_reclamation.traitements.paiement.agent import (
    CasPaiement,
    MoyensPaiement,
    preparer_lecture,
    traiter_paiement,
)
from agent_reclamation.traitements.paiement.modeles import Demande, TypeDemande

from doubles_agent import FICHE, appel_outil, modele
from doubles_paiement import BackOfficeSimule, PolitiqueSimulee, commande

REPONSE = {
    "texte": "Bonjour, nous vous avons remboursé 23,00 €.",
    "montant_rembourse_annonce": 23.0,
    "passages_utilises": ["PAI-6"],
    "attend_le_client": False,
}


def analyse(message_id: str, envoye_a: int, compris: str) -> Analyse:
    return Analyse(
        lisible=True,
        langue=Langue.FRANCAIS,
        compris=compris,
        message_id=message_id,
        type=TypeMessage.TEXTE,
        envoye_a=envoye_a,
        modele="simule",
    )


def cas(paye: float, facture: float) -> CasPaiement:
    return CasPaiement(
        commande=commande(paye, facture),
        fiche=FICHE,
        analyses=[analyse("m1", 1_000, "J'ai payé trop.")],
    )


def moyens(bo: BackOfficeSimule, *reponses: AIMessage, max_tours: int = 5) -> MoyensPaiement:
    return MoyensPaiement(
        modele=modele(*reponses),
        nom_modele="gemini-2.5-flash",
        back_office=bo,
        politique=PolitiqueSimulee(),
        max_tours=max_tours,
    )


def appel_reponse() -> AIMessage:
    return AIMessage(
        "",
        tool_calls=[{"name": "ReponseAgent", "args": REPONSE, "id": "r1"}],
        usage_metadata={"input_tokens": 1000, "output_tokens": 200, "total_tokens": 1200},
    )


async def test_un_trop_percu_est_rembourse_et_la_reponse_rendue() -> None:
    bo = BackOfficeSimule(commande(1154.91, 1131.91))
    scenario = moyens(bo, appel_outil("rembourser_ecart", {"motif": "Trop-perçu"}), appel_reponse())

    resultat = await traiter_paiement(cas(1154.91, 1131.91), scenario)

    assert bo.remboursements == [Decimal("23.00")]
    assert resultat.reponse.montant_rembourse_annonce == Decimal("23")
    assert resultat.demandes == []
    assert resultat.jetons == 1200


async def test_au_dessus_du_plafond_rien_n_est_rembourse_et_une_demande_est_notee() -> None:
    bo = BackOfficeSimule(commande(1071.96, 535.98))
    scenario = moyens(
        bo, appel_outil("rembourser_ecart", {"motif": "Double prélèvement"}), appel_reponse()
    )

    resultat = await traiter_paiement(cas(1071.96, 535.98), scenario)

    assert bo.remboursements == []
    assert [d.type for d in resultat.demandes] == [TypeDemande.REMBOURSEMENT]
    assert isinstance(resultat.demandes[0], Demande)


async def test_un_agent_qui_ne_rend_jamais_sa_reponse_s_arrete_apres_max_tours() -> None:
    boucle = [appel_outil("chercher_politique", {"question": "?"}, f"o{i}") for i in range(10)]
    scenario = moyens(BackOfficeSimule(commande(1, 1)), *boucle, max_tours=2)

    with pytest.raises(GraphRecursionError):
        await traiter_paiement(cas(1, 1), scenario)


def test_le_modele_lit_la_commande_la_fiche_et_les_messages_dans_l_ordre_d_envoi() -> None:
    lu = CasPaiement(
        commande=commande(80, 80),
        fiche=FICHE,
        analyses=[analyse("m2", 2_000, "Finalement je garde."), analyse("m1", 1_000, "J'annule.")],
    )

    lecture = json.loads(preparer_lecture(lu))

    assert list(lecture) == ["back_office", "fiche", "messages"]
    assert [m["compris"] for m in lecture["messages"]] == ["J'annule.", "Finalement je garde."]
