"""API de l'agent (Cloud Run, privé) : `POST /passages` lance un passage ; `GET /demandes` et
`POST /demandes/{numero}/decision` servent au conseiller.

    uvicorn agent_reclamation.serveur:app

Dépendances injectées par FastAPI (`Depends`) ; les tests les remplacent par
`app.dependency_overrides`.
"""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from google.cloud import firestore
from langchain_core.tracers.langchain import wait_for_all_tracers
from langgraph.checkpoint.memory import InMemorySaver

from agent_reclamation import assemblage, journal
from agent_reclamation.acces.firestore import DossiersFirestore
from agent_reclamation.config import Reglages
from agent_reclamation.contexte import Contexte
from agent_reclamation.modeles.bilan import Bilan
from agent_reclamation.passage import passage
from agent_reclamation.traitements.paiement.agent import MoyensPaiement
from agent_reclamation.traitements.paiement.graphe import (
    AucuneDemandeEnAttente,
    Paiements,
    constituer_issue,
)
from agent_reclamation.traitements.paiement.modeles import DecisionConseiller, Demande
from agent_reclamation.traitements.paiement.ports import ActionRefusee
from agent_reclamation.typage import JsonObject


@lru_cache
def lire_reglages() -> Reglages:
    """Lus une fois dans l'environnement, puis gardés."""
    return Reglages.depuis_environnement()


@lru_cache
def fournir_paiements() -> Paiements:
    """Un seul graphe paiement par instance : ses pauses vivent dans sa mémoire."""
    return Paiements(InMemorySaver())


async def fournir_contexte(
    reglages: Annotated[Reglages, Depends(lire_reglages)],
    paiements: Annotated[Paiements, Depends(fournir_paiements)],
) -> Contexte:
    """Les vrais clients, recréés à chaque passage."""
    return assemblage.contexte(reglages, paiements)


def fournir_dossiers(
    reglages: Annotated[Reglages, Depends(lire_reglages)],
) -> DossiersFirestore:
    return DossiersFirestore(firestore.Client(project=reglages.project_id))


def fournir_moyens_paiement(
    reglages: Annotated[Reglages, Depends(lire_reglages)],
) -> MoyensPaiement:
    return assemblage.moyens_paiement(reglages)


@asynccontextmanager
async def demarrage(_: FastAPI) -> AsyncIterator[None]:
    journal.configurer()
    yield


app = FastAPI(title="Agent de réclamation", lifespan=demarrage)


@app.get("/sante")
def sante(reglages: Annotated[Reglages, Depends(lire_reglages)]) -> JsonObject:
    """Répond sans rien lire ni écrire : le service démarre et voit ses réglages."""
    return {
        "pret": True,
        "projet": reglages.project_id,
        "version": reglages.version.model_dump(),
        "abonnement": reglages.chemin_abonnement,
    }


@app.post("/passages")
async def lancer_passage(contexte: Annotated[Contexte, Depends(fournir_contexte)]) -> Bilan:
    """Traite les messages en attente jusqu'à vider la file, renvoie le bilan."""
    try:
        return await passage(contexte)
    finally:
        # Traces LangSmith envoyées avant la réponse : après, Cloud Run coupe le CPU.
        await asyncio.to_thread(wait_for_all_tracers)


@app.get("/demandes")
async def lister_demandes(
    paiements: Annotated[Paiements, Depends(fournir_paiements)],
) -> dict[str, list[Demande]]:
    """Les demandes qui attendent un conseiller, par numéro de commande."""
    return await paiements.lister_demandes()


@app.post("/demandes/{numero}/decision")
async def decider(
    numero: str,
    decision: DecisionConseiller,
    paiements: Annotated[Paiements, Depends(fournir_paiements)],
    moyens: Annotated[MoyensPaiement, Depends(fournir_moyens_paiement)],
    dossiers: Annotated[DossiersFirestore, Depends(fournir_dossiers)],
) -> JsonObject:
    """Reprend le traitement en pause avec la décision du conseiller, puis l'écrit dans le
    dossier."""
    try:
        fin = await paiements.decider(numero, decision, moyens)
    except AucuneDemandeEnAttente as absente:
        detail = f"Aucune demande en attente : {numero}."
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail) from absente
    except ActionRefusee as refus:
        raise HTTPException(status.HTTP_409_CONFLICT, str(refus)) from refus
    issue = constituer_issue(fin, decision, datetime.now(UTC))
    await asyncio.to_thread(dossiers.enregistrer_decision, numero, issue)
    return {"montant_rembourse": fin["montant_rembourse"], "message_client": fin["message_client"]}
