"""Justesse par champ et par langue, coût et délai, seuils du jalon (RG-M3 à RG-M5)."""

from collections import defaultdict
from dataclasses import dataclass
from statistics import mean

from agent_reclamation.evaluation.rejeu import Execution
from agent_reclamation.llm.cout import en_euros
from agent_reclamation.typage import JsonObject

CHAMPS = ("commande", "probleme", "demande", "emotion", "urgence", "langue_dominante")
SEUILS = {"commande": 0.95, "probleme": 0.85}
LANGUES = ("darija", "francais", "arabe")


def valeur(fiche: JsonObject | None, champ: str) -> str | tuple[str | None, str | None] | None:
    """« commande » juste = bon client identifié et bonne autre commande citée."""
    if fiche is None:
        return None
    if champ == "commande":
        return (fiche.get("client"), fiche.get("autre_commande"))
    return fiche.get(champ)


@dataclass(frozen=True)
class Bilan:
    modele: str
    justesse: dict[str, dict[str, float]]  # champ → langue → part juste
    nombre: dict[str, int]  # langue → réclamations
    cout_moyen_eur: float
    duree_moyenne_s: float
    echecs: int

    @property
    def seuil_atteint(self) -> bool:
        return all(
            self.justesse[champ].get(langue, 0.0) >= seuil
            for champ, seuil in SEUILS.items()
            for langue in self.nombre
        )


def mesurer(modele: str, executions: list[Execution], corrige: list[JsonObject]) -> Bilan:
    par_commande = {execution.commande: execution for execution in executions}
    justes: dict[str, dict[str, list[bool]]] = defaultdict(lambda: defaultdict(list))
    nombre: dict[str, int] = defaultdict(int)
    for attendu in corrige:
        execution = par_commande.get(attendu["commande"])
        fiche = execution.fiche if execution else None
        langue = attendu["langue"]
        nombre[langue] += 1
        for champ in CHAMPS:
            justes[champ][langue].append(valeur(fiche, champ) == valeur(attendu["fiche"], champ))
    return Bilan(
        modele=modele,
        justesse={c: {lang: mean(v) for lang, v in par.items()} for c, par in justes.items()},
        nombre=dict(nombre),
        cout_moyen_eur=en_euros(mean(e.cout_usd for e in executions)) if executions else 0.0,
        duree_moyenne_s=mean(e.duree_secondes for e in executions) if executions else 0.0,
        echecs=sum(1 for e in executions if e.erreur),
    )


def rapport_markdown(bilans: list[Bilan], date: str) -> str:
    lignes = [f"# Mesure de la compréhension — {date}", ""]
    langues = [lang for lang in LANGUES if any(lang in b.nombre for b in bilans)]
    for bilan in bilans:
        seuil = "atteint" if bilan.seuil_atteint else "NON atteint"
        effectifs = ", ".join(f"{lang} {bilan.nombre[lang]}" for lang in langues)
        lignes += [
            f"## {bilan.modele}",
            "",
            f"- Réclamations : {effectifs} ; échecs : {bilan.echecs}",
            f"- Coût moyen : {bilan.cout_moyen_eur:.4f} € ; délai moyen : "
            f"{bilan.duree_moyenne_s:.1f} s",
            f"- Seuil (commande ≥ 95 %, problème ≥ 85 % par langue) : **{seuil}**",
            "",
            "| Champ | " + " | ".join(langues) + " |",
            "|---|" + "---|" * len(langues),
        ]
        for champ in CHAMPS:
            cellules = [f"{bilan.justesse[champ].get(lang, 0.0):.0%}" for lang in langues]
            lignes.append(f"| {champ} | " + " | ".join(cellules) + " |")
        lignes.append("")
    return "\n".join(lignes)
