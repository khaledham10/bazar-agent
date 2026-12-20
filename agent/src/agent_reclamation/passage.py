"""Un passage, déclenché par `POST /passages` : du Python autour du graphe.

Tant que la file contient des messages : lire un lot de réclamations, lancer le graphe une fois
par réclamation (4 à la fois). Une réclamation en échec n'est pas confirmée : ses messages
reviennent après leur délai d'ack, pour un passage suivant.
"""

import asyncio
import logging
import time

from langchain_core.runnables import RunnableConfig

from agent_reclamation import journal
from agent_reclamation.contexte import Contexte
from agent_reclamation.graphe.construction import construire_graphe
from agent_reclamation.modeles.bilan import Bilan, ResultatReclamation, Statut
from agent_reclamation.modeles.etat import Entree
from agent_reclamation.modeles.reclamation import Reclamation
from agent_reclamation.modeles.version import Version

logger = logging.getLogger(__name__)

CONCURRENCE = 4
"""Réclamations traitées en même temps, pour ne pas saturer Gemini."""


async def passage(contexte: Contexte) -> Bilan:
    return await Passage(contexte).lancer()


class Passage:
    def __init__(self, contexte: Contexte) -> None:
        self._contexte = contexte
        self._graphe = construire_graphe()
        self._places = asyncio.Semaphore(CONCURRENCE)

    async def lancer(self) -> Bilan:
        with journal.identifiants(passage_id=journal.nouvel_id()):
            debut = time.monotonic()
            resultats: list[ResultatReclamation] = []
            while reclamations := await self._contexte.reclamations.en_attente():
                journal.info(logger, "lot lu", reclamations=len(reclamations))
                resultats += await asyncio.gather(*(self._traiter(r) for r in reclamations))
            duree = round(time.monotonic() - debut, 1)
            journal.info(logger, "passage terminé", reclamations=len(resultats), duree_s=duree)
            return Bilan(reclamations=resultats)

    async def _traiter(self, reclamation: Reclamation) -> ResultatReclamation:
        with journal.identifiants(commande=reclamation.numero_commande):
            async with self._places:
                return await self._executer(reclamation)

    async def _executer(self, reclamation: Reclamation) -> ResultatReclamation:
        journal.info(logger, "réclamation commencée", messages=len(reclamation.messages))
        try:
            fin = await self._graphe.ainvoke(
                Entree(reclamation=reclamation),
                config=trace(reclamation, self._contexte.version),
                context=self._contexte,
            )
        except Exception as error:  # une réclamation en échec ne doit pas bloquer les autres
            logger.exception("réclamation en échec, messages non confirmés")
            return ResultatReclamation(
                commande=reclamation.numero_commande, statut=Statut.ECHEC, erreur=str(error)
            )
        statut = Statut.TRAITE if "dossier" in fin else Statut.DOUBLON
        cout = fin["cout_usd"]
        journal.info(logger, "réclamation terminée", statut=statut, cout_usd=round(cout, 5))
        return ResultatReclamation(
            commande=reclamation.numero_commande, statut=statut, cout_usd=cout
        )


def trace(reclamation: Reclamation, version: Version) -> RunnableConfig:
    """Nom et métadonnées de la trace LangSmith : les identifiants des journaux et la version
    de l'agent, pour comparer deux versions."""
    return {
        "run_name": f"reclamation {reclamation.numero_commande}",
        "tags": [reclamation.numero_commande, f"commit:{version.commit}"],
        "metadata": {**journal.identifiants_courants(), **version.model_dump()},
    }
