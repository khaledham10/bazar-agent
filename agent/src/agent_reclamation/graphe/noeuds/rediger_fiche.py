"""Nœud `rediger_fiche` : le modèle lit toutes les analyses et rend la fiche, ou demande un outil.

Le modèle est obligé d'appeler un outil (`tool_choice="any"`) : `lire_commande`,
`reanalyser_media`, ou `FicheModele`, qui termine la boucle.
"""

import json
import logging
from datetime import UTC, datetime

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, SystemMessage
from langgraph.runtime import Runtime

from agent_reclamation import journal
from agent_reclamation.consignes.contexte import CONTEXTE
from agent_reclamation.consignes.fiche import FICHE
from agent_reclamation.contexte import Contexte
from agent_reclamation.llm.cout import cout_usd
from agent_reclamation.modeles.analyse import Analyse
from agent_reclamation.modeles.etat import Etat
from agent_reclamation.modeles.fiche import FicheModele
from agent_reclamation.outils.catalogue import OUTILS
from agent_reclamation.typage import JsonObject

logger = logging.getLogger(__name__)

FICHE_OUTIL = FicheModele.__name__


class RedactionImpossibleError(RuntimeError):
    """Le modèle n'a pas rendu de fiche dans le nombre de tours permis."""


async def rediger_fiche(etat: Etat, runtime: Runtime[Contexte]) -> JsonObject:
    contexte = runtime.context
    tours = etat.get("tours", 0)
    if tours >= contexte.max_tours:
        raise RedactionImpossibleError(f"pas de fiche après {tours} tours")
    modele = contexte.modele_chat.bind_tools([*OUTILS, FicheModele], tool_choice="any")
    debut = [] if etat["messages"] else ouverture(etat)
    reponse = await modele.ainvoke([*etat["messages"], *debut])
    appels = [appel["name"] for appel in getattr(reponse, "tool_calls", [])]
    journal.info(logger, "modèle interrogé", tour=tours + 1, appels=appels)
    return {
        "messages": [*debut, reponse],
        "tours": tours + 1,
        "cout_usd": cout_message(reponse, contexte.nom_modele),
    }


def appel_fiche(message: AnyMessage) -> JsonObject | None:
    """Arguments de `FicheModele` si le modèle a rendu la fiche, sinon rien."""
    if not isinstance(message, AIMessage):
        return None
    return next((c["args"] for c in message.tool_calls if c["name"] == FICHE_OUTIL), None)


def ouverture(etat: Etat) -> list[AnyMessage]:
    return [
        SystemMessage(f"{CONTEXTE}\n\n{FICHE}"),
        HumanMessage(json.dumps(dossier(etat), ensure_ascii=False, indent=1)),
    ]


def dossier(etat: Etat) -> JsonObject:
    """Ce que le modèle lit : la commande et toutes les analyses, dans l'ordre d'envoi."""
    reclamation = etat["reclamation"]
    analyses = sorted(
        [*reclamation.analyses_existantes, *etat["analyses"]], key=lambda a: a.envoye_a
    )
    info = etat.get("commande_info")
    return {
        "commande": reclamation.commande,
        "back_office": info.model_dump(mode="json") if info else None,
        "messages": [pour_lecture(analyse) for analyse in analyses],
    }


def pour_lecture(analyse: Analyse) -> JsonObject:
    """Une analyse sans ce qui ne sert pas au modèle (coût, lien du média), date lisible."""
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
    return {"envoye_le": envoye, **champs}


def cout_message(message: AnyMessage, nom_modele: str) -> float:
    usage = getattr(message, "usage_metadata", None) or {}
    return cout_usd(nom_modele, usage.get("input_tokens", 0), 0, usage.get("output_tokens", 0))
