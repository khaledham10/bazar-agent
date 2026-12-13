"""Adaptateurs GCP et HTTP des ports de la boîte de réception."""

from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
from google.cloud import firestore, pubsub_v1

from agent_reclamation.modeles.recu import Tire

JsonObject = dict[str, Any]

FICHES = "fiches"
ANALYSES = "analyses"
CONSERVATION = timedelta(days=365)
PULL_TIMEOUT_SECONDES = 10


class PubSubAbonnement:
    def __init__(self, client: pubsub_v1.SubscriberClient, chemin: str) -> None:
        self._client = client
        self._chemin = chemin

    def tirer(self, max_messages: int) -> list[Tire]:
        reponse = self._client.pull(
            request={"subscription": self._chemin, "max_messages": max_messages},
            timeout=PULL_TIMEOUT_SECONDES,
        )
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


class FirestoreFiches:
    """`fiches/{commande}` et `fiches/{commande}/analyses/{message}`, supprimés 1 an après."""

    def __init__(self, client: firestore.Client) -> None:
        self._client = client
        self._fiches = client.collection(FICHES)

    def analyses(self, commande: str) -> list[JsonObject]:
        documents = self._fiches.document(commande).collection(ANALYSES).stream()
        return [_sans_dates(document.to_dict() or {}) for document in documents]

    def enregistrer(self, commande: str, fiche: JsonObject, analyses: list[JsonObject]) -> None:
        maintenant = datetime.now(UTC)
        dates = {"mise_a_jour": maintenant, "expire_at": maintenant + CONSERVATION}
        batch = self._client.batch()
        document = self._fiches.document(commande)
        batch.set(document, {**fiche, **dates})
        for analyse in analyses:
            reference = document.collection(ANALYSES).document(analyse["message_id"])
            batch.set(reference, {**analyse, **dates})
        batch.commit()


def _sans_dates(document: JsonObject) -> JsonObject:
    """Les dates Firestore ne passent pas en JSON ; l'agent n'en a pas besoin."""
    return {k: v for k, v in document.items() if k not in ("mise_a_jour", "expire_at")}


class HttpBackOffice:
    def __init__(self, client: httpx.Client, url: str) -> None:
        self._client = client
        self._url = url

    def commande(self, numero: str) -> JsonObject | None:
        reponse = self._client.get(f"{self._url}/orders/{numero}")
        if reponse.status_code == httpx.codes.NOT_FOUND:
            return None
        reponse.raise_for_status()
        return reponse.json()
