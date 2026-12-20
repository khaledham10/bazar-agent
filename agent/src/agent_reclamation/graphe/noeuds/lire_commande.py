"""Nœud `lire_commande` : qui est le client et où en est sa commande (back-office)."""

import logging

from langgraph.runtime import Runtime

from agent_reclamation import journal
from agent_reclamation.contexte import Contexte
from agent_reclamation.modeles.etat import Etat
from agent_reclamation.typage import JsonObject

logger = logging.getLogger(__name__)


async def lire_commande(etat: Etat, runtime: Runtime[Contexte]) -> JsonObject:
    commande = await runtime.context.reclamations.commande(etat["reclamation"].numero_commande)
    journal.info(
        logger,
        "commande lue",
        trouvee=commande is not None,
        statut=commande.status if commande else None,
    )
    return {"commande": commande}
