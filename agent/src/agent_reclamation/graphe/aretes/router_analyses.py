"""Départ du graphe : un `Send` par nouveau message vers le nœud d'analyse de son type."""

from typing import Any

from langgraph.types import Send

from agent_reclamation.graphe.noeuds.analyser import NOEUD_PAR_DEFAUT, NOEUD_PAR_TYPE
from agent_reclamation.modeles import Etat

JsonObject = dict[str, Any]

SANS_NOUVEAU_MESSAGE = "confirmer"
DESTINATIONS = [*NOEUD_PAR_TYPE.values(), SANS_NOUVEAU_MESSAGE]


def router_analyses(etat: Etat) -> list[Send] | str:
    nouveaux = nouveaux_recus(etat["paquet"])
    if not nouveaux:
        return SANS_NOUVEAU_MESSAGE
    return [Send(NOEUD_PAR_TYPE.get(r["type"], NOEUD_PAR_DEFAUT), {"recu": r}) for r in nouveaux]


def nouveaux_recus(paquet: JsonObject) -> list[JsonObject]:
    """Messages jamais analysés : un message republié n'est ni réanalysé ni recompté."""
    deja = {analyse["message_id"] for analyse in paquet["analyses_existantes"]}
    return [recu for recu in paquet["recus"] if recu["id"] not in deja]
