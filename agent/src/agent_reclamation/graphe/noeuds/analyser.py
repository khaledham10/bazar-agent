"""Nœuds `analyser_<type>` : une analyse Gemini par nouveau média, lancés en parallèle.
Un message écrit n'est pas analysé (`lire_texte`) : son texte est rangé tel quel, l'agent qui
rédige la fiche le lit directement ; une reformulation pourrait en perdre une partie."""

import logging
from typing import TypedDict

from langgraph.runtime import Runtime

from agent_reclamation import journal
from agent_reclamation.contexte import Contexte
from agent_reclamation.modeles.analyse import Analyse
from agent_reclamation.modeles.reclamation import Message
from agent_reclamation.modeles.valeurs import TypeMessage
from agent_reclamation.typage import JsonObject

logger = logging.getLogger(__name__)

NOEUD_PAR_TYPE = {
    TypeMessage.TEXTE: "lire_texte",
    TypeMessage.AUDIO: "analyser_audio",
    TypeMessage.IMAGE: "analyser_image",
    TypeMessage.VIDEO: "analyser_video",
    TypeMessage.DOCUMENT: "analyser_document",
}


class AAnalyser(TypedDict):
    """Ce que le router envoie (`Send`) à un nœud d'analyse : un message, pas l'état complet."""

    message: Message


def texte_lu(message: Message) -> Analyse:
    """Un message écrit rangé comme une analyse, sans appel au modèle : `compris` est le texte."""
    return Analyse(
        lisible=True,
        langue=None,
        compris=message.texte or "",
        message_id=message.id,
        type=message.type,
        envoye_a=message.envoye_a,
        modele="aucun",
    )


async def analyser(entree: AAnalyser, runtime: Runtime[Contexte]) -> JsonObject:
    message = entree["message"]
    if message.type == TypeMessage.TEXTE:
        return {"analyses": [texte_lu(message)]}
    resultat = await runtime.context.analyseur.analyser(message)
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
