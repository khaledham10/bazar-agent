"""Actions de l'agent paiement : relire la commande juste avant d'agir, appliquer la règle,
puis agir dans le back-office. Le code choisit la commande et le montant, jamais le modèle
(RG-P1 à RG-P3)."""

from agent_reclamation.modeles.commande import COMMANDE_INTROUVABLE
from agent_reclamation.traitements.paiement.modeles import (
    Decision,
    Demande,
    EcartChange,
    Rembourse,
)
from agent_reclamation.traitements.paiement.ports import ActionRefusee, ActionsCommande
from agent_reclamation.traitements.paiement.regles import calculer_ecart, decider_remboursement


def rembourser_ecart(back_office: ActionsCommande, numero: str, motif: str) -> Decision:
    """Rembourse l'écart s'il est sous le plafond ; au-delà, rien n'est remboursé."""
    commande = back_office.commande(numero)
    if commande is None:
        raise ActionRefusee(COMMANDE_INTROUVABLE)
    decision = decider_remboursement(calculer_ecart(commande))
    if isinstance(decision, Rembourse):
        back_office.rembourser(numero, decision.montant, motif)
    return decision


def rembourser_valide(back_office: ActionsCommande, demande: Demande) -> Rembourse | EcartChange:
    """Rembourse ce qu'un conseiller a validé, seulement si l'écart n'a pas changé depuis."""
    commande = back_office.commande(demande.numero_commande)
    if commande is None:
        raise ActionRefusee(COMMANDE_INTROUVABLE)
    ecart = calculer_ecart(commande)
    if ecart != demande.montant:
        return EcartChange(ecart)
    back_office.rembourser(demande.numero_commande, ecart, demande.motif)
    return Rembourse(ecart)
