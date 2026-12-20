"""Nœud `enregistrer` : le dossier (fiche, back-office, analyses) est écrit dans Firestore."""

import logging

from langgraph.runtime import Runtime

from agent_reclamation import journal
from agent_reclamation.contexte import Contexte
from agent_reclamation.modeles.commande import COMMANDE_INTROUVABLE, Commande
from agent_reclamation.modeles.dossier import Dossier
from agent_reclamation.modeles.etat import Etat
from agent_reclamation.modeles.fiche import Fiche
from agent_reclamation.modeles.version import Version
from agent_reclamation.typage import JsonObject

logger = logging.getLogger(__name__)


async def enregistrer(etat: Etat, runtime: Runtime[Contexte]) -> JsonObject:
    dossier = constituer_dossier(etat, runtime.context.version)
    await runtime.context.reclamations.enregistrer(dossier)
    journal.info(
        logger,
        "dossier enregistré",
        probleme=dossier.fiche.probleme,
        demande=dossier.fiche.demande,
        emotion=dossier.fiche.emotion,
        urgence=dossier.fiche.urgence,
        traitement=dossier.traitement,
    )
    return {"dossier": dossier}


def constituer_dossier(etat: Etat, version: Version) -> Dossier:
    reclamation = etat["reclamation"]
    commande = etat.get("commande")
    return Dossier(
        numero_commande=reclamation.numero_commande,
        client=commande.customer.nom_complet if commande else None,
        statut_commande=commande.status if commande else None,
        fiche=corriger_commande_introuvable(etat["fiche"], commande),
        traitement=etat["traitement"],
        version=version,
        analyses=sorted(
            [*reclamation.analyses_existantes, *etat["analyses"]], key=lambda a: a.envoye_a
        ),
    )


def corriger_commande_introuvable(fiche: Fiche, commande: Commande | None) -> Fiche:
    """Le code, pas le modèle, dit si la commande est introuvable."""
    incoherences = [i for i in fiche.incoherences if i != COMMANDE_INTROUVABLE]
    if commande is None:
        incoherences.append(COMMANDE_INTROUVABLE)
    return fiche.model_copy(update={"incoherences": incoherences})
