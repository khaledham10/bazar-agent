"""Après `rediger_fiche` : fiche rendue → `enregistrer`, outil demandé → `outils`."""

from agent_reclamation.graphe.noeuds.rediger_fiche import appel_fiche
from agent_reclamation.modeles.etat import Etat

DESTINATIONS = ["outils", "enregistrer"]


def apres_redaction(etat: Etat) -> str:
    return "enregistrer" if appel_fiche(etat["messages"][-1]) else "outils"
