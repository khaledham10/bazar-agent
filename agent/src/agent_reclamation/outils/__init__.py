"""Outils de l'agent qui rédige la fiche : il les appelle seulement si le contenu l'exige.

Ils lisent leurs dépendances dans le contexte du graphe (`get_runtime`), comme les nœuds.
"""

from agent_reclamation.outils.lire_commande import lire_commande
from agent_reclamation.outils.reanalyser_media import reanalyser_media

OUTILS = [lire_commande, reanalyser_media]

__all__ = ["OUTILS", "lire_commande", "reanalyser_media"]
