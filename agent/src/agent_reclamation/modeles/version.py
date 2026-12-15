"""Version de l'agent : ce qui décide de son comportement."""

from pydantic import BaseModel


class Version(BaseModel):
    commit: str
    """Commit du code (consignes, schémas, outils, paramètres) ; `local` hors pipeline."""
    modele: str
    """Modèle Gemini, réglé à part (`AGENT_MODELE`)."""
