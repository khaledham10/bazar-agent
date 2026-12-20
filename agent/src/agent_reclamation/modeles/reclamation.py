"""Une réclamation : les messages en attente d'une commande et ce qu'on en sait déjà."""

from pydantic import BaseModel, Field

from agent_reclamation.modeles.analyse import Analyse
from agent_reclamation.modeles.valeurs import TypeMessage


class Media(BaseModel):
    gcs_uri: str
    mime_type: str


class Message(BaseModel):
    """Un message du client, tel que le chat l'a publié."""

    id: str
    type: TypeMessage
    envoye_a: int = Field(description="Horodatage d'envoi, en millisecondes.")
    texte: str | None = None
    vocal: bool = False
    media: Media | None = None
    ack_ids: list[str] = Field(
        default_factory=list, description="Pour confirmer le message à Pub/Sub ; vide au rejeu."
    )


class Reclamation(BaseModel):
    """Les messages en attente d'une commande, triés par envoi, et les analyses déjà faites."""

    numero_commande: str
    messages: list[Message]
    analyses_existantes: list[Analyse] = Field(default_factory=list)

    def nouveaux_messages(self) -> list[Message]:
        """Messages jamais analysés : un message republié n'est ni réanalysé ni recompté."""
        deja = {analyse.message_id for analyse in self.analyses_existantes}
        return [message for message in self.messages if message.id not in deja]

    def ack_ids(self) -> list[str]:
        return [ack_id for message in self.messages for ack_id in message.ack_ids]
