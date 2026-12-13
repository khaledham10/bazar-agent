"""Pub/Sub : messages du chat sur l'abonnement `sub_chat`, au format publié par le webhook."""

import json
from dataclasses import dataclass

from google.api_core.exceptions import DeadlineExceeded
from google.cloud import pubsub_v1
from pydantic import ValidationError

from agent_reclamation.modeles.reclamation import Media, Message

PULL_TIMEOUT_SECONDES = 10


@dataclass(frozen=True)
class Tire:
    """Un message tiré de l'abonnement, pas encore confirmé."""

    ack_id: str
    data: bytes


class MessageIllisibleError(ValueError):
    """Le contenu Pub/Sub ne respecte pas le contrat du webhook."""


class PubSubAbonnement:
    def __init__(self, client: pubsub_v1.SubscriberClient, chemin: str) -> None:
        self._client = client
        self._chemin = chemin

    def tirer(self, max_messages: int) -> list[Tire]:
        """Vide si aucun message n'arrive dans le délai."""
        try:
            reponse = self._client.pull(
                request={"subscription": self._chemin, "max_messages": max_messages},
                timeout=PULL_TIMEOUT_SECONDES,
            )
        except DeadlineExceeded:
            return []
        return [Tire(r.ack_id, r.message.data) for r in reponse.received_messages]

    def prolonger(self, ack_ids: list[str], secondes: int) -> None:
        if ack_ids:
            self._client.modify_ack_deadline(
                request={
                    "subscription": self._chemin,
                    "ack_ids": ack_ids,
                    "ack_deadline_seconds": secondes,
                }
            )

    def confirmer(self, ack_ids: list[str]) -> None:
        if ack_ids:
            self._client.acknowledge(request={"subscription": self._chemin, "ack_ids": ack_ids})


def lire_message(tire: Tire) -> tuple[str, Message]:
    """N° de commande et message du client, lus dans le contrat du webhook."""
    try:
        contenu = json.loads(tire.data)
        brut = contenu["message"]
        media = contenu.get("media")
        message = Message(
            id=brut["id"],
            type=brut["type"],
            envoye_a=int(brut["sent_at"]),
            texte=brut.get("text"),
            vocal=bool(brut.get("voice", False)),
            media=Media.model_validate(media) if media else None,
            ack_ids=[tire.ack_id],
        )
        return brut["order_id"], message
    except (ValueError, KeyError, TypeError, ValidationError) as error:
        raise MessageIllisibleError(str(error)) from error
