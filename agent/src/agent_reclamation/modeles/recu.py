"""Messages reçus de Pub/Sub, au format publié par le webhook, regroupés par réclamation."""

import json
import logging
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger(__name__)

JsonObject = dict[str, Any]


@dataclass(frozen=True)
class Tire:
    """Un message tiré de l'abonnement, pas encore confirmé."""

    ack_id: str
    data: bytes


@dataclass
class Recu:
    id: str
    commande: str
    envoye_a: int
    type: str
    texte: str | None
    vocal: bool
    media: JsonObject | None
    ack_ids: list[str] = field(default_factory=list)

    def to_json(self) -> JsonObject:
        return {
            "id": self.id,
            "envoye_a": self.envoye_a,
            "type": self.type,
            "texte": self.texte,
            "vocal": self.vocal,
            "media": self.media,
            "ack_ids": self.ack_ids,
        }


class MessageIllisibleError(ValueError):
    """Le contenu Pub/Sub ne respecte pas le contrat du webhook."""


def lire_recu(tire: Tire) -> Recu:
    try:
        contenu = json.loads(tire.data)
        message = contenu["message"]
        return Recu(
            id=message["id"],
            commande=message["order_id"],
            envoye_a=int(message["sent_at"]),
            type=message["type"],
            texte=message.get("text"),
            vocal=bool(message.get("voice", False)),
            media=contenu.get("media"),
            ack_ids=[tire.ack_id],
        )
    except (ValueError, KeyError, TypeError) as error:
        raise MessageIllisibleError(str(error)) from error


def regrouper(recus: list[Recu]) -> dict[str, list[Recu]]:
    """Un paquet par commande, trié par date d'envoi ; un message republié y figure une fois."""
    paquets: dict[str, dict[str, Recu]] = {}
    for recu in recus:
        du_paquet = paquets.setdefault(recu.commande, {})
        deja_vu = du_paquet.get(recu.id)
        if deja_vu:
            deja_vu.ack_ids.extend(recu.ack_ids)
        else:
            du_paquet[recu.id] = recu
    return {
        commande: sorted(par_id.values(), key=lambda recu: recu.envoye_a)
        for commande, par_id in paquets.items()
    }
