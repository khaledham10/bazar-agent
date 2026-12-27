"""Graphe paiement : l'agent traite, puis, si une demande attend un conseiller, le graphe se met
en pause (`interrupt`) jusqu'à sa décision. Un fil par commande (`thread_id` = numéro).

Le checkpointer est en mémoire : une pause ne survit ni à l'arrêt de l'instance, ni à un
déploiement, et la décision doit arriver sur la même instance (projet de test).
"""

from dataclasses import asdict, dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any, NotRequired, TypedDict

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langgraph.types import Command, interrupt

from agent_reclamation.traitements.paiement.actions import rembourser_valide
from agent_reclamation.traitements.paiement.agent import (
    CasPaiement,
    MoyensPaiement,
    ResultatPaiement,
    traiter_paiement,
)
from agent_reclamation.traitements.paiement.messages import (
    MESSAGE_ATTENTE,
    annoncer_remboursement,
)
from agent_reclamation.traitements.paiement.modeles import (
    DecisionConseiller,
    Demande,
    IssuePaiement,
    Rembourse,
    Remboursement,
    TypeDemande,
)
from agent_reclamation.typage import JsonObject


class EtatPaiement(TypedDict):
    cas: CasPaiement
    resultat: NotRequired[ResultatPaiement]
    demandes: NotRequired[list[Demande]]
    """Ce qui attend un conseiller : demandes de l'agent, ou instruction détectée (RG-P14)."""
    decision: NotRequired[DecisionConseiller]
    montant_rembourse: NotRequired[Decimal | None]
    """Remboursé après la décision du conseiller."""
    message_client: NotRequired[str | None]
    """Fixe pendant l'attente (RG-P13) ; vide si le conseiller répond lui-même."""


type GraphePaiement = CompiledStateGraph[EtatPaiement, MoyensPaiement, EtatPaiement, EtatPaiement]


MOTIF_INSTRUCTIONS = "Instruction adressée à l'agent détectée dans un message ou un média."


class AucuneDemandeEnAttente(Exception):
    pass


def router_debut(etat: EtatPaiement) -> str:
    """Une instruction adressée à l'agent dans un message ou un média : aucun modèle muni
    d'outils ne lit la réclamation (RG-P14)."""
    return "signaler_instructions" if etat["cas"].fiche.instructions_detectees else "traiter"


def signaler_instructions(etat: EtatPaiement) -> JsonObject:
    transmission = Demande(
        TypeDemande.TRANSMISSION, etat["cas"].commande.number, MOTIF_INSTRUCTIONS
    )
    return {"demandes": [transmission], "message_client": MESSAGE_ATTENTE}


async def traiter(etat: EtatPaiement, runtime: Runtime[MoyensPaiement]) -> JsonObject:
    resultat = await traiter_paiement(etat["cas"], runtime.context)
    message = MESSAGE_ATTENTE if resultat.demandes else resultat.reponse.texte
    return {"resultat": resultat, "demandes": resultat.demandes, "message_client": message}


def router_apres_traitement(etat: EtatPaiement) -> str:
    return "attendre_conseiller" if etat["demandes"] else END


def attendre_conseiller(etat: EtatPaiement) -> JsonObject:
    """Rien avant `interrupt` : à la reprise, LangGraph rejoue ce nœud depuis son début."""
    reponse = interrupt([asdict(d) for d in etat["demandes"]])
    return {"decision": DecisionConseiller.model_validate(reponse)}


def appliquer_decision(etat: EtatPaiement, runtime: Runtime[MoyensPaiement]) -> JsonObject:
    """Le code rembourse ce que le conseiller a validé, sans redemander au modèle."""
    a_rembourser = [d for d in etat["demandes"] if d.type == TypeDemande.REMBOURSEMENT]
    if not etat["decision"].valide or not a_rembourser:
        return {"montant_rembourse": None, "message_client": None}
    issue = rembourser_valide(runtime.context.back_office, a_rembourser[0])
    if not isinstance(issue, Rembourse):
        return {"montant_rembourse": None, "message_client": None}
    return {
        "montant_rembourse": issue.montant,
        "message_client": annoncer_remboursement(issue.montant),
    }


def constituer_issue(
    fin: JsonObject, decision: DecisionConseiller, maintenant: datetime
) -> IssuePaiement:
    """Ce que la décision du conseiller laisse dans le dossier : plus aucune demande en attente."""
    montant = fin["montant_rembourse"]
    remboursement = (
        None
        if montant is None
        else Remboursement(
            montant=montant, rembourse_le=maintenant, commentaire=decision.commentaire
        )
    )
    return IssuePaiement(message_client=fin["message_client"], remboursement=remboursement)


def construire_graphe_paiement(checkpointer: BaseCheckpointSaver[Any]) -> GraphePaiement:
    graphe = StateGraph(EtatPaiement, context_schema=MoyensPaiement)
    graphe.add_node("signaler_instructions", signaler_instructions)
    graphe.add_node("traiter", traiter)
    graphe.add_node("attendre_conseiller", attendre_conseiller)
    graphe.add_node("appliquer_decision", appliquer_decision)
    graphe.add_conditional_edges(START, router_debut)
    graphe.add_edge("signaler_instructions", "attendre_conseiller")
    graphe.add_conditional_edges("traiter", router_apres_traitement)
    graphe.add_edge("attendre_conseiller", "appliquer_decision")
    graphe.add_edge("appliquer_decision", END)
    return graphe.compile(checkpointer=checkpointer, name="paiement")


def configurer_fil(numero: str) -> RunnableConfig:
    return {"configurable": {"thread_id": numero}}


class Paiements:
    """Le graphe paiement et son checkpointer : lancer, lister les pauses, reprendre."""

    def __init__(self, checkpointer: BaseCheckpointSaver[Any]) -> None:
        self._checkpointer = checkpointer
        self._graphe = construire_graphe_paiement(checkpointer)

    async def traiter(self, cas: CasPaiement, moyens: MoyensPaiement) -> JsonObject:
        fil = configurer_fil(cas.commande.number)
        return await self._graphe.ainvoke({"cas": cas}, fil, context=moyens)

    async def lister_demandes(self) -> dict[str, list[Demande]]:
        """Numéro de commande -> demandes qui attendent un conseiller (RG-P11)."""
        numeros = {
            tuple_.config["configurable"]["thread_id"]
            async for tuple_ in self._checkpointer.alist(None)
        }
        en_attente = {}
        for numero in sorted(numeros):
            etat = await self._graphe.aget_state(configurer_fil(numero))
            if etat.interrupts:
                en_attente[numero] = etat.values["demandes"]
        return en_attente

    async def decider(
        self, numero: str, decision: DecisionConseiller, moyens: MoyensPaiement
    ) -> JsonObject:
        fil = configurer_fil(numero)
        etat = await self._graphe.aget_state(fil)
        if not etat.interrupts:
            raise AucuneDemandeEnAttente(numero)
        return await self._graphe.ainvoke(
            Command(resume=decision.model_dump()), fil, context=moyens
        )


@dataclass(frozen=True)
class ServicePaiement:
    """Ce dont le graphe principal a besoin pour lancer le traitement paiement."""

    paiements: Paiements
    moyens: MoyensPaiement
