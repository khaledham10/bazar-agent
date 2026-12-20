"""Un passage d'un cas : le graphe tourne en rejeu (rien d'écrit, rien de confirmé), on relève
la fiche, ce que l'agent a reçu (pour le juge), le chemin parcouru, les outils appelés, le coût,
les jetons et la durée."""

import time
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from langchain_core.callbacks import AsyncCallbackHandler
from langchain_core.messages import ToolMessage
from langgraph.types import Command

from agent_reclamation.contexte import Contexte
from agent_reclamation.evaluation.golden import Cas
from agent_reclamation.graphe.construction import GrapheReclamation
from agent_reclamation.graphe.noeuds.rediger_fiche import preparer_lecture
from agent_reclamation.modeles.etat import Entree
from agent_reclamation.modeles.fiche import Fiche
from agent_reclamation.typage import JsonObject


@dataclass
class Passage:
    fiche: Fiche | None = None
    entrees: JsonObject | None = None
    """Ce que l'agent a lu : dossier de la réclamation et résultats de ses outils."""
    chemin: list[str] = field(default_factory=list)
    outils: list[str] = field(default_factory=list)
    cout_usd: float = 0.0
    jetons: int = 0
    duree_s: float = 0.0
    erreur: str | None = None


class OutilsAppeles(AsyncCallbackHandler):
    """Note chaque outil appelé, y compris dans l'agent qui rédige la fiche, et ce qu'il a rendu."""

    def __init__(self) -> None:
        self.noms: list[str] = []
        self.resultats: list[JsonObject] = []
        self._en_cours: dict[UUID, JsonObject] = {}

    async def on_tool_start(
        self, serialized: JsonObject, input_str: str, *, run_id: UUID, **_: Any
    ) -> None:
        nom = serialized.get("name", "?")
        self.noms.append(nom)
        self._en_cours[run_id] = {"outil": nom, "arguments": input_str}

    async def on_tool_end(self, output: Any, *, run_id: UUID, **_: Any) -> None:
        appel = self._en_cours.pop(run_id, None)
        if appel is not None:
            self.resultats.append({**appel, "resultat": texte_rendu(output)})


def texte_rendu(sortie: object) -> object:
    """Ce que l'outil a rendu au modèle : le contenu du `ToolMessage`, y compris quand l'outil
    renvoie une `Command` qui met aussi à jour l'état (`reanalyser_media`)."""
    if isinstance(sortie, Command):
        messages = (sortie.update or {}).get("messages", [])
        return " ".join(str(m.content) for m in messages if isinstance(m, ToolMessage))
    if isinstance(sortie, ToolMessage):
        return sortie.content
    return sortie


async def jouer(graphe: GrapheReclamation, contexte: Contexte, cas: Cas) -> Passage:
    passage, outils = Passage(), OutilsAppeles()
    lu: JsonObject = {"reclamation": cas.reclamation, "analyses": []}
    debut = time.monotonic()
    try:
        async for mise_a_jour in graphe.astream(
            Entree(reclamation=cas.reclamation),
            context=contexte,
            config={"callbacks": [outils], "run_name": f"golden {cas.id}"},
            stream_mode="updates",
        ):
            for noeud, ecrit in mise_a_jour.items():
                passage.chemin.append(noeud)
                ecrit = ecrit or {}
                passage.cout_usd += ecrit.get("cout_usd", 0.0)
                passage.jetons += ecrit.get("jetons", 0)
                if "dossier" in ecrit:
                    passage.fiche = ecrit["dossier"].fiche
                lu["analyses"] += ecrit.get("analyses", [])
                if "commande" in ecrit:
                    lu["commande"] = ecrit["commande"]
    except Exception as error:  # le rapport compte l'échec, l'évaluation continue
        passage.erreur = f"{type(error).__name__}: {error}"[:300]
    passage.outils = outils.noms
    passage.entrees = {**preparer_lecture(lu), "outils_appeles": outils.resultats}
    passage.duree_s = time.monotonic() - debut
    return passage
