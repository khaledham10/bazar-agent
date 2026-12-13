"""Réglages de l'agent, lus dans l'environnement."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Reglages:
    project_id: str
    location: str = "europe-west1"
    modele: str = "gemini-2.5-flash"
    abonnement: str = "sub_chat"
    back_office_url: str = "https://bazar-ecom-418465047217.europe-west1.run.app"
    max_tours: int = 3
    duree_max_secondes: float = 240.0
    concurrence: int = 4

    @property
    def chemin_abonnement(self) -> str:
        return f"projects/{self.project_id}/subscriptions/{self.abonnement}"

    @classmethod
    def depuis_environnement(cls) -> "Reglages":
        return cls(
            # Sur Agent Runtime, GOOGLE_CLOUD_PROJECT peut être le numéro du projet : on préfère
            # l'identifiant passé au déploiement.
            project_id=os.environ.get("AGENT_PROJET") or os.environ["GOOGLE_CLOUD_PROJECT"],
            location=os.environ.get("AGENT_LOCATION", cls.location),
            modele=os.environ.get("AGENT_MODELE", cls.modele),
            abonnement=os.environ.get("AGENT_ABONNEMENT", cls.abonnement),
            back_office_url=os.environ.get("AGENT_BACK_OFFICE_URL", cls.back_office_url),
        )
