"""Ce que l'agent paiement ne peut pas faire seul : une demande attend un conseiller (RG-P11)."""

from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum


class TypeDemande(StrEnum):
    REMBOURSEMENT = "remboursement"
    """Écart au-dessus du plafond d'autonomie."""
    TRANSMISSION = "transmission"
    """Cas douteux ou hors politique (RG-P10)."""


@dataclass(frozen=True)
class Demande:
    type: TypeDemande
    numero_commande: str
    motif: str
    montant: Decimal | None = None
