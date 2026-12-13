"""Boîte de réception de l'agent, indépendante de Pub/Sub, Firestore et HTTP.

Les clients Google sont synchrones : chaque appel part dans un thread pour ne pas bloquer les
réclamations traitées en parallèle.
"""

import asyncio
import logging
from typing import Any

from agent_reclamation.boite.ports import Abonnement, BackOffice, Fiches
from agent_reclamation.modeles.recu import MessageIllisibleError, Recu, lire_recu, regrouper

logger = logging.getLogger(__name__)

JsonObject = dict[str, Any]

DELAI_TRAITEMENT_SECONDES = 600
"""Délai d'ack accordé à l'agent pour traiter un paquet (max Pub/Sub)."""
MAX_MESSAGES = 100


class BoiteReceptionDirecte:
    def __init__(
        self,
        abonnement: Abonnement,
        fiches: Fiches,
        back_office: BackOffice,
        max_messages: int = MAX_MESSAGES,
    ) -> None:
        self._abonnement = abonnement
        self._fiches = fiches
        self._back_office = back_office
        self._max_messages = max_messages

    async def lire(self) -> list[JsonObject]:
        return await asyncio.to_thread(self._lire)

    async def enregistrer_fiche(
        self, commande: str, fiche: JsonObject, analyses: list[JsonObject]
    ) -> None:
        await asyncio.to_thread(self._fiches.enregistrer, commande, fiche, analyses)

    async def confirmer(self, ack_ids: list[str]) -> None:
        await asyncio.to_thread(self._abonnement.confirmer, ack_ids)

    async def relacher(self, ack_ids: list[str]) -> None:
        """Rend les messages disponibles tout de suite pour un autre passage."""
        await asyncio.to_thread(self._abonnement.prolonger, ack_ids, 0)

    async def lire_commande(self, numero: str) -> JsonObject:
        commande = await asyncio.to_thread(self._back_office.commande, numero)
        return resumer_commande(numero, commande)

    def _lire(self) -> list[JsonObject]:
        tires = self._abonnement.tirer(self._max_messages)
        if not tires:
            return []
        self._abonnement.prolonger([t.ack_id for t in tires], DELAI_TRAITEMENT_SECONDES)
        recus = self._lisibles(tires)
        return [self._paquet(commande, paquet) for commande, paquet in regrouper(recus).items()]

    def _lisibles(self, tires: list) -> list[Recu]:
        recus: list[Recu] = []
        for tire in tires:
            try:
                recus.append(lire_recu(tire))
            except MessageIllisibleError as error:
                # Hors contrat : il ne serait jamais lisible, le garder bloquerait l'abonnement.
                logger.error("message illisible confirmé sans traitement : %s", error)
                self._abonnement.confirmer([tire.ack_id])
        return recus

    def _paquet(self, commande: str, recus: list[Recu]) -> JsonObject:
        return {
            "commande": commande,
            "recus": [recu.to_json() for recu in recus],
            "analyses_existantes": self._fiches.analyses(commande),
        }


def resumer_commande(numero: str, commande: JsonObject | None) -> JsonObject:
    """Ce qu'il faut à la fiche, sans coordonnées personnelles (e-mail, téléphone, adresse)."""
    if commande is None:
        return {"numero": numero, "trouvee": False}
    client = commande["customer"]
    livraisons = commande.get("shipments") or []
    return {
        "numero": numero,
        "trouvee": True,
        "client": f"{client['first_name']} {client['last_name']}",
        "client_id": client["id"],
        "statut": commande["status"],
        "passee_le": commande["placed_at"],
        "articles": [_article(ligne) for ligne in commande.get("lines", [])],
        "livraisons": [
            {
                "statut": livraison["status"],
                "transporteur": livraison["carrier"],
                "prevue_le": livraison.get("expected_at"),
                "livree_le": livraison.get("delivered_at"),
            }
            for livraison in livraisons
        ],
    }


def _article(ligne: JsonObject) -> str:
    return f"{ligne['quantity']} x {ligne['product_name']}"
