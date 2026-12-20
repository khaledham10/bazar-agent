"""États : celui du graphe (une réclamation, de ses messages à son dossier) et celui de l'agent
qui rédige la fiche."""

import operator
from typing import Annotated, NotRequired, TypedDict

from langchain.agents import AgentState
from pydantic import BaseModel

from agent_reclamation.modeles.analyse import Analyse
from agent_reclamation.modeles.commande import Commande
from agent_reclamation.modeles.dossier import Dossier
from agent_reclamation.modeles.fiche import Fiche
from agent_reclamation.modeles.reclamation import Reclamation
from agent_reclamation.modeles.valeurs import Traitement


class Entree(BaseModel):
    """Ce que le graphe reçoit : une réclamation. Le reste de l'état démarre vide."""

    reclamation: Reclamation


class Etat(TypedDict):
    reclamation: Reclamation
    analyses: Annotated[list[Analyse], operator.add]
    """Analyses de ce passage ; les nœuds d'analyse parallèles y ajoutent chacun la leur."""
    cout_usd: Annotated[float, operator.add]
    jetons: Annotated[int, operator.add]
    """Jetons consommés par tous les appels au modèle de la réclamation."""
    commande: NotRequired[Commande | None]
    """`None` si le back-office ne la connaît pas."""
    fiche: NotRequired[Fiche]
    """Ce que le modèle a compris de la réclamation."""
    traitement: NotRequired[Traitement]
    """Choisi par `aiguiller` à partir du problème de la fiche."""
    dossier: NotRequired[Dossier]
    """Ce qui a été enregistré."""


class EtatRedaction(AgentState):
    """État de l'agent qui rédige la fiche : `messages` (l'échange avec le modèle) et
    `structured_response` (la fiche) viennent de `AgentState` ; le reste sert aux outils."""

    reclamation: Reclamation
    analyses: list[Analyse]
    cout_usd: Annotated[float, operator.add]
    jetons: Annotated[int, operator.add]
