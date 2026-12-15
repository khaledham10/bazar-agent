"""Nœuds `analyser_<type>` : une analyse Gemini par nouveau message, lancés en parallèle."""

import logging
from typing import TypedDict

from langgraph.runtime import Runtime

from agent_reclamation import journal
from agent_reclamation.contexte import Contexte
from agent_reclamation.modeles.reclamation import Message
from agent_reclamation.modeles.valeurs import TypeMessage
from agent_reclamation.typage import JsonObject

logger = logging.getLogger(__name__)

NOEUD_PAR_TYPE = {
    TypeMessage.TEXTE: "analyser_texte",
    TypeMessage.AUDIO: "analyser_audio",
    TypeMessage.IMAGE: "analyser_image",
    TypeMessage.VIDEO: "analyser_video",
    TypeMessage.DOCUMENT: "analyser_document",
}


class AAnalyser(TypedDict):
    """Ce que le router envoie (`Send`) à un nœud d'analyse : un message, pas l'état complet."""

    message: Message


async def analyser(entree: AAnalyser, runtime: Runtime[Contexte]) -> JsonObject:
    resultat = await runtime.context.analyseur.analyser(entree["message"])
    lu = resultat.analyse
    journal.info(
        logger,
        "message analysé",
        message_id=lu.message_id,
        type=lu.type,
        lisible=lu.lisible,
        langue=lu.langue,
        emotion=lu.emotion,
        cout_usd=round(resultat.cout_usd, 5),
    )
    return {"analyses": [lu], "cout_usd": resultat.cout_usd, "jetons": resultat.jetons}
