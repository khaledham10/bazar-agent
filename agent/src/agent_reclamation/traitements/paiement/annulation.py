"""Annulation : seulement une commande payée mais pas encore expédiée ; l'agent la fait seul
(RG-P4). Le back-office rembourse alors tout ce qui reste payé."""

from dataclasses import dataclass
from decimal import Decimal

from agent_reclamation.modeles.commande import COMMANDE_INTROUVABLE, Commande, StatutCommande


@dataclass(frozen=True)
class AnnulationPossible:
    montant_rembourse: Decimal


@dataclass(frozen=True)
class AnnulationImpossible:
    raison: str


type Verdict = AnnulationPossible | AnnulationImpossible


def verifier_annulation(commande: Commande | None) -> Verdict:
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
