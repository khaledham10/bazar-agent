"""Analyse d'un message : ce que Gemini a compris d'un texte, d'un vocal ou d'un média."""

from pydantic import BaseModel, Field

from agent_reclamation.modeles.valeurs import Emotion, Langue, TypeMessage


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
