"""Nœud `rediger_fiche` : le modèle lit toutes les analyses et rend la fiche, ou demande un outil.

Le modèle est obligé d'appeler un outil (`tool_choice="any"`) : `lire_commande`,
`reanalyser_media`, ou `FicheModele`, qui termine la boucle.
"""

import json
import logging
from datetime import UTC, datetime
from typing import Any

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, SystemMessage
from langgraph.runtime import Runtime

from agent_reclamation import consignes, journal
from agent_reclamation.contexte import Contexte
from agent_reclamation.gemini.cout import cout_usd
from agent_reclamation.modeles import Etat, FicheModele
from agent_reclamation.outils import OUTILS

logger = logging.getLogger(__name__)

JsonObject = dict[str, Any]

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
        SystemMessage(f"{consignes.CONTEXTE}\n\n{consignes.FICHE}"),
        HumanMessage(json.dumps(dossier(etat), ensure_ascii=False, indent=1)),
    ]


def dossier(etat: Etat) -> JsonObject:
    """Ce que le modèle lit : la commande et toutes les analyses, dans l'ordre d'envoi."""
    paquet = etat["paquet"]
    analyses = [*paquet["analyses_existantes"], *(a.model_dump() for a in etat["analyses"])]
    analyses.sort(key=lambda analyse: analyse["envoye_a"])
    return {
        "commande": paquet["commande"],
        "back_office": etat.get("commande_info"),
        "messages": [pour_lecture(analyse) for analyse in analyses],
    }


def pour_lecture(analyse: JsonObject) -> JsonObject:
    envoye = datetime.fromtimestamp(analyse["envoye_a"] / 1000, UTC).isoformat(timespec="minutes")
    champs = (
        "message_id",
        "type",
        "lisible",
        "langue",
        "emotion",
        "compris",
        "transcription",
        "description",
    )
    return {"envoye_le": envoye, **{champ: analyse.get(champ) for champ in champs}}


def cout_message(message: AnyMessage, nom_modele: str) -> float:
    usage = getattr(message, "usage_metadata", None) or {}
    return cout_usd(nom_modele, usage.get("input_tokens", 0), 0, usage.get("output_tokens", 0))
