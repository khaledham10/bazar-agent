"""Fiche d'une réclamation : rédigée par le modèle, complétée par le back-office."""

from pydantic import BaseModel, Field

from agent_reclamation.modeles.valeurs import Demande, Emotion, Langue, Probleme, Urgence


class Preuve(BaseModel):
    message_id: str
    apport: str = Field(description="Ce que ce message prouve ou montre, une phrase.")


class FicheModele(BaseModel):
    """Fiche rédigée par le modèle à partir de toutes les analyses de la réclamation."""

    langue_dominante: Langue
    probleme: Probleme
    demande: Demande
    emotion: Emotion
    urgence: Urgence
    raison_urgence: str = Field(description="Pourquoi cette urgence, une phrase.")
    resume_fr: str = Field(description="Résumé de la réclamation en français, 2 à 4 phrases.")
    resume_darija: str = Field(
        description="Le même résumé en darija algérienne parlée, en lettres arabes (pas de fusha)."
    )
    preuves: list[Preuve] = Field(default_factory=list)
    autre_commande: str | None = Field(
        default=None, description="Autre n° de commande cité par le client (BA-AAAA-NNNNNN)."
    )
    manques: list[str] = Field(
        default_factory=list,
        description="Informations manquantes ou contradictions (média qui contredit le client).",
    )


class Fiche(FicheModele):
    """Fiche enregistrée : ce qu'a rédigé le modèle, plus ce qui vient du back-office."""

    commande: str
    client: str | None
    statut_commande: str | None
    nb_messages: int
    modele: str
