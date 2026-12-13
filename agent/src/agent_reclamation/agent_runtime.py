"""Point d'entrée Agent Runtime : un appel à `:query` (à la demande) lance un passage."""

import asyncio
from typing import Any

import httpx
from google.cloud import firestore, pubsub_v1

from agent_reclamation import journal
from agent_reclamation.boite.adapters import FirestoreFiches, HttpBackOffice, PubSubAbonnement
from agent_reclamation.boite.service import BoiteReceptionDirecte
from agent_reclamation.config import Reglages
from agent_reclamation.contexte import Contexte
from agent_reclamation.gemini import clients
from agent_reclamation.passage import Cadence, passage

JsonObject = dict[str, Any]

DELAI_BACK_OFFICE_SECONDES = 10


def boite(reglages: Reglages) -> BoiteReceptionDirecte:
    return BoiteReceptionDirecte(
        PubSubAbonnement(pubsub_v1.SubscriberClient(), reglages.chemin_abonnement),
        FirestoreFiches(firestore.Client(project=reglages.project_id)),
        HttpBackOffice(httpx.Client(timeout=DELAI_BACK_OFFICE_SECONDES), reglages.back_office_url),
    )


def contexte(reglages: Reglages) -> Contexte:
    return Contexte(
        boite=boite(reglages),
        analyseur=clients.analyseur(reglages, reglages.modele),
        modele_chat=clients.modele_chat(reglages, reglages.modele),
        nom_modele=reglages.modele,
        max_tours=reglages.max_tours,
    )


def cadence(reglages: Reglages) -> Cadence:
    return Cadence(duree_max_secondes=reglages.duree_max_secondes, concurrence=reglages.concurrence)


class AgentReclamation:
    """Classe déployée sur Agent Runtime. Les clients sont recréés à chaque passage :
    `asyncio.run` ouvre une boucle neuve, et un client asynchrone ne survit pas à la sienne."""

    def __init__(self) -> None:
        self._reglages: Reglages | None = None

    def set_up(self) -> None:
        journal.configurer()
        self._reglages = Reglages.depuis_environnement()

    def query(self, **_: Any) -> JsonObject:
        """Un passage : lit les messages en attente, tient les fiches, renvoie le bilan."""
        return asyncio.run(passage(contexte(self._reglages_lus()), cadence(self._reglages_lus())))

    def verifier(self, **_: Any) -> JsonObject:
        """Répond sans rien lire ni écrire : l'agent déployé démarre et voit ses réglages."""
        reglages = self._reglages_lus()
        return {
            "pret": True,
            "projet": reglages.project_id,
            "modele": reglages.modele,
            "abonnement": reglages.chemin_abonnement,
        }

    def register_operations(self) -> dict[str, list[str]]:
        """Méthodes appelables par `:query` (`class_method`)."""
        return {"": ["query", "verifier"]}

    def _reglages_lus(self) -> Reglages:
        return self._reglages or Reglages.depuis_environnement()
