"""Évaluation du golden set : chaque cas joué N fois, jugé, noté (`bazar-eval golden`)."""

import asyncio

import httpx

from agent_reclamation.config import Reglages
from agent_reclamation.contexte import Contexte
from agent_reclamation.evaluation.execution import Passage, jouer
from agent_reclamation.evaluation.golden import Cas
from agent_reclamation.evaluation.juge import AvisJuge, Juge
from agent_reclamation.evaluation.rejeu import ReclamationsRejeu
from agent_reclamation.evaluation.scores import Evaluation, ResultatCas, Seuils, resultat_cas
from agent_reclamation.graphe.construction import GrapheReclamation, construire_graphe
from agent_reclamation.llm import clients
from agent_reclamation.modeles.version import Version

MODELE_JUGE = "gemini-3-flash-preview"
"""Autre génération que l'agent (2.5) ; préversion servie seulement en région `global`."""
REGION_JUGE = "global"
CONCURRENCE = 6


async def evaluer(
    contexte: Contexte,
    juge: Juge,
    cas: list[Cas],
    seuils: Seuils,
    graphe: GrapheReclamation | None = None,
) -> Evaluation:
    graphe = graphe or construire_graphe()
    limite = asyncio.Semaphore(CONCURRENCE)

    async def passage_juge(un: Cas) -> tuple[Passage, AvisJuge | None]:
        async with limite:
            passage = await jouer(graphe, contexte, un)
            if passage.fiche is None:
                return passage, None
            try:
                avis = await juge.juger(
                    passage.fiche, un.attendu.juge, un.attendu.incoherence, passage.entrees or {}
                )
            except Exception:  # un juge en panne compte comme un échec du juge
                avis = None
            return passage, avis

    async def un_cas(un: Cas) -> ResultatCas:
        joues = await asyncio.gather(*(passage_juge(un) for _ in range(seuils.passages)))
        return resultat_cas(un, [p for p, _ in joues], [a for _, a in joues])

    resultats = await asyncio.gather(*(un_cas(un) for un in cas))
    version = contexte.version
    return Evaluation(version.modele, version.commit, seuils, list(resultats))


def contexte_evaluation(reglages: Reglages, modele: str, back_office: str) -> Contexte:
    return Contexte(
        reclamations=ReclamationsRejeu(httpx.Client(timeout=15), back_office),
        analyseur=clients.analyseur(reglages, modele),
        modele_chat=clients.modele_chat(reglages, modele),
        version=Version(commit=reglages.commit, modele=modele),
        max_tours=reglages.max_tours,
    )


def juge(reglages: Reglages) -> Juge:
    return Juge(clients.modele_chat(reglages, MODELE_JUGE, REGION_JUGE))
