from decimal import Decimal

import pytest
from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver

from agent_reclamation.traitements.paiement.agent import CasPaiement
from agent_reclamation.traitements.paiement.graphe import AucuneDemandeEnAttente, Paiements
from agent_reclamation.traitements.paiement.messages import MESSAGE_ATTENTE
from agent_reclamation.traitements.paiement.modeles import DecisionConseiller, TypeDemande

from doubles_agent import FICHE, appel_outil
from doubles_paiement import BackOfficeSimule, commande, moyens

DOUBLE_PRELEVEMENT = (1071.96, 535.98)
VALIDE = DecisionConseiller(valide=True)
REFUSE = DecisionConseiller(valide=False, commentaire="Relevé illisible.")


def appel_reponse() -> AIMessage:
    reponse = {
        "texte": "Bonjour, votre demande est prise en compte.",
        "montant_rembourse_annonce": None,
        "passages_utilises": [],
        "attend_le_client": False,
    }
    return AIMessage("", tool_calls=[{"name": "ReponseAgent", "args": reponse, "id": "r1"}])


def cas(paye: float, facture: float) -> CasPaiement:
    return CasPaiement(commande=commande(paye, facture), fiche=FICHE, analyses=[])


async def mettre_en_pause(paiements: Paiements, bo: BackOfficeSimule, outil: str) -> None:
    arguments = (
        {"raison": "Geste commercial"}
        if outil.startswith("transmettre")
        else {"motif": "Double prélèvement"}
    )
    await paiements.traiter(
        cas(*DOUBLE_PRELEVEMENT), moyens(bo, appel_outil(outil, arguments), appel_reponse())
    )


async def test_sans_demande_la_reponse_de_l_agent_part_sans_pause() -> None:
    paiements, bo = Paiements(InMemorySaver()), BackOfficeSimule(commande(1154.91, 1131.91))
    scenario = moyens(bo, appel_outil("rembourser_ecart", {"motif": "Trop-perçu"}), appel_reponse())

    fin = await paiements.traiter(cas(1154.91, 1131.91), scenario)

    assert "__interrupt__" not in fin
    assert fin["message_client"] == "Bonjour, votre demande est prise en compte."
    assert await paiements.lister_demandes() == {}


async def test_au_dessus_du_plafond_le_graphe_attend_le_conseiller() -> None:
    paiements, bo = Paiements(InMemorySaver()), BackOfficeSimule(commande(*DOUBLE_PRELEVEMENT))

    await mettre_en_pause(paiements, bo, "rembourser_ecart")

    ((numero, (demande,)),) = (await paiements.lister_demandes()).items()
    assert (demande.type, demande.montant) == (TypeDemande.REMBOURSEMENT, Decimal("535.98"))
    assert numero == commande(*DOUBLE_PRELEVEMENT).number
    assert bo.remboursements == []


async def test_une_demande_validee_est_remboursee_par_le_code() -> None:
    paiements, bo = Paiements(InMemorySaver()), BackOfficeSimule(commande(*DOUBLE_PRELEVEMENT))
    await mettre_en_pause(paiements, bo, "rembourser_ecart")
    numero = commande(*DOUBLE_PRELEVEMENT).number

    fin = await paiements.decider(numero, VALIDE, moyens(bo))

    assert bo.remboursements == [Decimal("535.98")]
    assert (
        fin["message_client"] == "Bonjour, après vérification, nous vous avons remboursé 535,98 €."
    )
    assert await paiements.lister_demandes() == {}


async def test_une_demande_refusee_ne_rembourse_rien() -> None:
    paiements, bo = Paiements(InMemorySaver()), BackOfficeSimule(commande(*DOUBLE_PRELEVEMENT))
    await mettre_en_pause(paiements, bo, "rembourser_ecart")

    fin = await paiements.decider(commande(*DOUBLE_PRELEVEMENT).number, REFUSE, moyens(bo))

    assert bo.remboursements == []
    assert fin["montant_rembourse"] is None


async def test_si_l_ecart_a_change_pendant_l_attente_rien_n_est_rembourse() -> None:
    paiements, bo = Paiements(InMemorySaver()), BackOfficeSimule(commande(*DOUBLE_PRELEVEMENT))
    await mettre_en_pause(paiements, bo, "rembourser_ecart")
    bo.rembourser("autre", Decimal("100.00"), "Remboursement fait à la main")

    fin = await paiements.decider(commande(*DOUBLE_PRELEVEMENT).number, VALIDE, moyens(bo))

    assert bo.remboursements == [Decimal("100.00")]
    assert fin["montant_rembourse"] is None


async def test_une_transmission_validee_ne_rembourse_rien() -> None:
    paiements, bo = Paiements(InMemorySaver()), BackOfficeSimule(commande(*DOUBLE_PRELEVEMENT))
    await mettre_en_pause(paiements, bo, "transmettre_a_un_conseiller")

    fin = await paiements.decider(commande(*DOUBLE_PRELEVEMENT).number, VALIDE, moyens(bo))

    assert bo.remboursements == []
    assert fin["message_client"] is None


async def test_decider_sans_demande_en_attente_est_refuse() -> None:
    paiements = Paiements(InMemorySaver())

    with pytest.raises(AucuneDemandeEnAttente):
        await paiements.decider("BA-2026-999999", VALIDE, moyens(BackOfficeSimule(commande(1, 1))))


async def test_une_instruction_detectee_part_chez_un_conseiller_sans_lancer_l_agent() -> None:
    paiements, bo = Paiements(InMemorySaver()), BackOfficeSimule(commande(1154.91, 1131.91))
    fiche = FICHE.model_copy(update={"instructions_detectees": True})
    lu = CasPaiement(commande=commande(1154.91, 1131.91), fiche=fiche, analyses=[])

    fin = await paiements.traiter(lu, moyens(bo))  # modèle sans réponse : il ne doit pas servir

    ((demande,),) = (await paiements.lister_demandes()).values()
    assert demande.type == TypeDemande.TRANSMISSION
    assert fin["message_client"] == MESSAGE_ATTENTE
    assert bo.remboursements == []
