"""Un passage (déclenché par un appel à l'agent) : du Python autour du graphe.

Lit les paquets, puis lance le graphe une fois par réclamation, `concurrence` à la fois. Après
`duree_max_secondes`, les réclamations pas encore commencées sont relâchées pour le passage
suivant ; une réclamation en échec est relâchée sans bloquer les autres.
"""

import asyncio
import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from agent_reclamation import journal
from agent_reclamation.contexte import Contexte
from agent_reclamation.graphe import construire_graphe
from agent_reclamation.graphe.noeuds.confirmer import ack_ids
from agent_reclamation.modeles import etat_initial

logger = logging.getLogger(__name__)

JsonObject = dict[str, Any]


@dataclass(frozen=True)
class Cadence:
    horloge: Callable[[], float] = time.monotonic
    duree_max_secondes: float = 240.0
    concurrence: int = 4


async def passage(contexte: Contexte, cadence: Cadence = Cadence()) -> JsonObject:
    """Renvoie le bilan : statut et coût de chaque réclamation."""
    with journal.identifiants(passage_id=journal.nouvel_id()):
        debut = cadence.horloge()
        paquets = await contexte.boite.lire()
        journal.info(logger, "passage commencé", reclamations=len(paquets))
        graphe = construire_graphe()
        places = asyncio.Semaphore(cadence.concurrence)

        async def traiter(paquet: JsonObject) -> JsonObject:
            ids = {"traitement_id": journal.nouvel_id(), "commande": paquet["commande"]}
            with journal.identifiants(**ids):
                async with places:
                    if cadence.horloge() - debut > cadence.duree_max_secondes:
                        await contexte.boite.relacher(ack_ids(paquet))
                        journal.info(logger, "réclamation reportée au passage suivant")
                        return resultat(paquet, "reporte")
                    return await traiter_reclamation(graphe, contexte, paquet)

        bilan = list(await asyncio.gather(*(traiter(p) for p in paquets)))
        journal.info(logger, "passage terminé", duree_s=round(cadence.horloge() - debut, 1))
        return {"reclamations": bilan}


async def traiter_reclamation(graphe, contexte: Contexte, paquet: JsonObject) -> JsonObject:
    journal.info(logger, "réclamation commencée", messages=len(paquet["recus"]))
    try:
        fin = await graphe.ainvoke(etat_initial(paquet), context=contexte)
    except Exception as error:  # une réclamation en échec ne doit pas bloquer les autres
        logger.exception("réclamation en échec, messages relâchés")
        await contexte.boite.relacher(ack_ids(paquet))
        return resultat(paquet, "echec", erreur=str(error))
    statut = "traite" if "fiche" in fin else "doublon"
    journal.info(logger, "réclamation terminée", statut=statut, cout_usd=round(fin["cout_usd"], 5))
    return resultat(paquet, statut, cout_usd=fin["cout_usd"])


def resultat(paquet: JsonObject, statut: str, **details: Any) -> JsonObject:
    return {"commande": paquet["commande"], "statut": statut, **details}
