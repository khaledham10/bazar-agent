"""Contexte d'exécution du graphe (`context_schema` LangGraph) : les dépendances des nœuds et
des outils, données à chaque `ainvoke(..., context=...)` et lues par `runtime.context`."""

from dataclasses import dataclass

from langchain_core.language_models import BaseChatModel

from agent_reclamation.modeles.version import Version
from agent_reclamation.ports import Analyseur, Reclamations
from agent_reclamation.traitements.paiement.graphe import ServicePaiement


@dataclass(frozen=True)
class Contexte:
    reclamations: Reclamations
    analyseur: Analyseur
    modele_chat: BaseChatModel
    version: Version
    max_tours: int = 3
    paiement: ServicePaiement | None = None
    """Vide dans l'éval et dans Studio : l'agent paiement agit sur le vrai back-office."""
