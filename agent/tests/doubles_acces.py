"""Doublures en mémoire des ports de `ReclamationsGcp` (abonnement, dossiers, back-office)."""

import json
from typing import Any

from agent_reclamation.acces.pubsub import Tire
from agent_reclamation.modeles.analyse import Analyse
from agent_reclamation.modeles.commande import Commande
from agent_reclamation.modeles.dossier import Dossier


def message_pubsub(
    message_id: str, commande: str, envoye_a: int, type_: str = "text", **extra: Any
) -> bytes:
    message = {"id": message_id, "order_id": commande, "sent_at": envoye_a, "type": type_}
    media = extra.pop("media", None)
    message.update(extra)
    return json.dumps({"message": message, "media": media}).encode()


class AbonnementEnMemoire:
    def __init__(self, tires: list[Tire]) -> None:
        self.en_attente = list(tires)
        self.delais: dict[str, int] = {}
        self.confirmes: list[str] = []

    def tirer(self, max_messages: int) -> list[Tire]:
        tires, self.en_attente = self.en_attente[:max_messages], self.en_attente[max_messages:]
        return tires

    def prolonger(self, ack_ids: list[str], secondes: int) -> None:
        self.delais.update(dict.fromkeys(ack_ids, secondes))

    def confirmer(self, ack_ids: list[str]) -> None:
        self.confirmes.extend(ack_ids)


class DossiersEnMemoire:
    def __init__(self) -> None:
        self.dossiers: dict[str, Dossier] = {}

    def analyses(self, numero_commande: str) -> list[Analyse]:
        dossier = self.dossiers.get(numero_commande)
        return list(dossier.analyses) if dossier else []

    def enregistrer(self, dossier: Dossier) -> None:
        self.dossiers[dossier.numero_commande] = dossier


class BackOfficeEnMemoire:
    def __init__(self, commandes: dict[str, Commande] | None = None) -> None:
        self._commandes = commandes or {}

    def commande(self, numero: str) -> Commande | None:
        return self._commandes.get(numero)
