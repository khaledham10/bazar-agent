"""Départ du graphe : un `Send` par nouveau message vers le nœud d'analyse de son type."""

from langgraph.types import Send

from agent_reclamation.graphe.noeuds.analyser import NOEUD_PAR_TYPE
from agent_reclamation.modeles.etat import Etat

SANS_NOUVEAU_MESSAGE = "confirmer"
DESTINATIONS = [*NOEUD_PAR_TYPE.values(), SANS_NOUVEAU_MESSAGE]


def router_analyses(etat: Etat) -> list[Send] | str:
    nouveaux = etat["reclamation"].nouveaux_messages()
    if not nouveaux:
        return SANS_NOUVEAU_MESSAGE
    return [Send(NOEUD_PAR_TYPE[message.type], {"message": message}) for message in nouveaux]
