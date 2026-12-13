"""Les réclamations en attente et leur suivi, sur Pub/Sub, Firestore et le back-office.

Les clients Google sont synchrones : chaque appel part dans un thread pour ne pas bloquer les
réclamations traitées en parallèle.
"""

import asyncio
import logging

from agent_reclamation.acces.ports import Abonnement, BackOffice, Fiches
from agent_reclamation.acces.pubsub import MessageIllisibleError, Tire, lire_message
from agent_reclamation.modeles.analyse import Analyse
from agent_reclamation.modeles.commande import CommandeInfo
from agent_reclamation.modeles.fiche import Fiche
from agent_reclamation.modeles.reclamation import Message, Reclamation

logger = logging.getLogger(__name__)

DELAI_TRAITEMENT_SECONDES = 600
"""Délai d'ack accordé pour traiter un lot (max Pub/Sub) ; un message non confirmé revient après."""
MAX_MESSAGES = 100


class ReclamationsGcp:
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

    async def en_attente(self) -> list[Reclamation]:
        return await asyncio.to_thread(self._en_attente)

    async def enregistrer(self, commande: str, fiche: Fiche, analyses: list[Analyse]) -> None:
        await asyncio.to_thread(self._fiches.enregistrer, commande, fiche, analyses)

    async def confirmer(self, ack_ids: list[str]) -> None:
        await asyncio.to_thread(self._abonnement.confirmer, ack_ids)

    async def commande(self, numero: str) -> CommandeInfo:
        return await asyncio.to_thread(self._back_office.commande, numero)

    def _en_attente(self) -> list[Reclamation]:
        lus: list[tuple[str, Message]] = []
        while not lus:
            tires = self._abonnement.tirer(self._max_messages)
            if not tires:
                return []
            self._abonnement.prolonger([t.ack_id for t in tires], DELAI_TRAITEMENT_SECONDES)
            lus = self._lisibles(tires)
        par_commande = regrouper(lus)
        return [
            Reclamation(
                commande=commande,
                messages=messages,
                analyses_existantes=self._fiches.analyses(commande),
            )
            for commande, messages in par_commande.items()
        ]

    def _lisibles(self, tires: list[Tire]) -> list[tuple[str, Message]]:
        lus: list[tuple[str, Message]] = []
        for tire in tires:
            try:
                lus.append(lire_message(tire))
            except MessageIllisibleError as error:
                # Hors contrat : il ne serait jamais lisible, le garder bloquerait l'abonnement.
                logger.error("message illisible confirmé sans traitement : %s", error)
                self._abonnement.confirmer([tire.ack_id])
        return lus


def regrouper(lus: list[tuple[str, Message]]) -> dict[str, list[Message]]:
    """Messages par commande, triés par envoi ; un message republié n'y figure qu'une fois."""
    par_commande: dict[str, dict[str, Message]] = {}
    for commande, message in lus:
        de_la_commande = par_commande.setdefault(commande, {})
        deja_vu = de_la_commande.get(message.id)
        if deja_vu:
            deja_vu.ack_ids.extend(message.ack_ids)
        else:
            de_la_commande[message.id] = message
    return {
        commande: sorted(par_id.values(), key=lambda message: message.envoye_a)
        for commande, par_id in par_commande.items()
    }
