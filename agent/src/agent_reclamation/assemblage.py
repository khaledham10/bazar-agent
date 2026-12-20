"""Assemblage d'un passage : les vrais clients (Pub/Sub, Firestore, back-office, Gemini)."""

import httpx
from google.cloud import firestore, pubsub_v1

from agent_reclamation.acces.back_office import BackOfficeHttp
from agent_reclamation.acces.firestore import DossiersFirestore
from agent_reclamation.acces.pubsub import PubSubAbonnement
from agent_reclamation.acces.reclamations import ReclamationsGcp
from agent_reclamation.config import Reglages
from agent_reclamation.contexte import Contexte
from agent_reclamation.llm import clients

DELAI_BACK_OFFICE_SECONDES = 10


def reclamations(reglages: Reglages) -> ReclamationsGcp:
    return ReclamationsGcp(
        PubSubAbonnement(pubsub_v1.SubscriberClient(), reglages.chemin_abonnement),
        DossiersFirestore(firestore.Client(project=reglages.project_id)),
        BackOfficeHttp(httpx.Client(timeout=DELAI_BACK_OFFICE_SECONDES), reglages.back_office_url),
    )


def contexte(reglages: Reglages) -> Contexte:
    """Clients recréés à chaque passage : un client asynchrone ne survit pas à sa boucle."""
    return Contexte(
        reclamations=reclamations(reglages),
        analyseur=clients.analyseur(reglages, reglages.modele),
        modele_chat=clients.modele_chat(reglages, reglages.modele),
        version=reglages.version,
        max_tours=reglages.max_tours,
    )
