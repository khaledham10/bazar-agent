"""Outil `lire_commande` : une AUTRE commande citée par le client."""

from langchain_core.tools import tool
from langgraph.runtime import get_runtime

from agent_reclamation.contexte import Contexte
from agent_reclamation.modeles.commande import COMMANDE_INTROUVABLE
from agent_reclamation.typage import JsonObject


@tool
async def lire_commande(numero: str) -> JsonObject | str:
    """Toute une AUTRE commande citée (BA-AAAA-NNNNNN) : client, lignes, paiements, livraisons…"""
    commande = await get_runtime(Contexte).context.reclamations.commande(numero)
    return commande.model_dump(mode="json") if commande else COMMANDE_INTROUVABLE
