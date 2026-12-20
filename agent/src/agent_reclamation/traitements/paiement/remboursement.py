"""Remboursement de l'écart : le code choisit la commande et le montant, jamais le modèle
(RG-P1 à RG-P3). Au-delà du plafond, rien n'est remboursé : un conseiller devra valider."""

from dataclasses import dataclass
from decimal import Decimal

from agent_reclamation.modeles.commande import COMMANDE_INTROUVABLE
from agent_reclamation.ports import ActionRefusee, ActionsCommande
from agent_reclamation.traitements.paiement.ecart import calculer_ecart

PLAFOND_AUTONOMIE = Decimal("50.00")
"""Au-delà, un conseiller valide (REM-7 de la politique interne)."""


@dataclass(frozen=True)
class Rembourse:
    montant: Decimal


@dataclass(frozen=True)
class AValider:
    """Écart au-dessus du plafond : rien n'est remboursé tant qu'un conseiller n'a pas validé."""

    montant: Decimal


@dataclass(frozen=True)
class AucunEcart:
    ecart: Decimal
    """Nul ou négatif : le client n'a rien payé en trop."""


type Decision = Rembourse | AValider | AucunEcart


def decider_remboursement(ecart: Decimal) -> Decision:
    if ecart <= 0:
        return AucunEcart(ecart)
    if ecart > PLAFOND_AUTONOMIE:
        return AValider(ecart)
    return Rembourse(ecart)


def rembourser_ecart(back_office: ActionsCommande, numero: str, motif: str) -> Decision:
    """Relit la commande juste avant d'agir, puis rembourse l'écart s'il est sous le plafond."""
    commande = back_office.commande(numero)
    if commande is None:
        raise ActionRefusee(COMMANDE_INTROUVABLE)
    decision = decider_remboursement(calculer_ecart(commande))
    if isinstance(decision, Rembourse):
        back_office.rembourser(numero, decision.montant, motif)
    return decision
