"""Assemblage d'un passage : les vrais clients (Pub/Sub, Firestore, back-office, Gemini)."""

import httpx
from google.cloud import firestore, pubsub_v1

from agent_reclamation.acces.back_office import BackOfficeHttp
from agent_reclamation.acces.firestore import DossiersFirestore
from agent_reclamation.acces.politique_mcp import PolitiqueMcp
from agent_reclamation.acces.pubsub import PubSubAbonnement
from agent_reclamation.acces.reclamations import ReclamationsGcp
from agent_reclamation.config import Reglages
from agent_reclamation.contexte import Contexte
from agent_reclamation.llm import clients
from agent_reclamation.traitements.paiement.agent import MoyensPaiement
from agent_reclamation.traitements.paiement.graphe import Paiements, ServicePaiement

DELAI_BACK_OFFICE_SECONDES = 10


def reclamations(reglages: Reglages) -> ReclamationsGcp:
    return ReclamationsGcp(
        PubSubAbonnement(pubsub_v1.SubscriberClient(), reglages.chemin_abonnement),
        DossiersFirestore(firestore.Client(project=reglages.project_id)),
        BackOfficeHttp(httpx.Client(timeout=DELAI_BACK_OFFICE_SECONDES), reglages.back_office_url),
    )


def contexte(reglages: Reglages, paiements: Paiements) -> Contexte:
    """Clients recréés à chaque passage : un client asynchrone ne survit pas à sa boucle.
    `paiements` est partagé avec les endpoints du conseiller."""
    return Contexte(
        reclamations=reclamations(reglages),
        analyseur=clients.analyseur(reglages, reglages.modele),
        modele_chat=clients.modele_chat(reglages, reglages.modele),
        version=reglages.version,
        max_tours=reglages.max_tours,
        paiement=ServicePaiement(paiements, moyens_paiement(reglages)),
    )


def moyens_paiement(reglages: Reglages) -> MoyensPaiement:
    return MoyensPaiement(
        modele=clients.modele_chat(reglages, reglages.modele),
        nom_modele=reglages.modele,
        back_office=BackOfficeHttp(
            httpx.Client(timeout=DELAI_BACK_OFFICE_SECONDES), reglages.back_office_url
        ),
        politique=PolitiqueMcp(reglages.connaissances_url),
        max_tours=reglages.max_tours,
    )
