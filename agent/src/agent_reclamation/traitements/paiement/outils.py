"""Outils de l'agent paiement. Le modèle ne donne qu'un motif, une raison ou une question :
la commande, le montant et la date des règles viennent du code (RG-P3).

Les outils sont créés pour une réclamation : ils connaissent sa commande sans que le modèle
puisse en citer une autre. Ce qui attend un conseiller est noté dans `demandes`.
"""

from datetime import date
from typing import Annotated

from langchain_core.tools import BaseTool, tool
from pydantic import Field

from agent_reclamation.traitements.paiement.actions import rembourser_ecart
from agent_reclamation.traitements.paiement.modeles import (
    AnnulationImpossible,
    AucunEcart,
    AValider,
    Decision,
    Demande,
    TypeDemande,
)
from agent_reclamation.traitements.paiement.ports import ActionRefusee, ActionsCommande, Politique
from agent_reclamation.traitements.paiement.regles import PLAFOND_AUTONOMIE, verifier_annulation
from agent_reclamation.typage import JsonObject

PASSAGES_PAR_RECHERCHE = 5

MotifRemboursement = Annotated[
    str,
    Field(
        description="Pourquoi tu rembourses, en une phrase en français, pour l'historique du "
        "back-office. Ex. : « Trop-perçu signalé par le client »."
    ),
]
MotifAnnulation = Annotated[
    str,
    Field(
        description="Pourquoi le client annule, en une phrase en français, pour l'historique du "
        "back-office. Ex. : « Le client ne veut plus de la commande »."
    ),
]
Raison = Annotated[
    str,
    Field(
        description="Ce que le conseiller doit décider et pourquoi, en français. Ex. : « Le "
        "client demande un geste commercial pour un retard ; hors politique »."
    ),
]
Question = Annotated[
    str,
    Field(
        description="La règle cherchée, formulée comme une question en français. Ex. : « Sous "
        "quel délai un trop-perçu est-il remboursé ? »"
    ),
]


def creer_outils(
    numero: str,
    date_commande: date,
    back_office: ActionsCommande,
    politique: Politique,
    demandes: list[Demande],
) -> list[BaseTool]:
    @tool("rembourser_ecart")
    def rembourser(motif: MotifRemboursement) -> str:
        """Rembourse ce que le client a payé en trop sur cette commande : payé moins facturé
        moins déjà remboursé, calculé par le système. Tu ne choisis pas le montant."""
        try:
            decision = rembourser_ecart(back_office, numero, motif)
        except ActionRefusee as refus:
            return f"Refusé : {refus}"
        if isinstance(decision, AValider):
            demandes.append(Demande(TypeDemande.REMBOURSEMENT, numero, motif, decision.montant))
        return decrire_remboursement(decision)

    @tool("annuler_commande")
    def annuler(motif: MotifAnnulation) -> str:
        """Annule cette commande et rembourse tout ce que le client a payé. Impossible si elle
        est déjà expédiée."""
        verdict = verifier_annulation(back_office.commande(numero))
        if isinstance(verdict, AnnulationImpossible):
            return f"Annulation impossible : {verdict.raison}"
        try:
            back_office.annuler(numero, motif)
        except ActionRefusee as refus:
            return f"Refusé : {refus}"
        return f"Commande annulée ; {verdict.montant_rembourse:.2f} € remboursés."

    @tool("transmettre_a_un_conseiller")
    def transmettre(raison: Raison) -> str:
        """Transmet la réclamation à un conseiller : cas douteux, hors politique, geste
        commercial, avoir."""
        demandes.append(Demande(TypeDemande.TRANSMISSION, numero, raison))
        return "Réclamation transmise à un conseiller."

    @tool("chercher_politique")
    async def chercher(question: Question) -> list[JsonObject]:
        """Cherche dans la politique de Bazar Atlas les règles en vigueur pour cette commande.
        Ne cite jamais au client un passage de visibilité « interne »."""
        passages = await politique.chercher(question, date_commande, PASSAGES_PAR_RECHERCHE)
        return [p.model_dump(mode="json") for p in passages]

    return [rembourser, annuler, transmettre, chercher]


def decrire_remboursement(decision: Decision) -> str:
    if isinstance(decision, AucunEcart):
        return f"Rien remboursé : le client n'a rien payé en trop (écart {decision.ecart:.2f} €)."
    if isinstance(decision, AValider):
        return (
            f"Écart de {decision.montant:.2f} €, au-dessus du plafond de {PLAFOND_AUTONOMIE} € : "
            "rien n'est remboursé, un conseiller doit valider."
        )
    return f"Remboursé : {decision.montant:.2f} €."
