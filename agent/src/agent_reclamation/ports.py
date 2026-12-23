"""Ce dont le graphe a besoin, sans dire comment (GCP, Gemini, mémoire pour les tests)."""

from dataclasses import dataclass
from typing import Protocol

from agent_reclamation.modeles.analyse import Analyse
from agent_reclamation.modeles.commande import Commande
from agent_reclamation.modeles.dossier import Dossier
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
