"""Doublures : boîte de réception, analyseur et modèle de chat simulés."""

from collections.abc import Iterator
from typing import Any

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from agent_reclamation.modeles import Analyse, AnalyseModele, Langue
from agent_reclamation.ports import AnalyseCoutee

JsonObject = dict[str, Any]

COMMANDE = "BA-2026-000003"

FICHE_ABIME = {
    "langue_dominante": "darija",
    "probleme": "produit_abime",
    "demande": "remboursement",
    "emotion": "en_colere",
    "urgence": "haute",
    "raison_urgence": "Produit cassé et client en colère.",
    "resume_fr": "Le client a reçu un produit cassé et demande un remboursement.",
    "resume_darija": "الكليان وصلو المنتوج مهرس وبغا يرجعو ليه فلوسو.",
    "preuves": [{"message_id": "photo", "apport": "Écran fissuré visible."}],
    "autre_commande": None,
    "manques": [],
}


def recu(message_id: str, type_: str, envoye_a: int, ack_id: str | None = None) -> JsonObject:
    media = None
    if type_ != "text":
        media = {"gcs_uri": f"gs://medias/{COMMANDE}/{message_id}", "mime_type": f"{type_}/x"}
    return {
        "id": message_id,
        "type": type_,
        "envoye_a": envoye_a,
        "texte": None,
        "vocal": type_ == "audio",
        "media": media,
        "ack_ids": [ack_id or f"ack-{message_id}"],
    }


def paquet(recus: list[JsonObject], analyses_existantes: list[JsonObject] | None = None):
    return {
        "commande": COMMANDE,
        "recus": recus,
        "analyses_existantes": analyses_existantes or [],
    }


def appel_fiche(fiche: JsonObject | None = None, call_id: str = "f1") -> AIMessage:
    return AIMessage(
        "",
        tool_calls=[{"name": "FicheModele", "args": fiche or FICHE_ABIME, "id": call_id}],
        usage_metadata={"input_tokens": 1000, "output_tokens": 200, "total_tokens": 1200},
    )


def appel_outil(nom: str, args: JsonObject, call_id: str = "o1") -> AIMessage:
    return AIMessage("", tool_calls=[{"name": nom, "args": args, "id": call_id}])


class ModeleSimule(GenericFakeChatModel):
    """Rejoue des réponses écrites d'avance ; ignore les outils liés."""

    def bind_tools(self, tools, **kwargs):
        return self


def modele(*reponses: AIMessage) -> ModeleSimule:
    iterateur: Iterator[AIMessage] = iter(reponses)
    return ModeleSimule(messages=iterateur)


class BoiteEnMemoire:
    def __init__(self, paquets: list[JsonObject], commandes: dict[str, JsonObject] | None = None):
        self.paquets = paquets
        self.commandes = (
            commandes
            if commandes is not None
            else {
                COMMANDE: {
                    "numero": COMMANDE,
                    "trouvee": True,
                    "client": "Alex Munoz",
                    "statut": "delivered",
                }
            }
        )
        self.fiches: dict[str, JsonObject] = {}
        self.analyses: dict[str, list[JsonObject]] = {}
        self.confirmes: list[str] = []
        self.relaches: list[str] = []
        self.journal: list[str] = []

    async def lire(self) -> list[JsonObject]:
        return self.paquets

    async def enregistrer_fiche(self, commande, fiche, analyses) -> None:
        self.journal.append(f"enregistrer:{commande}")
        self.fiches[commande] = fiche
        self.analyses.setdefault(commande, []).extend(analyses)

    async def confirmer(self, ack_ids: list[str]) -> None:
        self.journal.append("confirmer")
        self.confirmes.extend(ack_ids)

    async def relacher(self, ack_ids: list[str]) -> None:
        self.relaches.extend(ack_ids)

    async def lire_commande(self, numero: str) -> JsonObject:
        return self.commandes.get(numero, {"numero": numero, "trouvee": False})


class AnalyseurSimule:
    def __init__(self, echoue_sur: set[str] | None = None) -> None:
        self.appels: list[tuple[str, str | None]] = []
        self._echoue_sur = echoue_sur or set()

    async def analyser(self, recu: JsonObject, question: str | None = None) -> AnalyseCoutee:
        self.appels.append((recu["id"], question))
        if recu["id"] in self._echoue_sur:
            raise TimeoutError("Gemini ne répond pas")
        media = recu.get("media") or {}
        lu = AnalyseModele(lisible=True, langue=Langue.DARIJA, compris=f"compris {recu['id']}")
        analyse = Analyse(
            **lu.model_dump(),
            message_id=recu["id"],
            type=recu["type"],
            envoye_a=recu["envoye_a"],
            gcs_uri=media.get("gcs_uri"),
            mime_type=media.get("mime_type"),
            modele="simule",
        )
        return AnalyseCoutee(analyse, 0.001)
