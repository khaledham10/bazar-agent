"""Nœuds `analyser_<type>` : une analyse Gemini par nouveau message, lancés en parallèle."""

import logging
from typing import Any

from langgraph.runtime import Runtime

from agent_reclamation import journal
from agent_reclamation.contexte import Contexte

logger = logging.getLogger(__name__)

JsonObject = dict[str, Any]

NOEUD_PAR_TYPE = {
    "text": "analyser_texte",
    "audio": "analyser_audio",
    "image": "analyser_image",
    "video": "analyser_video",
    "document": "analyser_document",
}
NOEUD_PAR_DEFAUT = NOEUD_PAR_TYPE["document"]


async def analyser(entree: JsonObject, runtime: Runtime[Contexte]) -> JsonObject:
    """`entree` vient du `Send` du router : `{"recu": message}`, pas l'état complet."""
    resultat = await runtime.context.analyseur.analyser(entree["recu"])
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
    return {"analyses": [resultat.analyse], "cout_usd": resultat.cout_usd}
