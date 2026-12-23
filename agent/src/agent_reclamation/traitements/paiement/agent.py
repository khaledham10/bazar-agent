"""L'agent paiement : un agent LangChain (`create_agent`) lit la commande, la fiche et les
analyses, appelle ses outils, puis rend sa réponse au format `ReponseAgent` (`ToolStrategy`).
Au-delà de `max_tours` appels au modèle : échec (`GraphRecursionError`)."""

import json
from dataclasses import dataclass

from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage

from agent_reclamation.consignes.paiement import PAIEMENT
from agent_reclamation.llm.cout import cout_message
from agent_reclamation.modeles.analyse import Analyse, pour_lecture
from agent_reclamation.modeles.commande import Commande
from agent_reclamation.modeles.fiche import Fiche
from agent_reclamation.traitements.paiement.modeles import Demande, ReponseAgent
from agent_reclamation.traitements.paiement.outils import creer_outils
from agent_reclamation.traitements.paiement.ports import ActionsCommande, Politique


@dataclass(frozen=True)
class CasPaiement:
    """Ce que lit l'agent. Les analyses et la commande font foi ; la fiche les résume."""

    commande: Commande
    fiche: Fiche
    analyses: list[Analyse]


@dataclass(frozen=True)
class MoyensPaiement:
    """Ce dont l'agent a besoin pour travailler, assemblé au démarrage."""

    modele: BaseChatModel
    nom_modele: str
    back_office: ActionsCommande
    politique: Politique
    max_tours: int


@dataclass(frozen=True)
class ResultatPaiement:
    reponse: ReponseAgent
    demandes: list[Demande]
    """Ce qui attend un conseiller."""
    cout_usd: float
    jetons: int


async def traiter_paiement(cas: CasPaiement, moyens: MoyensPaiement) -> ResultatPaiement:
    demandes: list[Demande] = []
    outils = creer_outils(
        cas.commande.number,
        cas.commande.placed_at.date(),
        moyens.back_office,
        moyens.politique,
        demandes,
    )
    agent = create_agent(
        moyens.modele,
        tools=outils,
        system_prompt=PAIEMENT,
        response_format=ToolStrategy(ReponseAgent),
        name="agent_paiement",
    )
    fin = await agent.ainvoke(
        {"messages": [HumanMessage(preparer_lecture(cas))]},
        # Un tour = le modèle puis ses outils ; +1 pour la réponse.
        config={"recursion_limit": 2 * moyens.max_tours + 1},
    )
    reponses = [m for m in fin["messages"] if isinstance(m, AIMessage)]
    return ResultatPaiement(
        reponse=fin["structured_response"],
        demandes=demandes,
        cout_usd=sum(cout_message(m, moyens.nom_modele) for m in reponses),
        jetons=compter_jetons(reponses),
    )


def preparer_lecture(cas: CasPaiement) -> str:
    """Ce que lit le modèle : la commande, la fiche, puis les analyses dans l'ordre d'envoi."""
    analyses = sorted(cas.analyses, key=lambda a: a.envoye_a)
    lecture = {
        "back_office": cas.commande.model_dump(mode="json"),
        "fiche": cas.fiche.model_dump(mode="json"),
        "messages": [pour_lecture(a) for a in analyses],
    }
    return json.dumps(lecture, ensure_ascii=False, indent=1)


def compter_jetons(reponses: list[AIMessage]) -> int:
    return sum((m.usage_metadata or {}).get("total_tokens", 0) for m in reponses)
