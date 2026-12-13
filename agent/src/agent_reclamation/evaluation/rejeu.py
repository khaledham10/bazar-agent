"""Rejeu d'une réclamation du chat dans le même graphe, sans Pub/Sub ni vraies fiches."""

import time
from dataclasses import dataclass
from typing import Any

import httpx
from google.cloud import firestore

from agent_reclamation.boite.service import resumer_commande
from agent_reclamation.contexte import Contexte
from agent_reclamation.modeles import etat_initial

JsonObject = dict[str, Any]

CLAIMS = "claims"
MESSAGES = "messages"


class HistoriqueChat:
    """Lit `claims/{commande}/messages`, l'historique tenu par le chat (lecture seule)."""

    def __init__(self, client: firestore.Client) -> None:
        self._claims = client.collection(CLAIMS)

    def commandes(self) -> list[str]:
        return [document.id for document in self._claims.stream()]

    def paquet(self, commande: str) -> JsonObject:
        documents = self._claims.document(commande).collection(MESSAGES).stream()
        messages = [(d.id, d.to_dict() or {}) for d in documents]
        acceptes = [(i, m) for i, m in messages if m.get("is_accepted")]
        acceptes.sort(key=lambda item: item[1]["sent_at"])
        return {
            "commande": commande,
            "recus": [recu(message_id, message) for message_id, message in acceptes],
            "analyses_existantes": [],
        }


def recu(message_id: str, message: JsonObject) -> JsonObject:
    contenu = message["content"]
    media = None
    if message.get("gcs_uri"):
        media = {"gcs_uri": message["gcs_uri"], "mime_type": message["mime_type"]}
    return {
        "id": message_id,
        "type": contenu["type"],
        "envoye_a": message["sent_at"],
        "texte": contenu.get("text"),
        "vocal": bool(contenu.get("voice", False)),
        "media": media,
        "ack_ids": [],
    }


class BoiteRejeu:
    """Boîte de réception du rejeu : rien n'est lu, confirmé ni écrit ailleurs qu'en mémoire."""

    def __init__(self, client_http: httpx.Client, url_back_office: str) -> None:
        self._http = client_http
        self._url = url_back_office.rstrip("/")
        self.fiches: dict[str, JsonObject] = {}

    async def lire(self) -> list[JsonObject]:
        return []

    async def enregistrer_fiche(self, commande: str, fiche: JsonObject, _: list) -> None:
        self.fiches[commande] = fiche

    async def confirmer(self, ack_ids: list[str]) -> None:
        return None

    async def relacher(self, ack_ids: list[str]) -> None:
        return None

    async def lire_commande(self, numero: str) -> JsonObject:
        reponse = self._http.get(f"{self._url}/orders/{numero}")
        commande = None if reponse.status_code == httpx.codes.NOT_FOUND else reponse.json()
        if commande is not None:
            reponse.raise_for_status()
        return resumer_commande(numero, commande)


@dataclass(frozen=True)
class Execution:
    commande: str
    modele: str
    fiche: JsonObject | None
    cout_usd: float
    duree_secondes: float
    erreur: str | None = None

    def to_json(self) -> JsonObject:
        return vars(self)


async def rejouer(graphe, contexte: Contexte, paquet: JsonObject) -> Execution:
    modele = contexte.nom_modele
    debut = time.monotonic()
    try:
        fin = await graphe.ainvoke(etat_initial(paquet), context=contexte)
    except Exception as error:  # le rapport compte l'échec, le rejeu continue
        return Execution(
            paquet["commande"], modele, None, 0.0, time.monotonic() - debut, str(error)
        )
    fiche = fin["fiche"].model_dump(mode="json") if "fiche" in fin else None
    return Execution(paquet["commande"], modele, fiche, fin["cout_usd"], time.monotonic() - debut)
