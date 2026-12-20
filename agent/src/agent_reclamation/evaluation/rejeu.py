"""Rejeu d'une réclamation du chat dans le même graphe, sans Pub/Sub ni vraies fiches."""

import time
from dataclasses import dataclass

import httpx
from google.cloud import firestore

from agent_reclamation.acces.back_office import BackOfficeHttp
from agent_reclamation.contexte import Contexte
from agent_reclamation.graphe.construction import GrapheReclamation
from agent_reclamation.modeles.commande import Commande
from agent_reclamation.modeles.dossier import Dossier
from agent_reclamation.modeles.etat import Entree
from agent_reclamation.modeles.reclamation import Media, Message, Reclamation
from agent_reclamation.typage import JsonObject

CLAIMS = "claims"
MESSAGES = "messages"


class HistoriqueChat:
    """Lit `claims/{commande}/messages`, l'historique tenu par le chat (lecture seule)."""

    def __init__(self, client: firestore.Client) -> None:
        self._claims = client.collection(CLAIMS)

    def commandes(self) -> list[str]:
        return [document.id for document in self._claims.stream()]

    def reclamation(self, commande: str) -> Reclamation:
        documents = self._claims.document(commande).collection(MESSAGES).stream()
        messages = [(d.id, d.to_dict() or {}) for d in documents]
        acceptes = [message_du_chat(i, m) for i, m in messages if m.get("is_accepted")]
        return Reclamation(
            numero_commande=commande, messages=sorted(acceptes, key=lambda m: m.envoye_a)
        )


def message_du_chat(message_id: str, document: JsonObject) -> Message:
    contenu = document["content"]
    media = None
    if document.get("gcs_uri"):
        media = Media(gcs_uri=document["gcs_uri"], mime_type=document["mime_type"])
    return Message(
        id=message_id,
        type=contenu["type"],
        envoye_a=document["sent_at"],
        texte=contenu.get("text"),
        vocal=bool(contenu.get("voice", False)),
        media=media,
    )


class ReclamationsRejeu:
    """Rien n'est lu, confirmé ni écrit ailleurs qu'en mémoire ; le back-office est lu (HTTP)."""

    def __init__(self, client_http: httpx.Client, url_back_office: str) -> None:
        self._back_office = BackOfficeHttp(client_http, url_back_office)
        self.dossiers: dict[str, Dossier] = {}

    async def en_attente(self) -> list[Reclamation]:
        return []

    async def enregistrer(self, dossier: Dossier) -> None:
        self.dossiers[dossier.numero_commande] = dossier

    async def confirmer(self, ack_ids: list[str]) -> None:
        return None

    async def commande(self, numero: str) -> Commande | None:
        return self._back_office.commande(numero)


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


async def rejouer(
    graphe: GrapheReclamation, contexte: Contexte, reclamation: Reclamation
) -> Execution:
    modele = contexte.version.modele
    debut = time.monotonic()
    try:
        fin = await graphe.ainvoke(Entree(reclamation=reclamation), context=contexte)
    except Exception as error:  # le rapport compte l'échec, le rejeu continue
        duree = time.monotonic() - debut
        return Execution(reclamation.numero_commande, modele, None, 0.0, duree, str(error))
    fiche = fiche_a_mesurer(fin["dossier"]) if "dossier" in fin else None
    duree = time.monotonic() - debut
    return Execution(reclamation.numero_commande, modele, fiche, fin["cout_usd"], duree)


def fiche_a_mesurer(dossier: Dossier) -> JsonObject:
    """La fiche et le client trouvé : ce que le corrigé compare."""
    return {**dossier.fiche.model_dump(mode="json"), "client": dossier.client}
