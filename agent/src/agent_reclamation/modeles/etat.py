"""États : celui du graphe (une réclamation, de ses messages à sa fiche) et celui de l'agent
qui rédige la fiche."""

import operator
from typing import Annotated, NotRequired, TypedDict

from langchain.agents import AgentState
from pydantic import BaseModel

from agent_reclamation.modeles.analyse import Analyse
from agent_reclamation.modeles.commande import CommandeInfo
from agent_reclamation.modeles.fiche import Fiche, FicheModele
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
    commande_info: NotRequired[CommandeInfo]
    fiche_redigee: NotRequired[FicheModele]
    """Ce que l'agent a rédigé ; `enregistrer` le complète avec le back-office."""
    traitement: NotRequired[Traitement]
    """Choisi par `aiguiller` à partir du problème de la fiche rédigée."""
    fiche: NotRequired[Fiche]


class EtatRedaction(AgentState):
    """État de l'agent qui rédige la fiche : `messages` (l'échange avec le modèle) et
    `structured_response` (la fiche) viennent de `AgentState` ; le reste sert aux outils."""

    reclamation: Reclamation
    analyses: list[Analyse]
    cout_usd: Annotated[float, operator.add]
    jetons: Annotated[int, operator.add]
