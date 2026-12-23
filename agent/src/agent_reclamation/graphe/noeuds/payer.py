"""Nœud `payer` : lance le traitement paiement, qui a son propre graphe et son propre fil.

Pas un sous-graphe : sa pause (`interrupt`) attend un conseiller pendant que ce graphe-ci, sans
checkpointer, enregistre le dossier et confirme les messages.
"""

from langgraph.runtime import Runtime

from agent_reclamation.contexte import Contexte
from agent_reclamation.modeles.etat import Etat, rassembler_analyses
from agent_reclamation.traitements.paiement.agent import CasPaiement, ResultatPaiement
from agent_reclamation.traitements.paiement.modeles import IssuePaiement
from agent_reclamation.typage import JsonObject


async def payer(etat: Etat, runtime: Runtime[Contexte]) -> JsonObject:
    service, commande = runtime.context.paiement, etat.get("commande")
    if service is None or commande is None:
        return {}
    cas = CasPaiement(commande=commande, fiche=etat["fiche"], analyses=rassembler_analyses(etat))
    fin = await service.paiements.traiter(cas, service.moyens)
    issue = IssuePaiement(message_client=fin["message_client"], demandes=fin["demandes"])
    return {"paiement": issue, **compter_cout(fin.get("resultat"))}


def compter_cout(resultat: ResultatPaiement | None) -> JsonObject:
    """Rien si l'agent n'a pas tourné (instruction détectée : RG-P14)."""
    if resultat is None:
        return {}
    return {"cout_usd": resultat.cout_usd, "jetons": resultat.jetons}
