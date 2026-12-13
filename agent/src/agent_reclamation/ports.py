"""Ce dont le graphe a besoin, sans dire comment (GCP, Gemini, mémoire pour les tests)."""

from dataclasses import dataclass
from typing import Any, Protocol

from agent_reclamation.modeles import Analyse

JsonObject = dict[str, Any]


class BoiteReception(Protocol):
    async def lire(self) -> list[JsonObject]:
        """Paquets : commande, recus, analyses_existantes."""
        ...

    async def enregistrer_fiche(
        self, commande: str, fiche: JsonObject, analyses: list[JsonObject]
    ) -> None: ...

    async def confirmer(self, ack_ids: list[str]) -> None: ...

    async def relacher(self, ack_ids: list[str]) -> None: ...

    async def lire_commande(self, numero: str) -> JsonObject: ...


@dataclass(frozen=True)
class AnalyseCoutee:
    analyse: Analyse
    cout_usd: float


class Analyseur(Protocol):
    async def analyser(self, recu: JsonObject, question: str | None = None) -> AnalyseCoutee:
        """Analyse d'un message reçu ; `question` oriente une ré-analyse."""
        ...
