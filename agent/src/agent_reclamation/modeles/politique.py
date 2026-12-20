"""Passage de la politique de Bazar Atlas, tel que le rend `chercher_politique` (MCP de
`bazar-connaissances`)."""

from datetime import date

from pydantic import BaseModel, ConfigDict


class PassagePolitique(BaseModel):
    model_config = ConfigDict(frozen=True)

    identifiant: str
    """Ex. `PAI-6@cgv-paiement-v1` : à citer dans la réponse."""
    contexte: str
    texte: str
    chemin: str
    page: int | None
    visibilite: str
    """« interne » : jamais cité au client."""
    priorite: int
    valide_du: date
    valide_au: date | None
    score: float
