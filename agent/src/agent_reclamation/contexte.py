"""Contexte d'exécution du graphe (`context_schema` LangGraph) : les dépendances des nœuds et
des outils, données à chaque `ainvoke(..., context=...)` et lues par `runtime.context`."""

from dataclasses import dataclass

from langchain_core.language_models import BaseChatModel

from agent_reclamation.ports import Analyseur, Reclamations


@dataclass(frozen=True)
class Contexte:
    reclamations: Reclamations
    analyseur: Analyseur
    modele_chat: BaseChatModel
    nom_modele: str
    max_tours: int = 3
