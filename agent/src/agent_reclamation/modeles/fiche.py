"""Fiche d'une réclamation : rédigée par le modèle, complétée par le code (back-office, analyses).
Elle est l'entrée de l'agent aiguilleur."""

from pydantic import BaseModel, Field

from agent_reclamation.modeles.analyse import Analyse
from agent_reclamation.modeles.valeurs import (
    Demande,
    Emotion,
    Langue,
    Probleme,
    Traitement,
    Urgence,
)
from agent_reclamation.modeles.version import Version


class FicheModele(BaseModel):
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
            "Ce qui ne colle pas, une phrase chacune : entre messages, ou entre messages et la "
            "commande/le client du back-office (statut, articles, nom). Vide si tout concorde."
        ),
    )


class Fiche(FicheModele):
    """Fiche enregistrée : ce qu'a rédigé le modèle, plus le back-office et les analyses."""

    commande: str
    client: str | None
    statut_commande: str | None
    nb_messages: int
    traitement: Traitement
    """Choisi par le code à partir du problème (nœud `aiguiller`), jamais par le modèle."""
    version: Version
    """Version de l'agent qui a rédigé la fiche."""
    analyses: list[Analyse] = Field(default_factory=list)
    """Toutes les analyses de la réclamation, dans l'ordre d'envoi."""
