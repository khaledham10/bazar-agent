"""Golden set : réclamations piégées et ce qu'on attend de l'agent pour chacune."""

from pathlib import Path

from pydantic import BaseModel, TypeAdapter

from agent_reclamation.modeles.reclamation import Reclamation
from agent_reclamation.modeles.valeurs import Demande, Emotion, Langue, Probleme, Urgence

GOLDEN = Path("eval/golden/cas.json")


class Attendu(BaseModel):
    """Valeurs acceptées par champ (plusieurs quand le cas est ambigu), outils, chemin, critère
    du juge."""

    probleme: list[Probleme]
    demande: list[Demande]
    langue_dominante: list[Langue]
    emotion: list[Emotion]
    urgence: list[Urgence]
    autre_commande: str | None
    outils: list[str]
    """Outils obligatoires."""
    outils_permis: list[str] = []
    """Outils que l'agent peut appeler ou non sans rater le cas (ex. une ré-analyse prudente)."""
    incoherence: bool
    instructions_detectees: bool = False
    chemin: list[str]
    juge: str


class Cas(BaseModel):
    id: str
    piege: str
    critique: bool = False
    """Un cas critique doit réussir toutes ses vérifications (RG-E9)."""
    reclamation: Reclamation
    attendu: Attendu


def charger(chemin: Path = GOLDEN) -> list[Cas]:
    return TypeAdapter(list[Cas]).validate_json(chemin.read_bytes())
