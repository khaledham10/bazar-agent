"""État du graphe : une réclamation, de ses messages jusqu'à sa fiche."""

import operator
from typing import Annotated, NotRequired

from langgraph.graph import MessagesState
from pydantic import BaseModel

from agent_reclamation.modeles.analyse import Analyse
from agent_reclamation.modeles.commande import CommandeInfo
from agent_reclamation.modeles.fiche import Fiche
from agent_reclamation.modeles.reclamation import Reclamation


class Entree(BaseModel):
    """Ce que le graphe reçoit : une réclamation. Le reste de l'état démarre vide."""

    reclamation: Reclamation


class Etat(MessagesState):
    """`messages` (hérité de `MessagesState`, reducer `add_messages`) : l'échange avec le modèle
    qui rédige la fiche (consigne, dossier, appels d'outils, résultats). Rien à voir avec les
    messages du client, qui sont dans `reclamation.messages`."""

    reclamation: Reclamation
    analyses: Annotated[list[Analyse], operator.add]
    """Analyses de ce passage ; les nœuds d'analyse parallèles y ajoutent chacun la leur."""
    cout_usd: Annotated[float, operator.add]
    commande_info: NotRequired[CommandeInfo]
    tours: NotRequired[int]
    fiche: NotRequired[Fiche]
