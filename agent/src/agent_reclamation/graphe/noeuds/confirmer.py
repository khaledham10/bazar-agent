"""Nœud `confirmer` : ack Pub/Sub des messages de la réclamation, toujours en dernier."""

import logging
from typing import Any

from langgraph.runtime import Runtime

from agent_reclamation import journal
from agent_reclamation.contexte import Contexte
from agent_reclamation.modeles import Etat

logger = logging.getLogger(__name__)

JsonObject = dict[str, Any]


async def confirmer(etat: Etat, runtime: Runtime[Contexte]) -> JsonObject:
    a_confirmer = ack_ids(etat["paquet"])
    await runtime.context.boite.confirmer(a_confirmer)
    journal.info(logger, "messages confirmés", nombre=len(a_confirmer))
    return {}


def ack_ids(paquet: JsonObject) -> list[str]:
    return [ack_id for recu in paquet["recus"] for ack_id in recu["ack_ids"]]
