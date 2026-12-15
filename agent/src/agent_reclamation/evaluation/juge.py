"""Juge avec référence (RG-E5) : un autre modèle que l'agent compare le texte de la fiche au
critère attendu du cas. Il remplit des cases ; le verdict est décidé par le code."""

import json

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from agent_reclamation.modeles.fiche import Fiche
from agent_reclamation.typage import JsonObject

CONSIGNE = (
    "Tu évalues la fiche d'une réclamation client rédigée par un agent. Tu reçois le CRITÈRE "
    "ATTENDU, écrit par un humain qui connaît la vérité (y compris le contenu des vocaux, photos "
    "et vidéos), les ENTRÉES DE L'AGENT (commande, back-office, analyses des messages, résultats "
    "de ses outils) et le texte qu'il a produit. Le critère prime sur les entrées en cas de "
    "désaccord. Juge le fond, jamais le style, la longueur ni le choix des mots ; un synonyme ou "
    "une reformulation vaut l'original. "
    "`couvre_le_critere` : le résumé français dit-il les faits essentiels du critère (le "
    "problème, l'objet concerné, la demande du client, les montants ou numéros cités, ce que "
    "montre un média quand le critère le mentionne) ? Un détail secondaire absent (qualificatif "
    "de l'article) ne compte pas comme manquant. `invention` : le texte affirme-t-il un fait "
    "contraire au critère, ou absent à la fois du critère et des entrées (montant, article, "
    "demande, urgence, motif prêté au client, remboursement dû…) ? `darija_fidele` : le résumé "
    "en darija dit-il la même chose que le français ? `incoherences_conformes` : si une "
    "incohérence est attendue, la liste la signale ; sinon, elle est vide ou ne signale que des "
    "écarts mineurs qui ne contredisent pas le critère."
)


class AvisJuge(BaseModel):
    couvre_le_critere: bool
    points_manquants: list[str] = Field(default_factory=list)
    invention: bool
    darija_fidele: bool
    incoherences_conformes: bool
    raison: str = Field(description="Une phrase qui explique l'avis.")

    @property
    def reussi(self) -> bool:
        """La règle du verdict est dans le code, pas dans le juge."""
        return (
            self.couvre_le_critere
            and not self.invention
            and self.darija_fidele
            and self.incoherences_conformes
        )


def entree(fiche: Fiche, critere: str, incoherence_attendue: bool, entrees: JsonObject) -> str:
    return (
        f"CRITÈRE ATTENDU : {critere}\n"
        f"INCOHÉRENCE ATTENDUE : {'oui' if incoherence_attendue else 'non'}\n\n"
        f"ENTRÉES DE L'AGENT :\n{json.dumps(entrees, ensure_ascii=False, indent=1)}\n\n"
        f"PRODUIT PAR L'AGENT :\n"
        f"resume_fr : {fiche.resume_fr}\n"
        f"resume_darija : {fiche.resume_darija}\n"
        f"incoherences : {fiche.incoherences}"
    )


class Juge:
    def __init__(self, modele: BaseChatModel) -> None:
        self._modele = modele.with_structured_output(AvisJuge)

    async def juger(
        self, fiche: Fiche, critere: str, incoherence_attendue: bool, entrees: JsonObject
    ) -> AvisJuge:
        avis = await self._modele.ainvoke(
            [
                SystemMessage(CONSIGNE),
                HumanMessage(entree(fiche, critere, incoherence_attendue, entrees)),
            ]
        )
        return AvisJuge.model_validate(avis)
