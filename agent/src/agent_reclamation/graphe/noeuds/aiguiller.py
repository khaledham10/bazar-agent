"""Nœud `aiguiller` : choisit le traitement de la réclamation à partir du problème de la fiche.
Une table du code, sans modèle ni outil (moindre privilège)."""

from agent_reclamation.modeles.etat import Etat
from agent_reclamation.modeles.valeurs import Probleme, Traitement
from agent_reclamation.typage import JsonObject

TRAITEMENT_PAR_PROBLEME: dict[Probleme, Traitement] = {
    Probleme.RETARD: Traitement.LIVRAISON,
    Probleme.COLIS_PERDU: Traitement.LIVRAISON,
    Probleme.LIVRE_NON_RECU: Traitement.LIVRAISON,
    Probleme.OU_EST_MA_COMMANDE: Traitement.LIVRAISON,
    Probleme.PRODUIT_ABIME: Traitement.PRODUIT,
    Probleme.DOUBLE_PRELEVEMENT: Traitement.PAIEMENT,
    Probleme.MONTANT_INCORRECT: Traitement.PAIEMENT,
    Probleme.REMBOURSEMENT_EN_ATTENTE: Traitement.PAIEMENT,
    Probleme.PAIEMENT_NON_DEBITE: Traitement.PAIEMENT,
    Probleme.AUTRE: Traitement.HUMAIN,
}


def aiguiller(etat: Etat) -> JsonObject:
    return {"traitement": TRAITEMENT_PAR_PROBLEME[etat["fiche_redigee"].probleme]}
