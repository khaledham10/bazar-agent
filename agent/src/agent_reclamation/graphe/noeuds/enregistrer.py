"""Nœud `enregistrer` : fiche finale (rédigée + back-office) et analyses écrites dans Firestore."""

import logging

from langgraph.runtime import Runtime

from agent_reclamation import journal
from agent_reclamation.contexte import Contexte
from agent_reclamation.modeles.etat import Etat
from agent_reclamation.modeles.fiche import Fiche
from agent_reclamation.modeles.version import Version
from agent_reclamation.typage import JsonObject

logger = logging.getLogger(__name__)

COMMANDE_INTROUVABLE = "Commande introuvable dans le back-office."


async def enregistrer(etat: Etat, runtime: Runtime[Contexte]) -> JsonObject:
    fiche = fiche_finale(etat, runtime.context.version)
    await runtime.context.reclamations.enregistrer(fiche)
    journal.info(
        logger,
        "fiche enregistrée",
        probleme=fiche.probleme,
        demande=fiche.demande,
        emotion=fiche.emotion,
        urgence=fiche.urgence,
        traitement=fiche.traitement,
    )
    return {"fiche": fiche}


def fiche_finale(etat: Etat, version: Version) -> Fiche:
    redigee = etat["fiche_redigee"]
    reclamation = etat["reclamation"]
    info = etat.get("commande_info")
    trouvee = info is not None and info.trouvee
    incoherences = [i for i in redigee.incoherences if i != COMMANDE_INTROUVABLE]
    if not trouvee:
        incoherences.append(COMMANDE_INTROUVABLE)
    analyses = sorted(
        [*reclamation.analyses_existantes, *etat["analyses"]], key=lambda a: a.envoye_a
    )
    return Fiche(
        **redigee.model_dump(exclude={"incoherences"}),
        incoherences=incoherences,
        commande=reclamation.commande,
        client=info.client if info else None,
        statut_commande=info.statut if info else None,
        nb_messages=len(analyses),
        traitement=etat["traitement"],
        version=version,
        analyses=analyses,
    )
