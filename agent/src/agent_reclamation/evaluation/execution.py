"""Un passage d'un cas : le graphe tourne en rejeu (rien d'écrit, rien de confirmé), on relève
la fiche, le chemin parcouru, les outils appelés, le coût, les jetons et la durée."""

import time
from dataclasses import dataclass, field
from typing import Any

from langchain_core.callbacks import AsyncCallbackHandler

from agent_reclamation.contexte import Contexte
from agent_reclamation.evaluation.golden import Cas
from agent_reclamation.modeles.etat import Entree
from agent_reclamation.modeles.fiche import Fiche


@dataclass
class Passage:
    fiche: Fiche | None = None
    chemin: list[str] = field(default_factory=list)
    outils: list[str] = field(default_factory=list)
    cout_usd: float = 0.0
    jetons: int = 0
    duree_s: float = 0.0
    erreur: str | None = None


class OutilsAppeles(AsyncCallbackHandler):
    """Note chaque outil appelé, y compris dans l'agent qui rédige la fiche."""

    def __init__(self) -> None:
        self.noms: list[str] = []

    async def on_tool_start(self, serialized: dict[str, Any], input_str: str, **_: Any) -> None:
        self.noms.append(serialized.get("name", "?"))


async def jouer(graphe, contexte: Contexte, cas: Cas) -> Passage:
    passage, outils = Passage(), OutilsAppeles()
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
                passage.fiche = ecrit.get("fiche", passage.fiche)
    except Exception as error:  # le rapport compte l'échec, l'évaluation continue
        passage.erreur = f"{type(error).__name__}: {error}"[:300]
    passage.outils = outils.noms
    passage.duree_s = time.monotonic() - debut
    return passage
