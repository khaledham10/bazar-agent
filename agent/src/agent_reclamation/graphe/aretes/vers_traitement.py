"""Après `aiguiller` : la suite de chaque traitement. Tous mènent à `enregistrer` tant que leur
sous-graphe d'enquête n'existe pas."""

from agent_reclamation.modeles.etat import Etat
from agent_reclamation.modeles.valeurs import Traitement

SUITE_PAR_TRAITEMENT: dict[Traitement, str] = {
    traitement: "enregistrer" for traitement in Traitement
}
DESTINATIONS = sorted(set(SUITE_PAR_TRAITEMENT.values()))


def vers_traitement(etat: Etat) -> str:
    return SUITE_PAR_TRAITEMENT[etat["traitement"]]
