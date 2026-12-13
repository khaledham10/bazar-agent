"""Nœud `confirmer` : ack Pub/Sub des messages de la réclamation, toujours en dernier."""

import logging

from langgraph.runtime import Runtime

from agent_reclamation import journal
from agent_reclamation.contexte import Contexte
from agent_reclamation.modeles.etat import Etat
from agent_reclamation.typage import JsonObject

logger = logging.getLogger(__name__)


async def confirmer(etat: Etat, runtime: Runtime[Contexte]) -> JsonObject:
    a_confirmer = etat["reclamation"].ack_ids()
    await runtime.context.reclamations.confirmer(a_confirmer)
    journal.info(logger, "messages confirmés", nombre=len(a_confirmer))
    return {}
