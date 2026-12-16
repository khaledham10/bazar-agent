"""Doublures en mémoire des ports de `ReclamationsGcp` (abonnement, fiches, back-office)."""

import json
from typing import Any

from agent_reclamation.acces.pubsub import Tire
from agent_reclamation.modeles.analyse import Analyse
from agent_reclamation.modeles.commande import CommandeInfo
from agent_reclamation.modeles.fiche import Fiche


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


class FichesEnMemoire:
    def __init__(self) -> None:
        self.fiches: dict[str, Fiche] = {}

    def analyses(self, commande: str) -> list[Analyse]:
        fiche = self.fiches.get(commande)
        return list(fiche.analyses) if fiche else []

    def enregistrer(self, fiche: Fiche) -> None:
        self.fiches[fiche.commande] = fiche


class BackOfficeEnMemoire:
    def __init__(self, commandes: dict[str, CommandeInfo] | None = None) -> None:
        self._commandes = commandes or {}

    def commande(self, numero: str) -> CommandeInfo:
        return self._commandes.get(numero) or CommandeInfo.introuvable(numero)


COMMANDE_MUNOZ = {
    "number": "BA-2026-000003",
    "status": "delivered",
    "placed_at": "2026-06-04T07:37:17",
    "customer": {
        "id": 625,
        "first_name": "Alex",
        "last_name": "Munoz",
        "email": "x@y.fr",
        "phone": "0600000000",
        "address": "1 rue des Lilas",
        "postal_code": "75001",
        "city": "Paris",
    },
    "lines": [{"product_name": "Babouches", "quantity": 2}],
    "payments": [{"method": "card", "status": "succeeded", "amount": 387.98}],
    "shipments": [
        {
            "status": "delivered",
            "carrier": "GLS",
            "expected_at": "2026-06-10",
            "delivered_at": "2026-06-10",
        }
    ],
}
