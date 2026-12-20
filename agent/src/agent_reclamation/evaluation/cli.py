"""`bazar-eval` : gabarit du corrigé, rejeu du jeu de référence et rapport.

bazar-eval gabarit [COMMANDE ...]           → eval/corrige.yaml, à corriger à la main
bazar-eval rejeu --modeles M1 M2            → eval/rapports/<date>.md (+ fiches produites)
bazar-eval golden [--modeles M ...]         → golden set joué, jugé, noté ; rapport HTML et verdict
"""

import argparse
import asyncio
import json
import os
from datetime import date
from pathlib import Path

import httpx
import yaml
from google.cloud import firestore

from agent_reclamation.config import Reglages
from agent_reclamation.contexte import Contexte
from agent_reclamation.evaluation import campagne, golden, rapport_html
from agent_reclamation.evaluation.mesure import CHAMPS, mesurer, rapport_markdown
from agent_reclamation.evaluation.rejeu import Execution, HistoriqueChat, ReclamationsRejeu, rejouer
from agent_reclamation.evaluation.scores import Seuils
from agent_reclamation.graphe.construction import construire_graphe
from agent_reclamation.llm import clients
from agent_reclamation.modeles.reclamation import Reclamation
from agent_reclamation.modeles.version import Version
from agent_reclamation.typage import JsonObject

DOSSIER = Path(os.environ.get("BAZAR_EVAL_DIR", "eval"))
CORRIGE = DOSSIER / "corrige.yaml"
BACK_OFFICE = os.environ.get(
    "BAZAR_BACKOFFICE_URL", "https://bazar-ecom-418465047217.europe-west1.run.app"
)
CONCURRENCE = 4


def main() -> None:
    parser = argparse.ArgumentParser(prog="bazar-eval")
    commandes = parser.add_subparsers(dest="commande", required=True)
    gabarit = commandes.add_parser("gabarit", help="pré-remplit le corrigé")
    gabarit.add_argument("reclamations", nargs="*", help="n° de commande (toutes par défaut)")
    gabarit.add_argument("--modele", default="gemini-2.5-flash")
    gabarit.add_argument("--ecraser", action="store_true")
    rejeu = commandes.add_parser("rejeu", help="rejoue le corrigé et écrit le rapport")
    rejeu.add_argument("--modeles", nargs="+", default=["gemini-2.5-flash", "gemini-2.5-pro"])
    golden = commandes.add_parser("golden", help="évalue le golden set (barrière ou comparaison)")
    golden.add_argument("--modeles", nargs="+", help="défaut : le modèle de production")
    golden.add_argument("--candidats", type=Path, help="fichier YAML de modèles à comparer")
    golden.add_argument("--sortie", type=Path, default=DOSSIER / "rapport-golden")
    arguments = parser.parse_args()

    reglages = Reglages.depuis_environnement()
    if arguments.commande == "gabarit":
        asyncio.run(
            creer_gabarit(reglages, arguments.reclamations, arguments.modele, arguments.ecraser)
        )
    elif arguments.commande == "golden":
        modeles = arguments.modeles or [reglages.modele]
        if arguments.candidats:
            candidats = yaml.safe_load(arguments.candidats.read_text(encoding="utf-8"))
            modeles = list(dict.fromkeys([reglages.modele, *candidats]))
        asyncio.run(lancer_golden(reglages, modeles, arguments.sortie))
    else:
        asyncio.run(lancer_rejeu(reglages, arguments.modeles))


async def lancer_golden(reglages: Reglages, modeles: list[str], sortie: Path) -> None:
    """Écrit `rapport.html` et `verdict` (`reussie` ou `echec`, pour le premier modèle) : le
    pipeline publie le rapport puis s'arrête si le verdict est un échec."""
    cas, seuils, juge = golden.charger(), Seuils.lire(), campagne.juge(reglages)
    evaluations = []
    for modele in modeles:
        contexte = campagne.contexte_evaluation(reglages, modele, BACK_OFFICE)
        evaluation = await campagne.evaluer(contexte, juge, cas, seuils)
        evaluations.append(evaluation)
        scores = " · ".join(f"{nom} {s:.0%}" for nom, s in evaluation.scores.items())
        print(f"{modele} : {scores} · {'réussie' if evaluation.reussie else 'ÉCHEC'}")
    titre = "Barrière de qualité" if len(modeles) == 1 else "Comparaison des modèles"
    sortie.mkdir(parents=True, exist_ok=True)
    (sortie / "rapport.html").write_text(rapport_html.rapport(evaluations, titre), encoding="utf-8")
    (sortie / "verdict").write_text("reussie" if evaluations[0].reussie else "echec")
    print(f"Rapport : {sortie / 'rapport.html'}")


async def produire(
    reglages: Reglages, modele: str, reclamations: list[Reclamation]
) -> list[Execution]:
    rejeu = ReclamationsRejeu(httpx.Client(timeout=10), BACK_OFFICE)
    graphe = construire_graphe()
    contexte = contexte_rejeu(reglages, modele, rejeu)
    limite = asyncio.Semaphore(CONCURRENCE)

    async def une(reclamation: Reclamation) -> Execution:
        async with limite:
            return await rejouer(graphe, contexte, reclamation)

    return await asyncio.gather(*(une(r) for r in reclamations))


def contexte_rejeu(reglages: Reglages, modele: str, rejeu: ReclamationsRejeu) -> Contexte:
    return Contexte(
        reclamations=rejeu,
        analyseur=clients.analyseur(reglages, modele),
        modele_chat=clients.modele_chat(reglages, modele),
        version=Version(commit=reglages.commit, modele=modele),
        max_tours=reglages.max_tours,
    )


async def creer_gabarit(
    reglages: Reglages, reclamations: list[str], modele: str, ecraser: bool
) -> None:
    if CORRIGE.exists() and not ecraser:
        raise SystemExit(f"{CORRIGE} existe déjà : --ecraser pour le remplacer")
    historique = HistoriqueChat(firestore.Client(project=reglages.project_id))
    lues = [historique.reclamation(c) for c in reclamations or historique.commandes()]
    executions = await produire(reglages, modele, [r for r in lues if r.messages])
    entrees = [entree_gabarit(e) for e in executions]
    DOSSIER.mkdir(parents=True, exist_ok=True)
    entete = (
        "# Corrigé du jeu de référence — pré-rempli par l'agent, À CORRIGER À LA MAIN.\n"
        "# `langue` : langue de la réclamation (darija, francais, arabe).\n"
        "# `fiche` : valeurs attendues ; les résumés ne sont pas notés.\n"
    )
    contenu = yaml.safe_dump(entrees, allow_unicode=True, sort_keys=False)
    CORRIGE.write_text(entete + contenu, encoding="utf-8")
    print(f"{len(entrees)} réclamations dans {CORRIGE}")


def entree_gabarit(execution: Execution) -> JsonObject:
    fiche = execution.fiche or {}
    attendu = {champ: fiche.get(champ) for champ in CHAMPS if champ != "commande"}
    attendu |= {"client": fiche.get("client"), "autre_commande": fiche.get("autre_commande")}
    return {
        "commande": execution.commande,
        "langue": fiche.get("langue_dominante"),
        "fiche": attendu,
        "pour_relire": {"resume_fr": fiche.get("resume_fr"), "erreur": execution.erreur},
    }


async def lancer_rejeu(reglages: Reglages, modeles: list[str]) -> None:
    corrige = yaml.safe_load(CORRIGE.read_text(encoding="utf-8"))
    historique = HistoriqueChat(firestore.Client(project=reglages.project_id))
    lues = [historique.reclamation(entree["commande"]) for entree in corrige]
    jour = date.today().isoformat()
    sorties = DOSSIER / "rapports"
    sorties.mkdir(parents=True, exist_ok=True)
    bilans = []
    for modele in modeles:
        executions = await produire(reglages, modele, lues)
        fiches = sorties / f"{jour}-{modele}.json"
        fiches.write_text(
            json.dumps([e.to_json() for e in executions], ensure_ascii=False, indent=1)
        )
        bilans.append(mesurer(modele, executions, corrige))
    rapport = sorties / f"{jour}.md"
    rapport.write_text(rapport_markdown(bilans, jour), encoding="utf-8")
    print(rapport.read_text(encoding="utf-8"))
