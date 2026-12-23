"""Analyse d'un message : ce que Gemini a compris d'un texte, d'un vocal ou d'un média."""

from datetime import UTC, datetime

from pydantic import BaseModel, Field

from agent_reclamation.modeles.valeurs import Emotion, Langue, TypeMessage
from agent_reclamation.typage import JsonObject


class AnalyseModele(BaseModel):
    """Réponse du modèle pour un message (sortie structurée)."""

    lisible: bool = Field(description="Faux si le fichier est vide, corrompu ou incompréhensible.")
    langue: Langue | None = Field(description="Langue parlée ou écrite ; vide si aucune parole.")
    compris: str = Field(
        description="Ce que le message dit ou montre, en français, 1 à 3 phrases (pour un "
        "message écrit, rangé sans analyse : le texte du client tel quel)."
    )
    emotion: Emotion | None = Field(
        default=None,
        description="Émotion du client dans ce message ; pour un vocal ou une vidéo, d'après le "
        "ton de la voix autant que les mots. Vide si rien ne l'indique (photo seule).",
    )
    transcription: str | None = Field(
        default=None,
        description="Paroles d'un vocal ou d'une vidéo, traduites en français au plus près des "
        "mots.",
    )
    description: str | None = Field(
        default=None, description="Ce qui est visible sur une image, une vidéo ou un document."
    )


class Analyse(AnalyseModele):
    """Analyse d'un message, rangée avec la réclamation."""

    message_id: str
    type: TypeMessage
    envoye_a: int
    gcs_uri: str | None = None
    mime_type: str | None = None
    modele: str


def pour_lecture(analyse: Analyse, texte: str | None = None) -> JsonObject:
    """Une analyse sans ce qui ne sert pas au modèle (coût, lien du média), date lisible, et la
    légende écrite par le client tel quelle (instructions glissées, détails)."""
    envoye = datetime.fromtimestamp(analyse.envoye_a / 1000, UTC).isoformat(timespec="minutes")
    champs = analyse.model_dump(
        mode="json",
        include={
            "message_id",
            "type",
            "lisible",
            "langue",
            "emotion",
            "compris",
            "transcription",
            "description",
        },
    )
    return {"envoye_le": envoye, **champs, **({"texte_du_client": texte} if texte else {})}
