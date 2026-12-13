"""Bilan d'un passage : ce qui est arrivé à chaque réclamation."""

from enum import StrEnum

from pydantic import BaseModel, Field


class Statut(StrEnum):
    TRAITE = "traite"
    DOUBLON = "doublon"
    """Aucun nouveau message : tout était déjà analysé, rien n'est réécrit."""
    ECHEC = "echec"
    """Non confirmée : ses messages reviennent après leur délai d'ack."""


class ResultatReclamation(BaseModel):
    commande: str
    statut: Statut
    cout_usd: float | None = None
    erreur: str | None = None


class Bilan(BaseModel):
    reclamations: list[ResultatReclamation] = Field(default_factory=list)
