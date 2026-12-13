"""Nœud `recevoir` : valide l'entrée et la type. Studio et l'API envoient du JSON, que LangGraph
ne convertit pas en `Reclamation` tout seul."""

from agent_reclamation.modeles.etat import Etat
from agent_reclamation.modeles.reclamation import Reclamation
from agent_reclamation.typage import JsonObject


def recevoir(etat: Etat) -> JsonObject:
    return {"reclamation": Reclamation.model_validate(etat["reclamation"])}
