"""Graphe chargé par LangGraph Studio (`uv run langgraph dev`), en mode rejeu.

Vrai Gemini, mais réclamations du rejeu : rien n'est lu ni confirmé dans Pub/Sub, aucune
fiche n'est écrite. Studio ne sait passer qu'un contexte JSON : `ContexteStudio` fabrique
lui-même ses dépendances.
Entrée : `{"reclamation": …}`, par exemple `eval/exemples/reclamation-autre-commande.json`.
"""

import httpx
from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel, ConfigDict, PrivateAttr

from agent_reclamation.config import Reglages
from agent_reclamation.contexte import Contexte
from agent_reclamation.evaluation.cli import BACK_OFFICE
from agent_reclamation.evaluation.rejeu import ReclamationsRejeu
from agent_reclamation.graphe.construction import construire_graphe
from agent_reclamation.llm import clients
from agent_reclamation.modeles.version import Version
from agent_reclamation.ports import Analyseur, Reclamations

_reglages = Reglages.depuis_environnement()


class ContexteStudio(BaseModel):
    """Contexte vu par Studio : un objet JSON vide (ce qu'il y ajoute, `thread_id`…, est ignoré),
    qui fabrique les vraies dépendances et les expose comme `Contexte`."""

    model_config = ConfigDict(extra="ignore")
    _contexte: Contexte = PrivateAttr(default_factory=lambda: contexte_rejeu())

    @property
    def reclamations(self) -> Reclamations:
        return self._contexte.reclamations

    @property
    def analyseur(self) -> Analyseur:
        return self._contexte.analyseur

    @property
    def modele_chat(self) -> BaseChatModel:
        return self._contexte.modele_chat

    @property
    def version(self) -> Version:
        return self._contexte.version

    @property
    def max_tours(self) -> int:
        return self._contexte.max_tours

    @property
    def paiement(self) -> None:
        """Pas d'agent paiement dans Studio : il agirait sur le vrai back-office."""
        return None


def contexte_rejeu() -> Contexte:
    return Contexte(
        reclamations=ReclamationsRejeu(httpx.Client(timeout=10), BACK_OFFICE),
        analyseur=clients.analyseur(_reglages, _reglages.modele),
        modele_chat=clients.modele_chat(_reglages, _reglages.modele),
        version=_reglages.version,
        max_tours=_reglages.max_tours,
    )


reclamation = construire_graphe(context_schema=ContexteStudio)
