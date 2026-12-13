"""Outil `reanalyser_media` : regarder de nouveau un média qui semble contredire le client."""

from typing import Annotated, Any

from langchain_core.messages import ToolMessage
from langchain_core.tools import InjectedToolCallId, tool
from langgraph.prebuilt import InjectedState
from langgraph.runtime import get_runtime
from langgraph.types import Command

from agent_reclamation.contexte import Contexte

JsonObject = dict[str, Any]


@tool
async def reanalyser_media(
    message_id: str,
    question: str,
    etat: Annotated[dict, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> Command:
    """Regarde de nouveau un média (photo, vidéo, vocal, document) pour répondre à une question
    précise, par exemple quand il semble contredire ce que dit le client."""
    recu = recu_du_media(etat, message_id)
    if recu is None:
        reponse, cout = f"Aucun média pour le message {message_id}.", 0.0
    else:
        resultat = await get_runtime(Contexte).context.analyseur.analyser(recu, question)
        lu = resultat.analyse
        reponse, cout = " ".join(filter(None, [lu.compris, lu.description])), resultat.cout_usd
    message = ToolMessage(reponse, tool_call_id=tool_call_id)
    return Command(update={"messages": [message], "cout_usd": cout})


def recu_du_media(etat: dict, message_id: str) -> JsonObject | None:
    """Reconstitue le message d'un média déjà analysé, ancien ou nouveau."""
    anciennes = etat["paquet"]["analyses_existantes"]
    nouvelles = [analyse.model_dump() for analyse in etat.get("analyses", [])]
    for analyse in [*anciennes, *nouvelles]:
        if analyse["message_id"] == message_id and analyse.get("gcs_uri"):
            return {
                "id": message_id,
                "type": analyse["type"],
                "envoye_a": analyse["envoye_a"],
                "media": {"gcs_uri": analyse["gcs_uri"], "mime_type": analyse["mime_type"]},
            }
    return None
