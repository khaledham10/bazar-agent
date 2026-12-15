"""API de l'agent (Cloud Run, privé) : `POST /passages` lance un passage.

    uvicorn agent_reclamation.serveur:app

Dépendances injectées par FastAPI (`Depends`) ; les tests les remplacent par
`app.dependency_overrides`.
"""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, FastAPI
from langchain_core.tracers.langchain import wait_for_all_tracers

from agent_reclamation import assemblage, journal
from agent_reclamation.config import Reglages
from agent_reclamation.contexte import Contexte
from agent_reclamation.modeles.bilan import Bilan
from agent_reclamation.passage import passage
from agent_reclamation.typage import JsonObject


@lru_cache
def lire_reglages() -> Reglages:
    """Lus une fois dans l'environnement, puis gardés."""
    return Reglages.depuis_environnement()


async def fournir_contexte(reglages: Annotated[Reglages, Depends(lire_reglages)]) -> Contexte:
    """Les vrais clients, recréés à chaque passage."""
    return assemblage.contexte(reglages)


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
