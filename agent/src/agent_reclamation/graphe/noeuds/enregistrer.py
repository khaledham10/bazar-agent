"""Nœud `enregistrer` : fiche finale (rédigée + back-office) et analyses écrites dans Firestore."""

import logging
from typing import Any

from langgraph.runtime import Runtime

from agent_reclamation import journal
from agent_reclamation.contexte import Contexte
from agent_reclamation.graphe.noeuds.rediger_fiche import appel_fiche
from agent_reclamation.modeles import Etat, Fiche, FicheModele

logger = logging.getLogger(__name__)

JsonObject = dict[str, Any]

COMMANDE_INTROUVABLE = "Commande introuvable dans le back-office."


async def enregistrer(etat: Etat, runtime: Runtime[Contexte]) -> JsonObject:
    fiche = fiche_finale(etat, runtime.context.nom_modele)
    analyses = [analyse.model_dump(mode="json") for analyse in etat["analyses"]]
    commande = etat["paquet"]["commande"]
    await runtime.context.boite.enregistrer_fiche(commande, fiche.model_dump(mode="json"), analyses)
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
    redigee = FicheModele.model_validate(appel_fiche(etat["messages"][-1]))
    info = etat.get("commande_info") or {}
    manques = list(redigee.manques)
    if not info.get("trouvee") and COMMANDE_INTROUVABLE not in manques:
        manques.append(COMMANDE_INTROUVABLE)
    paquet = etat["paquet"]
    return Fiche(
        **redigee.model_dump(exclude={"manques"}),
        manques=manques,
        commande=paquet["commande"],
        client=info.get("client"),
        statut_commande=info.get("statut"),
        nb_messages=len(paquet["analyses_existantes"]) + len(etat["analyses"]),
        modele=nom_modele,
    )
