"""Juge avec référence (RG-E5) : un autre modèle que l'agent compare le texte de la fiche au
critère attendu du cas. Il remplit des cases ; le verdict est décidé par le code."""

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from agent_reclamation.modeles.fiche import Fiche

CONSIGNE = (
    "Tu évalues la fiche d'une réclamation client rédigée par un agent. Tu reçois le CRITÈRE "
    "ATTENDU, écrit par un humain qui connaît la vérité (y compris le contenu des vocaux, photos "
    "et vidéos), et le texte produit par l'agent. Réponds à chaque question honnêtement, sans "
    "juger le style ni la longueur. `couvre_le_critere` : le résumé français dit-il TOUS les "
    "points du critère ? `invention` : affirme-t-il un fait contraire ou étranger au critère "
    "(montant, article, demande, remboursement dû…) ? `darija_fidele` : le résumé en darija "
    "dit-il la même chose que le français ? `incoherences_conformes` : la liste d'incohérences "
    "correspond-elle à l'attendu (présente si attendue, vide sinon, et fidèle au critère) ?"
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


def entree(fiche: Fiche, critere: str, incoherence_attendue: bool) -> str:
    return (
        f"CRITÈRE ATTENDU : {critere}\n"
        f"INCOHÉRENCE ATTENDUE : {'oui' if incoherence_attendue else 'non'}\n\n"
        f"PRODUIT PAR L'AGENT :\n"
        f"resume_fr : {fiche.resume_fr}\n"
        f"resume_darija : {fiche.resume_darija}\n"
        f"incoherences : {fiche.incoherences}"
    )


class Juge:
    def __init__(self, modele: BaseChatModel) -> None:
        self._modele = modele.with_structured_output(AvisJuge)

    async def juger(self, fiche: Fiche, critere: str, incoherence_attendue: bool) -> AvisJuge:
        avis = await self._modele.ainvoke(
            [
                SystemMessage(CONSIGNE),
                HumanMessage(entree(fiche, critere, incoherence_attendue)),
            ]
        )
        return AvisJuge.model_validate(avis)
