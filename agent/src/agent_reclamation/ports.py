"""Ce dont le graphe a besoin, sans dire comment (GCP, Gemini, mémoire pour les tests)."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Protocol

from agent_reclamation.modeles.analyse import Analyse
from agent_reclamation.modeles.commande import Action, Commande
from agent_reclamation.modeles.dossier import Dossier
from agent_reclamation.modeles.politique import PassagePolitique
from agent_reclamation.modeles.reclamation import Message, Reclamation


class Reclamations(Protocol):
    async def en_attente(self) -> list[Reclamation]:
        """Le prochain lot ; vide quand la file l'est."""
        ...

    async def enregistrer(self, dossier: Dossier) -> None: ...

    async def confirmer(self, ack_ids: list[str]) -> None: ...

    async def commande(self, numero: str) -> Commande | None: ...


@dataclass(frozen=True)
class AnalyseCoutee:
    analyse: Analyse
    cout_usd: float
    jetons: int = 0
    """Jetons consommés (entrée + sortie + réflexion)."""


class Analyseur(Protocol):
    async def analyser(self, message: Message, question: str | None = None) -> AnalyseCoutee:
        """Analyse d'un message ; `question` oriente une ré-analyse."""
        ...


class ActionRefusee(Exception):
    """Le back-office refuse l'action pour une règle métier (ex. commande déjà expédiée) :
    le message dit pourquoi, il peut être rendu au modèle."""


class ActionsCommande(Protocol):
    """Ce dont l'agent paiement a besoin : relire la commande et agir dessus."""

    def commande(self, numero: str) -> Commande | None: ...

    def rembourser(self, numero: str, montant: Decimal, motif: str) -> Action: ...

    def annuler(self, numero: str, motif: str) -> Action: ...


class Politique(Protocol):
    def chercher(self, question: str, date_commande: date, k: int) -> list[PassagePolitique]:
        """Les passages en vigueur à la date de la commande, le meilleur d'abord."""
        ...
