"""Ce dont `ReclamationsGcp` a besoin (doublé dans les tests)."""

from typing import Protocol

from agent_reclamation.acces.pubsub import Tire
from agent_reclamation.modeles.analyse import Analyse
from agent_reclamation.modeles.commande import Commande
from agent_reclamation.modeles.dossier import Dossier


class Abonnement(Protocol):
    def tirer(self, max_messages: int) -> list[Tire]: ...

    def prolonger(self, ack_ids: list[str], secondes: int) -> None: ...

    def confirmer(self, ack_ids: list[str]) -> None: ...


class Dossiers(Protocol):
    def analyses(self, numero_commande: str) -> list[Analyse]: ...

    def enregistrer(self, dossier: Dossier) -> None: ...


class BackOffice(Protocol):
    def commande(self, numero: str) -> Commande | None: ...
