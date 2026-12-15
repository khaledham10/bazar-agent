"""Scores d'une évaluation (RG-E6 à RG-E10) : majorité par vérification, scores du jeu,
seuils, cas critiques."""

from dataclasses import dataclass, field
from pathlib import Path
from statistics import mean

import yaml

from agent_reclamation.evaluation.execution import Passage
from agent_reclamation.evaluation.golden import Cas
from agent_reclamation.evaluation.juge import AvisJuge
from agent_reclamation.evaluation.verifications import CHAMPS, champs, chemin, outils

SEUILS = Path("eval/seuils.yaml")


@dataclass(frozen=True)
class Seuils:
    passages: int
    champs: float
    outils: float
    chemin: float
    juge: float

    @classmethod
    def lire(cls, chemin_fichier: Path = SEUILS) -> "Seuils":
        return cls(**yaml.safe_load(chemin_fichier.read_text(encoding="utf-8")))


@dataclass
class ResultatCas:
    cas: Cas
    passages: list[Passage]
    avis: list[AvisJuge | None]
    champs: dict[str, int] = field(default_factory=dict)
    """Champ → nombre de passages justes."""
    outils: int = 0
    chemin: int = 0
    juge: int = 0

    @property
    def majorite(self) -> int:
        return len(self.passages) // 2 + 1

    def reussi(self, combien: int) -> bool:
        return combien >= self.majorite

    @property
    def champs_reussis(self) -> int:
        return sum(self.reussi(n) for n in self.champs.values())

    @property
    def tout_reussi(self) -> bool:
        return (
            self.champs_reussis == len(CHAMPS)
            and self.reussi(self.outils)
            and self.reussi(self.chemin)
            and self.reussi(self.juge)
        )

    def rates(self) -> list[str]:
        """Ce qui a raté, avec les valeurs produites, pour le rapport."""
        rates = []
        for nom, n in self.champs.items():
            if not self.reussi(n):
                vus = sorted({valeur(p, nom) for p in self.passages})
                rates.append(f"{nom} : {n}/{len(self.passages)} (produit {', '.join(vus)})")
        if not self.reussi(self.outils):
            vus = {", ".join(p.outils) or "aucun" for p in self.passages}
            rates.append(
                f"outils : {self.outils}/{len(self.passages)} (appelés : {' | '.join(vus)})"
            )
        if not self.reussi(self.chemin):
            erreurs = {p.erreur for p in self.passages if p.erreur}
            rates.append(f"chemin : {self.chemin}/{len(self.passages)} {' '.join(erreurs)}".strip())
        if not self.reussi(self.juge):
            raisons = {a.raison for a in self.avis if a and not a.reussi}
            rates.append(f"juge : {self.juge}/{len(self.passages)} — {' / '.join(raisons)}")
        return rates


def valeur(passage: Passage, champ: str) -> str:
    if passage.fiche is None:
        return "échec"
    if champ == "incoherence":
        return "oui" if passage.fiche.incoherences else "non"
    return str(getattr(passage.fiche, champ))


def resultat_cas(cas: Cas, passages: list[Passage], avis: list[AvisJuge | None]) -> ResultatCas:
    resultat = ResultatCas(cas, passages, avis)
    justes = [champs(p, cas.attendu) for p in passages]
    resultat.champs = {nom: sum(j[nom] for j in justes) for nom in CHAMPS}
    resultat.outils = sum(outils(p, cas.attendu) for p in passages)
    resultat.chemin = sum(chemin(p, cas.attendu) for p in passages)
    resultat.juge = sum(bool(a and a.reussi) for a in avis)
    return resultat


@dataclass
class Evaluation:
    modele: str
    commit: str
    seuils: Seuils
    cas: list[ResultatCas]

    @property
    def scores(self) -> dict[str, float]:
        n = len(self.cas)
        return {
            "champs": sum(c.champs_reussis for c in self.cas) / (n * len(CHAMPS)),
            "outils": sum(c.reussi(c.outils) for c in self.cas) / n,
            "chemin": sum(c.reussi(c.chemin) for c in self.cas) / n,
            "juge": sum(c.reussi(c.juge) for c in self.cas) / n,
        }

    @property
    def critiques_rates(self) -> list[str]:
        return [c.cas.id for c in self.cas if c.cas.critique and not c.tout_reussi]

    @property
    def sous_le_seuil(self) -> list[str]:
        return [nom for nom, score in self.scores.items() if score < getattr(self.seuils, nom)]

    @property
    def reussie(self) -> bool:
        return not self.sous_le_seuil and not self.critiques_rates

    @property
    def cout_moyen_usd(self) -> float:
        return mean(p.cout_usd for c in self.cas for p in c.passages)

    @property
    def jetons_moyens(self) -> float:
        return mean(p.jetons for c in self.cas for p in c.passages)

    @property
    def duree_moyenne_s(self) -> float:
        return mean(p.duree_s for c in self.cas for p in c.passages)
