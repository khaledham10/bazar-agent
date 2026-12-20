"""Écart de paiement : ce que le client a payé en trop, d'après le back-office (RG-P1)."""

from decimal import Decimal

from agent_reclamation.modeles.commande import Commande


def calculer_ecart(commande: Commande) -> Decimal:
    """Négatif si le client a été remboursé au-delà de ce qu'il a payé en trop."""
    return commande.paid_total - commande.invoice.total - commande.refunded_total
