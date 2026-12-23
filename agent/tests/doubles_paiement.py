"""Doublures de l'agent paiement : back-office et politique simulés, commandes payées."""

from datetime import date, datetime
from decimal import Decimal

from langchain_core.messages import AIMessage

from agent_reclamation.modeles.commande import Action, Commande
from agent_reclamation.modeles.politique import PassagePolitique
from agent_reclamation.traitements.paiement.agent import MoyensPaiement
from agent_reclamation.traitements.paiement.ports import ActionRefusee

from doubles_agent import modele
from doubles_commande import reponse_api

NUMERO = "BA-2026-000002"
DATE_COMMANDE = date(2026, 6, 4)
PASSAGE = PassagePolitique(
    identifiant="PAI-6@cgv-paiement-v1",
    contexte="CGV > Paiement",
    texte="Un trop-perçu est remboursé sous 5 jours.",
    chemin="cgv/paiement.md",
    page=None,
    visibilite="publique",
    priorite=1,
    valide_du=date(2026, 1, 1),
    valide_au=None,
    score=0.9,
)


class BackOfficeSimule:
    def __init__(self, commande: Commande, refus: str | None = None) -> None:
        self._commande = commande
        self._refus = refus
        self.remboursements: list[Decimal] = []
        self.annulations: list[str] = []

    def commande(self, numero: str) -> Commande | None:
        return self._commande

    def rembourser(self, numero: str, montant: Decimal, motif: str) -> Action:
        if self._refus:
            raise ActionRefusee(self._refus)
        self.remboursements.append(montant)
        deja = self._commande.refunded_total + montant
        self._commande = self._commande.model_copy(update={"refunded_total": deja})
        return Action(type="refund", reason=motif, amount=montant, created_at=datetime(2026, 6, 9))

    def annuler(self, numero: str, motif: str) -> Action:
        if self._refus:
            raise ActionRefusee(self._refus)
        self.annulations.append(numero)
        return Action(
            type="cancellation", reason=motif, amount=None, created_at=datetime(2026, 6, 9)
        )


class PolitiqueSimulee:
    def __init__(self) -> None:
        self.recherches: list[tuple[str, date, int]] = []

    async def chercher(self, question: str, date_commande: date, k: int) -> list[PassagePolitique]:
        self.recherches.append((question, date_commande, k))
        return [PASSAGE]


def commande(
    paye: float, facture: float, statut: str = "delivered", rembourse: float = 0
) -> Commande:
    return Commande.model_validate(reponse_api(paye, facture, rembourse) | {"status": statut})


def moyens(bo: BackOfficeSimule, *reponses: AIMessage, max_tours: int = 5) -> MoyensPaiement:
    """Le faux modèle rejoue `reponses` dans l'ordre."""
    return MoyensPaiement(
        modele=modele(*reponses),
        nom_modele="gemini-2.5-flash",
        back_office=bo,
        politique=PolitiqueSimulee(),
        max_tours=max_tours,
    )
