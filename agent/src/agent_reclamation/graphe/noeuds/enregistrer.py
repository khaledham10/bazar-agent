"""Nœud `enregistrer` : fiche finale (rédigée + back-office) et analyses écrites dans Firestore."""

import logging

from langgraph.runtime import Runtime

from agent_reclamation import journal
from agent_reclamation.contexte import Contexte
from agent_reclamation.modeles.etat import Etat
from agent_reclamation.modeles.fiche import Fiche, Manque
from agent_reclamation.modeles.valeurs import TypeManque
from agent_reclamation.typage import JsonObject

logger = logging.getLogger(__name__)

COMMANDE_INTROUVABLE = Manque(
    type=TypeManque.COMMANDE_INTROUVABLE, detail="Commande introuvable dans le back-office."
)


async def enregistrer(etat: Etat, runtime: Runtime[Contexte]) -> JsonObject:
    fiche = fiche_finale(etat, runtime.context.nom_modele)
    await runtime.context.reclamations.enregistrer(fiche.commande, fiche, etat["analyses"])
    journal.info(
        logger,
        "fiche enregistrée",
        probleme=fiche.probleme,
        demande=fiche.demande,
        emotion=fiche.emotion,
        urgence=fiche.urgence,
    )
    return {"fiche": fiche}


def fiche_finale(etat: Etat, nom_modele: str) -> Fiche:
    redigee = etat["fiche_redigee"]
    reclamation = etat["reclamation"]
    info = etat.get("commande_info")
    trouvee = info is not None and info.trouvee
    manques = [m for m in redigee.manques if m.type != TypeManque.COMMANDE_INTROUVABLE]
    if not trouvee:
        manques.append(COMMANDE_INTROUVABLE)
    return Fiche(
        **redigee.model_dump(exclude={"manques"}),
        manques=manques,
        commande=reclamation.commande,
        client=info.client if info else None,
        statut_commande=info.statut if info else None,
        nb_messages=len(reclamation.analyses_existantes) + len(etat["analyses"]),
        modele=nom_modele,
    )
