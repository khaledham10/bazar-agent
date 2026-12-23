"""Règles de l'agent paiement : des fonctions pures, qui ne lisent ni n'écrivent rien
(RG-P1, RG-P2, RG-P4)."""

from decimal import Decimal

from agent_reclamation.modeles.commande import COMMANDE_INTROUVABLE, Commande, StatutCommande
from agent_reclamation.traitements.paiement.modeles import (
    AnnulationImpossible,
    AnnulationPossible,
    AucunEcart,
    AValider,
    Decision,
    Rembourse,
    Verdict,
)

PLAFOND_AUTONOMIE = Decimal("50.00")
"""Au-delà, un conseiller valide (REM-7 de la politique interne)."""


def calculer_ecart(commande: Commande) -> Decimal:
    """Payé moins facturé moins déjà remboursé ; négatif si le client a été remboursé au-delà."""
    return commande.paid_total - commande.invoice.total - commande.refunded_total


def decider_remboursement(ecart: Decimal) -> Decision:
    if ecart <= 0:
        return AucunEcart(ecart)
    if ecart > PLAFOND_AUTONOMIE:
        return AValider(ecart)
    return Rembourse(ecart)


def verifier_annulation(commande: Commande | None) -> Verdict:
    """Seule une commande payée mais pas encore expédiée s'annule ; l'agent le fait seul."""
    if commande is None:
        return AnnulationImpossible(COMMANDE_INTROUVABLE)
    if commande.status == StatutCommande.CANCELLED:
        return AnnulationImpossible("La commande est déjà annulée.")
    if commande.status != StatutCommande.PAID:
        return AnnulationImpossible(
            f"La commande est déjà expédiée (statut {commande.status}) : un retour est possible,"
            " pas une annulation."
        )
    return AnnulationPossible(commande.paid_total - commande.refunded_total)
