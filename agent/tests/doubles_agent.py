"""Doublures : réclamations en mémoire, analyseur et modèle de chat simulés."""

from collections.abc import Iterator

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from agent_reclamation.contexte import Contexte
from agent_reclamation.modeles.analyse import Analyse, AnalyseModele
from agent_reclamation.modeles.commande import CommandeInfo
from agent_reclamation.modeles.fiche import Fiche
from agent_reclamation.modeles.reclamation import Media, Message, Reclamation
from agent_reclamation.modeles.valeurs import Langue, TypeMessage
from agent_reclamation.ports import AnalyseCoutee
from agent_reclamation.typage import JsonObject

COMMANDE = "BA-2026-000003"

FICHE_ABIME = {
    "langue_dominante": "darija",
    "probleme": "produit_abime",
    "demande": "remboursement",
    "emotion": "en_colere",
    "urgence": "haute",
    "raison_urgence": "Produit cassé et client en colère.",
    "resume_fr": "Le client a reçu un produit cassé et demande un remboursement.",
    "resume_darija": "الكليان وصلو المنتوج مكسّر وحاب يردولو دراهمو.",
    "preuves": [{"message_id": "photo", "apport": "Écran fissuré visible."}],
    "autre_commande": None,
    "manques": [],
}
FICHE_FINALE = Fiche.model_validate(
    FICHE_ABIME
    | {
        "commande": COMMANDE,
        "client": "Alex Munoz",
        "statut_commande": "delivered",
        "nb_messages": 1,
        "modele": "simule",
    }
)
MUNOZ = CommandeInfo(numero=COMMANDE, trouvee=True, client="Alex Munoz", statut="delivered")


def message(message_id: str, type_: str, envoye_a: int, ack_id: str | None = None) -> Message:
    media = None
    if type_ != TypeMessage.TEXTE:
        media = Media(gcs_uri=f"gs://medias/{COMMANDE}/{message_id}", mime_type=f"{type_}/x")
    return Message(
        id=message_id,
        type=type_,
        envoye_a=envoye_a,
        vocal=type_ == TypeMessage.AUDIO,
        media=media,
        ack_ids=[ack_id or f"ack-{message_id}"],
    )


def reclamation(
    messages: list[Message],
    analyses_existantes: list[Analyse] | None = None,
    commande: str = COMMANDE,
) -> Reclamation:
    return Reclamation(
        commande=commande, messages=messages, analyses_existantes=analyses_existantes or []
    )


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


class ReclamationsEnMemoire:
    def __init__(
        self,
        en_attente: list[Reclamation],
        commandes: dict[str, CommandeInfo] | None = None,
    ) -> None:
        self._en_attente = en_attente
        self.commandes = commandes if commandes is not None else {COMMANDE: MUNOZ}
        self.fiches: dict[str, Fiche] = {}
        self.analyses: dict[str, list[Analyse]] = {}
        self.confirmes: list[str] = []
        self.journal: list[str] = []
        self.commandes_lues: list[str] = []

    async def en_attente(self) -> list[Reclamation]:
        """Un seul lot, puis la file est vide."""
        lot, self._en_attente = self._en_attente, []
        return lot

    async def enregistrer(self, commande: str, fiche: Fiche, analyses: list[Analyse]) -> None:
        self.journal.append(f"enregistrer:{commande}")
        self.fiches[commande] = fiche
        self.analyses.setdefault(commande, []).extend(analyses)

    async def confirmer(self, ack_ids: list[str]) -> None:
        self.journal.append("confirmer")
        self.confirmes.extend(ack_ids)

    async def commande(self, numero: str) -> CommandeInfo:
        self.commandes_lues.append(numero)
        return self.commandes.get(numero) or CommandeInfo.introuvable(numero)


class AnalyseurSimule:
    def __init__(self, echoue_sur: set[str] | None = None) -> None:
        self.appels: list[tuple[str, str | None]] = []
        self._echoue_sur = echoue_sur or set()

    async def analyser(self, message: Message, question: str | None = None) -> AnalyseCoutee:
        self.appels.append((message.id, question))
        if message.id in self._echoue_sur:
            raise TimeoutError("Gemini ne répond pas")
        lu = AnalyseModele(lisible=True, langue=Langue.DARIJA, compris=f"compris {message.id}")
        analyse = Analyse(
            **lu.model_dump(),
            message_id=message.id,
            type=message.type,
            envoye_a=message.envoye_a,
            gcs_uri=message.media.gcs_uri if message.media else None,
            mime_type=message.media.mime_type if message.media else None,
            modele="simule",
        )
        return AnalyseCoutee(analyse, 0.001)


def contexte(reclamations, analyseur=None, chat=None, **reglages) -> Contexte:
    return Contexte(
        reclamations=reclamations,
        analyseur=analyseur or AnalyseurSimule(),
        modele_chat=chat or modele(appel_fiche()),
        nom_modele="gemini-2.5-flash",
        **reglages,
    )
