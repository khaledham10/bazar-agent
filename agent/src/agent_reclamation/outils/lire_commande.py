"""Outil `lire_commande` : une AUTRE commande citée par le client."""

from typing import Any

from langchain_core.tools import tool
from langgraph.runtime import get_runtime

from agent_reclamation.contexte import Contexte

JsonObject = dict[str, Any]


@tool
async def lire_commande(numero: str) -> JsonObject:
    """Client, statut et livraisons d'une AUTRE commande citée (BA-AAAA-NNNNNN)."""
    return await get_runtime(Contexte).context.boite.lire_commande(numero)
