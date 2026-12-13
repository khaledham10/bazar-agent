"""Ce dont `ReclamationsGcp` a besoin : abonnement, fiches, back-office (doublés dans les tests)."""

from typing import Protocol

from agent_reclamation.acces.pubsub import Tire
from agent_reclamation.modeles.analyse import Analyse
from agent_reclamation.modeles.commande import CommandeInfo
from agent_reclamation.modeles.fiche import Fiche


class Abonnement(Protocol):
    def tirer(self, max_messages: int) -> list[Tire]: ...

    def prolonger(self, ack_ids: list[str], secondes: int) -> None: ...

    def confirmer(self, ack_ids: list[str]) -> None: ...


class Fiches(Protocol):
    def analyses(self, commande: str) -> list[Analyse]: ...

    def enregistrer(self, commande: str, fiche: Fiche, analyses: list[Analyse]) -> None: ...


class BackOffice(Protocol):
    def commande(self, numero: str) -> CommandeInfo: ...
