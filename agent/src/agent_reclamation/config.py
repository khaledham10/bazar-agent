"""Réglages de l'agent, lus dans l'environnement."""

import os
from dataclasses import dataclass

from agent_reclamation.modeles.version import Version


@dataclass(frozen=True)
class Reglages:
    project_id: str
    location: str = "europe-west1"
    modele: str = "gemini-2.5-flash"
    abonnement: str = "sub_chat"
    back_office_url: str = "https://bazar-ecom-418465047217.europe-west1.run.app"
    connaissances_url: str = "https://connaissances-serveur-delyybhijq-ew.a.run.app/mcp"
    max_tours: int = 3
    commit: str = "local"
    """Inscrit dans l'image par le pipeline (`AGENT_COMMIT`)."""

    @property
    def version(self) -> Version:
        return Version(commit=self.commit, modele=self.modele)

    @property
    def chemin_abonnement(self) -> str:
        return f"projects/{self.project_id}/subscriptions/{self.abonnement}"

    @classmethod
    def depuis_environnement(cls) -> "Reglages":
        return cls(
            # Cloud Run ne définit pas GOOGLE_CLOUD_PROJECT : Terraform passe AGENT_PROJET.
            project_id=os.environ.get("AGENT_PROJET") or os.environ["GOOGLE_CLOUD_PROJECT"],
            location=os.environ.get("AGENT_LOCATION", cls.location),
            modele=os.environ.get("AGENT_MODELE", cls.modele),
            abonnement=os.environ.get("AGENT_ABONNEMENT", cls.abonnement),
            back_office_url=os.environ.get("AGENT_BACK_OFFICE_URL", cls.back_office_url),
            connaissances_url=os.environ.get("AGENT_CONNAISSANCES_URL", cls.connaissances_url),
            commit=os.environ.get("AGENT_COMMIT", cls.commit),
        )
