"""Fiche d'une réclamation : ce que le modèle en a compris. Elle est l'entrée de l'aiguillage."""

from pydantic import BaseModel, Field

from agent_reclamation.modeles.valeurs import (
    Demande,
    Emotion,
    Langue,
    Probleme,
    Urgence,
)


class Fiche(BaseModel):
    """Fiche rédigée par le modèle à partir de toutes les analyses de la réclamation."""

    langue_dominante: Langue
    probleme: Probleme
    demande: Demande
    emotion: Emotion
    urgence: Urgence
    raison_urgence: str = Field(description="Pourquoi cette urgence, une phrase.")
    resume_fr: str = Field(description="Résumé de la réclamation en français, 2 à 4 phrases.")
    autre_commande: str | None = Field(
        default=None, description="Autre n° de commande cité par le client (BA-AAAA-NNNNNN)."
    )
    incoherences: list[str] = Field(
        default_factory=list,
        description=(
            "Faits du back-office ou d'un média qui contredisent le client, une phrase chacune "
            "(statut, articles, nom, paiements, montants). Vide si tout concorde."
        ),
    )
