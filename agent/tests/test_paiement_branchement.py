from decimal import Decimal

from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver

from agent_reclamation.passage import passage
from agent_reclamation.traitements.paiement.graphe import Paiements, ServicePaiement
from agent_reclamation.traitements.paiement.messages import MESSAGE_ATTENTE
from agent_reclamation.traitements.paiement.modeles import TypeDemande
from agent_reclamation.typage import JsonObject

from doubles_agent import (
    COMMANDE,
    FICHE_ABIME,
    ReclamationsEnMemoire,
    appel_fiche,
    appel_outil,
    contexte,
    message,
    modele,
    reclamation,
)
from doubles_paiement import BackOfficeSimule, commande, moyens

TROP_PERCU = (1154.91, 1131.91)
DOUBLE_PRELEVEMENT = (1071.96, 535.98)
TEXTE = "Bonjour, nous vous avons remboursé 23,00 €."
FICHE_PAIEMENT = FICHE_ABIME | {"probleme": "montant_incorrect"}


def appel_reponse() -> AIMessage:
    reponse = {
        "texte": TEXTE,
        "montant_rembourse_annonce": 23.0,
        "passages_utilises": ["PAI-6@cgv-paiement-v1"],
        "attend_le_client": False,
    }
    return AIMessage("", tool_calls=[{"name": "ReponseAgent", "args": reponse, "id": "r1"}])


def depot(paye: float, facture: float) -> ReclamationsEnMemoire:
    commandes = {COMMANDE: commande(paye, facture)}
    return ReclamationsEnMemoire([reclamation([message("m1", "text", 1)])], commandes)


def service(bo: BackOfficeSimule, *reponses: AIMessage) -> ServicePaiement:
    return ServicePaiement(Paiements(InMemorySaver()), moyens(bo, *reponses))


async def lancer(
    reclamations: ReclamationsEnMemoire, fiche: JsonObject, paiement: ServicePaiement | None
) -> None:
    await passage(contexte(reclamations, chat=modele(appel_fiche(fiche)), paiement=paiement))


async def test_une_reclamation_de_paiement_passe_par_l_agent_paiement() -> None:
    reclamations, bo = depot(*TROP_PERCU), BackOfficeSimule(commande(*TROP_PERCU))
    motif = {"motif": "Trop-perçu"}
    scenario = service(bo, appel_outil("rembourser_ecart", motif), appel_reponse())

    await lancer(reclamations, FICHE_PAIEMENT, scenario)

    assert bo.remboursements == [Decimal("23.00")]
    assert reclamations.dossiers[COMMANDE].paiement.message_client == TEXTE
    assert reclamations.journal == [f"enregistrer:{COMMANDE}", "confirmer"]


async def test_une_pause_n_empeche_pas_d_enregistrer_ni_de_confirmer() -> None:
    reclamations = depot(*DOUBLE_PRELEVEMENT)
    bo = BackOfficeSimule(commande(*DOUBLE_PRELEVEMENT))
    motif = {"motif": "Double prélèvement"}
    scenario = service(bo, appel_outil("rembourser_ecart", motif), appel_reponse())

    await lancer(reclamations, FICHE_PAIEMENT, scenario)

    issue = reclamations.dossiers[COMMANDE].paiement
    assert issue.message_client == MESSAGE_ATTENTE
    assert [(d.type, d.montant) for d in issue.demandes] == [
        (TypeDemande.REMBOURSEMENT, Decimal("535.98"))
    ]
    assert reclamations.journal == [f"enregistrer:{COMMANDE}", "confirmer"]


async def test_sans_service_paiement_rien_n_est_rembourse() -> None:
    reclamations = depot(*TROP_PERCU)

    await lancer(reclamations, FICHE_PAIEMENT, None)

    assert reclamations.dossiers[COMMANDE].paiement is None
    assert reclamations.journal == [f"enregistrer:{COMMANDE}", "confirmer"]


async def test_hors_paiement_l_agent_paiement_n_est_pas_lance() -> None:
    reclamations, bo = depot(*TROP_PERCU), BackOfficeSimule(commande(*TROP_PERCU))
    # Sans réponse prévue : un appel à l'agent paiement ferait échouer le passage.
    scenario = service(bo)

    await lancer(reclamations, FICHE_ABIME, scenario)

    assert reclamations.dossiers[COMMANDE].paiement is None
    assert bo.remboursements == []
