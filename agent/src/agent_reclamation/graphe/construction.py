"""Plan du graphe d'une réclamation : seulement les nœuds et les arêtes.

    recevoir ─► router ─Send─► lire_texte (sans modèle) | analyser_audio | image | video | document
             (parallèle, reducer)
    ─► lire_commande ─► rediger_fiche (agent : outils puis fiche)
    ─► aiguiller (problème → traitement, sans modèle) ─► [payer] ─► enregistrer ─► confirmer

Rien n'est confirmé avant l'enregistrement : une panne laisse les messages à Pub/Sub.
"""

from typing import Any

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from agent_reclamation.contexte import Contexte
from agent_reclamation.graphe.aretes import router_analyses, vers_traitement
from agent_reclamation.graphe.noeuds.aiguiller import aiguiller
from agent_reclamation.graphe.noeuds.analyser import NOEUD_PAR_TYPE, analyser
from agent_reclamation.graphe.noeuds.confirmer import confirmer
from agent_reclamation.graphe.noeuds.enregistrer import enregistrer
from agent_reclamation.graphe.noeuds.lire_commande import lire_commande
from agent_reclamation.graphe.noeuds.payer import payer
from agent_reclamation.graphe.noeuds.recevoir import recevoir
from agent_reclamation.graphe.noeuds.rediger_fiche import rediger_fiche
from agent_reclamation.modeles.etat import Entree, Etat

type GrapheReclamation = CompiledStateGraph[Etat, Any, Entree, Etat]
"""Le contexte reste libre : `Contexte` en service, `ContexteStudio` dans LangGraph Studio."""


def construire_graphe(context_schema: type[Any] = Contexte) -> GrapheReclamation:
    graphe = StateGraph(Etat, context_schema=context_schema, input_schema=Entree)

    graphe.add_node("recevoir", recevoir)
    for noeud in NOEUD_PAR_TYPE.values():
        graphe.add_node(noeud, analyser)
    graphe.add_node("lire_commande", lire_commande)
    graphe.add_node("rediger_fiche", rediger_fiche)
    graphe.add_node("aiguiller", aiguiller)
    graphe.add_node("payer", payer)
    graphe.add_node("enregistrer", enregistrer)
    graphe.add_node("confirmer", confirmer)

    graphe.add_edge(START, "recevoir")
    graphe.add_conditional_edges(
        "recevoir", router_analyses.router_analyses, router_analyses.DESTINATIONS
    )
    for noeud in NOEUD_PAR_TYPE.values():
        graphe.add_edge(noeud, "lire_commande")
    graphe.add_edge("lire_commande", "rediger_fiche")
    graphe.add_edge("rediger_fiche", "aiguiller")
    graphe.add_conditional_edges(
        "aiguiller", vers_traitement.vers_traitement, vers_traitement.DESTINATIONS
    )
    graphe.add_edge("payer", "enregistrer")
    graphe.add_edge("enregistrer", "confirmer")
    graphe.add_edge("confirmer", END)
    return graphe.compile()
