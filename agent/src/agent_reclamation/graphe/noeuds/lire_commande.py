"""Nœud `lire_commande` : qui est le client et où en est sa commande (back-office)."""

import logging
from typing import Any

from langgraph.runtime import Runtime

from agent_reclamation import journal
from agent_reclamation.contexte import Contexte
from agent_reclamation.modeles import Etat

logger = logging.getLogger(__name__)

JsonObject = dict[str, Any]


async def lire_commande(etat: Etat, runtime: Runtime[Contexte]) -> JsonObject:
    info = await runtime.context.boite.lire_commande(etat["paquet"]["commande"])
    journal.info(logger, "commande lue", trouvee=info.get("trouvee"), statut=info.get("statut"))
    return {"commande_info": info}
