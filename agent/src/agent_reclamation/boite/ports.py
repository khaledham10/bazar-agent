"""Ce dont la boîte de réception a besoin : abonnement, fiches, back-office."""

from typing import Any, Protocol

from agent_reclamation.modeles.recu import Tire

JsonObject = dict[str, Any]


class Abonnement(Protocol):
    def tirer(self, max_messages: int) -> list[Tire]: ...

    def prolonger(self, ack_ids: list[str], secondes: int) -> None: ...

    def confirmer(self, ack_ids: list[str]) -> None: ...


class Fiches(Protocol):
    def analyses(self, commande: str) -> list[JsonObject]: ...

    def enregistrer(self, commande: str, fiche: JsonObject, analyses: list[JsonObject]) -> None: ...


class BackOffice(Protocol):
    def commande(self, numero: str) -> JsonObject | None:
        """La commande telle que l'API la renvoie, `None` si elle n'existe pas."""
        ...
