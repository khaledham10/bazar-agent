"""Nœud `rediger_fiche` : un agent LangChain (`create_agent`) lit le dossier de la réclamation,
appelle au besoin ses outils (`lire_commande`, `reanalyser_media`), puis rend la fiche au format
`Fiche` (`ToolStrategy`). Au-delà de `max_tours` appels au modèle : échec."""

import json
import logging
from datetime import UTC, datetime

from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.runtime import Runtime

from agent_reclamation import journal
from agent_reclamation.consignes.contexte import CONTEXTE
from agent_reclamation.consignes.fiche import FICHE
from agent_reclamation.contexte import Contexte
from agent_reclamation.llm.cout import cout_usd
from agent_reclamation.modeles.analyse import Analyse
from agent_reclamation.modeles.commande import COMMANDE_INTROUVABLE
from agent_reclamation.modeles.etat import Etat, EtatRedaction
from agent_reclamation.modeles.fiche import Fiche
from agent_reclamation.outils.catalogue import OUTILS
from agent_reclamation.typage import JsonObject

logger = logging.getLogger(__name__)


async def rediger_fiche(etat: Etat, runtime: Runtime[Contexte]) -> JsonObject:
    contexte = runtime.context
    redacteur = create_agent(
        contexte.modele_chat,
        tools=OUTILS,
        system_prompt=f"{CONTEXTE}\n\n{FICHE}",
        response_format=ToolStrategy(Fiche),
        state_schema=EtatRedaction,
        context_schema=Contexte,
        name="redacteur",
    )
    fin = await redacteur.ainvoke(
        {
            "messages": [
                HumanMessage(json.dumps(preparer_lecture(etat), ensure_ascii=False, indent=1))
            ],
            "reclamation": etat["reclamation"],
            "analyses": etat["analyses"],
            "cout_usd": 0.0,
            "jetons": 0,
        },
        context=contexte,
        # Un tour = le modèle puis ses outils ; +1 pour la fiche.
        config={"recursion_limit": 2 * contexte.max_tours + 1},
    )
    reponses = [m for m in fin["messages"] if isinstance(m, AIMessage)]
    cout = fin["cout_usd"] + sum(cout_message(m, contexte.version.modele) for m in reponses)
    jetons = fin["jetons"] + sum((m.usage_metadata or {}).get("total_tokens", 0) for m in reponses)
    journal.info(logger, "fiche rédigée", appels_modele=len(reponses), cout_usd=round(cout, 5))
    return {"fiche": fin["structured_response"], "cout_usd": cout, "jetons": jetons}


def preparer_lecture(etat: Etat) -> JsonObject:
    """Ce que le modèle lit : la commande et toutes les analyses, dans l'ordre d'envoi."""
    reclamation = etat["reclamation"]
    analyses = sorted(
        [*reclamation.analyses_existantes, *etat["analyses"]], key=lambda a: a.envoye_a
    )
    commande = etat.get("commande")
    # Légende écrite d'un média : l'analyse peut en omettre une partie, on la donne telle quelle.
    textes = {m.id: m.texte for m in reclamation.messages if m.texte and m.media}
    return {
        "commande": reclamation.numero_commande,
        "back_office": commande.model_dump(mode="json") if commande else COMMANDE_INTROUVABLE,
        "messages": [pour_lecture(a, textes.get(a.message_id)) for a in analyses],
    }


def pour_lecture(analyse: Analyse, texte: str | None = None) -> JsonObject:
    """Une analyse sans ce qui ne sert pas au modèle (coût, lien du média), date lisible, et la
    légende écrite par le client tel quelle (instructions glissées, détails)."""
    envoye = datetime.fromtimestamp(analyse.envoye_a / 1000, UTC).isoformat(timespec="minutes")
    champs = analyse.model_dump(
        mode="json",
        include={
            "message_id",
            "type",
            "lisible",
            "langue",
            "emotion",
            "compris",
            "transcription",
            "description",
        },
    )
    return {"envoye_le": envoye, **champs, **({"texte_du_client": texte} if texte else {})}


def cout_message(message: AIMessage, nom_modele: str) -> float:
    usage = message.usage_metadata or {}
    return cout_usd(nom_modele, usage.get("input_tokens", 0), 0, usage.get("output_tokens", 0))
