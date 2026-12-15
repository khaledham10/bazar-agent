"""Outil `reanalyser_media` : regarder de nouveau un média qui semble contredire le client."""

from typing import Annotated

from langchain_core.messages import ToolMessage
from langchain_core.tools import InjectedToolCallId, tool
from langgraph.prebuilt import InjectedState
from langgraph.runtime import get_runtime
from langgraph.types import Command

from agent_reclamation.contexte import Contexte
from agent_reclamation.modeles.etat import EtatRedaction
from agent_reclamation.modeles.reclamation import Media, Message


@tool
async def reanalyser_media(
    message_id: str,
    question: str,
    etat: Annotated[EtatRedaction, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> Command:
    """Regarde de nouveau un média (photo, vidéo, vocal, document) pour répondre à une question
    précise, par exemple quand il semble contredire ce que dit le client."""
    message = message_du_media(etat, message_id)
    if message is None:
        reponse, cout, jetons = f"Aucun média pour le message {message_id}.", 0.0, 0
    else:
        resultat = await get_runtime(Contexte).context.analyseur.analyser(message, question)
        lu = resultat.analyse
        reponse = " ".join(filter(None, [lu.compris, lu.description]))
        cout, jetons = resultat.cout_usd, resultat.jetons
    retour = ToolMessage(reponse, tool_call_id=tool_call_id)
    return Command(update={"messages": [retour], "cout_usd": cout, "jetons": jetons})


def message_du_media(etat: EtatRedaction, message_id: str) -> Message | None:
    """Retrouve le média d'un message, de ce passage ou d'un passage précédent."""
    reclamation = etat["reclamation"]
    for message in reclamation.messages:
        if message.id == message_id and message.media:
            return message
    for analyse in [*reclamation.analyses_existantes, *etat["analyses"]]:
        if analyse.message_id == message_id and analyse.gcs_uri and analyse.mime_type:
            return Message(
                id=message_id,
                type=analyse.type,
                envoye_a=analyse.envoye_a,
                media=Media(gcs_uri=analyse.gcs_uri, mime_type=analyse.mime_type),
            )
    return None
