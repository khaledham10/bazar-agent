"""État du graphe : une réclamation, de ses messages reçus jusqu'à sa fiche."""

import operator
from typing import Annotated, Any, NotRequired, TypedDict

from langgraph.graph import MessagesState

from agent_reclamation.modeles.analyse import Analyse
from agent_reclamation.modeles.fiche import Fiche

JsonObject = dict[str, Any]


class Entree(TypedDict):
    """Ce que le graphe reçoit : le paquet d'une réclamation. Le reste de l'état démarre vide."""

    paquet: JsonObject


class Etat(MessagesState):
    """`messages` (hérité de `MessagesState`, reducer `add_messages`) : l'échange avec le modèle
    qui rédige la fiche (consigne, dossier, appels d'outils, résultats)."""

    paquet: JsonObject
    """Commande, messages reçus (`recus`) et analyses déjà enregistrées."""
    analyses: Annotated[list[Analyse], operator.add]
    """Analyses de ce passage ; les nœuds d'analyse parallèles y ajoutent chacun la leur."""
    cout_usd: Annotated[float, operator.add]
    commande_info: NotRequired[JsonObject]
    """Client et statut de la commande, lus dans le back-office."""
    tours: NotRequired[int]
    fiche: NotRequired[Fiche]


def etat_initial(paquet: JsonObject) -> Entree:
    """Entrée du graphe : le paquet d'une réclamation."""
    return {"paquet": paquet}
