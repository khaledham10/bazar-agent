"""Ce dont l'agent paiement a besoin, sans dire comment (HTTP, MCP, mémoire pour les tests)."""

from datetime import date
from decimal import Decimal
from typing import Protocol

from agent_reclamation.modeles.commande import Action, Commande
from agent_reclamation.modeles.politique import PassagePolitique


class ActionRefusee(Exception):
    """Le back-office refuse l'action pour une règle métier (ex. commande déjà expédiée) :
    le message dit pourquoi, il peut être rendu au modèle."""


class ActionsCommande(Protocol):
    """Ce dont l'agent paiement a besoin : relire la commande et agir dessus."""

    def commande(self, numero: str) -> Commande | None: ...

    def rembourser(self, numero: str, montant: Decimal, motif: str) -> Action: ...

    def annuler(self, numero: str, motif: str) -> Action: ...


class Politique(Protocol):
    async def chercher(self, question: str, date_commande: date, k: int) -> list[PassagePolitique]:
        """Les passages en vigueur à la date de la commande, le meilleur d'abord."""
        ...
