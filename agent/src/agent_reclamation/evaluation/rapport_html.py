"""Rapport HTML autonome d'une ou plusieurs évaluations (RG-E11, RG-E13)."""

import json
from datetime import UTC, datetime
from html import escape

from agent_reclamation.evaluation.execution import Passage
from agent_reclamation.evaluation.juge import CONSIGNE, AvisJuge
from agent_reclamation.evaluation.scores import Evaluation, ResultatCas
from agent_reclamation.llm.cout import en_euros

STYLE = """
body{font:15px/1.5 system-ui,sans-serif;max-width:1100px;margin:2rem auto;padding:0 1rem}
h1{font-size:1.5rem}h2{font-size:1.15rem;margin-top:2rem}
table{border-collapse:collapse;width:100%;margin:.5rem 0}
th,td{border-bottom:1px solid #e5e5ea;padding:.4rem .6rem;text-align:left;vertical-align:top}
th{background:#f5f5f7;font-weight:600}.ok{color:#1a7f37;font-weight:600}.ko{color:#c62828;font-weight:600}
.badge{display:inline-block;padding:.15rem .6rem;border-radius:1rem;color:#fff;font-weight:600}
.vert{background:#1a7f37}.rouge{background:#c62828}.gris{color:#6e6e73;font-size:.9rem}
details{border:1px solid #e5e5ea;border-radius:.5rem;padding:.4rem .8rem;margin:.4rem 0}
summary{cursor:pointer;font-weight:600}
.bloc{background:#f5f5f7;padding:.5rem .8rem;border-radius:.4rem;white-space:pre-wrap}
"""


VERDICT = {True: "<span class=ok>réussie</span>", False: "<span class=ko>échec</span>"}


def pourcent(x: float) -> str:
    return f"{x * 100:.0f} %"


def etat(ok: bool) -> str:
    return '<span class="ok">✓</span>' if ok else '<span class="ko">✗</span>'


def recommandation(evaluations: list[Evaluation]) -> Evaluation | None:
    """Le modèle le moins cher qui réussit l'évaluation (RG-E13)."""
    reussies = [e for e in evaluations if e.reussie]
    return min(reussies, key=lambda e: e.cout_moyen_usd) if reussies else None


def tableau_comparaison(evaluations: list[Evaluation]) -> str:
    lignes = "".join(
        f"<tr><td><b>{escape(e.modele)}</b></td>"
        + "".join(
            f"<td>{pourcent(s)} {etat(s >= getattr(e.seuils, nom))}</td>"
            for nom, s in e.scores.items()
        )
        + f"<td>{etat(not e.critiques_rates)}</td>"
        + f"<td>{en_euros(e.cout_moyen_usd) * 100:.2f} c€</td>"
        + f"<td>{e.jetons_moyens:,.0f}</td><td>{e.duree_moyenne_s:.0f} s</td>"
        + f"<td>{VERDICT[e.reussie]}</td>"
        + "</tr>"
        for e in evaluations
    )
    s = evaluations[0].seuils
    return (
        "<table><tr><th>Modèle</th>"
        f"<th>Champs (≥ {pourcent(s.champs)})</th><th>Outils (≥ {pourcent(s.outils)})</th>"
        f"<th>Chemin (≥ {pourcent(s.chemin)})</th><th>Juge (≥ {pourcent(s.juge)})</th>"
        "<th>Cas critiques</th><th>Coût / réclamation</th><th>Jetons / réclamation</th>"
        f"<th>Délai</th><th>Évaluation</th></tr>{lignes}</table>"
    )


def detail(evaluation: Evaluation) -> str:
    lignes = []
    for r in evaluation.cas:
        rates = r.rates()
        critique = " ⚠️ critique" if r.cas.critique else ""
        ce_qui_rate = "<br>".join(escape(x) for x in rates) or '<span class="ok">tout réussi</span>'
        lignes.append(
            f"<tr><td><b>{escape(r.cas.id)}</b>{critique}"
            f"<div class=gris>{escape(r.cas.piege)}</div></td>"
            f"<td>{r.champs_reussis}/7</td><td>{etat(r.reussi(r.outils))}</td>"
            f"<td>{etat(r.reussi(r.chemin))}</td><td>{etat(r.reussi(r.juge))}</td>"
            f"<td>{ce_qui_rate}</td></tr>"
        )
    return (
        f"<h2>Détail par cas — {escape(evaluation.modele)}</h2>"
        "<table><tr><th>Cas</th><th>Champs</th><th>Outils</th><th>Chemin</th><th>Juge</th>"
        f"<th>Ce qui a raté</th></tr>{''.join(lignes)}</table>"
    )


def liste(elements: list[str]) -> str:
    if not elements:
        return "<i>aucune</i>"
    return "<ul>" + "".join(f"<li>{escape(e)}</li>" for e in elements) + "</ul>"


def recu_par_le_juge(passage: Passage) -> str:
    fiche = passage.fiche
    if fiche is None:
        return f"<p class=ko>Pas de fiche : {escape(passage.erreur or 'échec')}</p>"
    return (
        "<details><summary>Entrées de l'agent</summary><div class=bloc>"
        f"{escape(json.dumps(passage.entrees, ensure_ascii=False, indent=1))}</div></details>"
        f"<p><b>resume_fr</b></p><div class=bloc>{escape(fiche.resume_fr)}</div>"
        f"<p><b>resume_darija</b></p><div class=bloc dir=rtl>{escape(fiche.resume_darija)}</div>"
        f"<p><b>incoherences</b></p>{liste(fiche.incoherences)}"
    )


def reponse_du_juge(avis: AvisJuge | None) -> str:
    if avis is None:
        return "<p class=ko>Pas d'avis (juge en panne ou pas de fiche) : compté comme un échec.</p>"
    cases = (
        ("couvre_le_critere", avis.couvre_le_critere, True),
        ("invention", avis.invention, False),
        ("darija_fidele", avis.darija_fidele, True),
        ("incoherences_conformes", avis.incoherences_conformes, True),
    )
    lignes = "".join(
        f"<tr><td>{nom}</td><td>{'oui' if valeur else 'non'}</td>"
        f"<td>{etat(valeur == attendu)}</td></tr>"
        for nom, valeur, attendu in cases
    )
    return (
        "<table><tr><th>Case</th><th>Réponse</th><th>Bonne ?</th></tr>"
        f"{lignes}</table><p><b>points_manquants</b></p>{liste(avis.points_manquants)}"
        f"<p><b>raison</b> : {escape(avis.raison)}</p>"
        f"<p>Passage {VERDICT[avis.reussi].replace('réussie', 'réussi')}</p>"
    )


def echanges_cas(resultat: ResultatCas) -> str:
    attendu = resultat.cas.attendu
    passages = "".join(
        f"<h3>Passage {i}</h3><table><tr><th>Reçu (texte de l'agent)</th>"
        f"<th>Répondu par le juge</th></tr><tr><td>{recu_par_le_juge(p)}</td>"
        f"<td>{reponse_du_juge(a)}</td></tr></table>"
        for i, (p, a) in enumerate(zip(resultat.passages, resultat.avis, strict=True), 1)
    )
    return (
        f"<details><summary>{escape(resultat.cas.id)} — juge "
        f"{resultat.juge}/{len(resultat.passages)} {etat(resultat.reussi(resultat.juge))}</summary>"
        f"<p><b>Critère attendu</b></p><div class=bloc>{escape(attendu.juge)}</div>"
        f"<p><b>Incohérence attendue</b> : {'oui' if attendu.incoherence else 'non'}</p>"
        f"{passages}</details>"
    )


def echanges_juge(evaluation: Evaluation) -> str:
    """Ce que le juge a reçu et répondu, passage par passage : de quoi le calibrer."""
    return (
        f"<h2>Juge : reçu et répondu — {escape(evaluation.modele)}</h2>"
        f"<details><summary>Consigne du juge</summary><div class=bloc>{escape(CONSIGNE)}</div>"
        "</details>" + "".join(echanges_cas(r) for r in evaluation.cas)
    )


def rapport(evaluations: list[Evaluation], titre: str) -> str:
    premiere = evaluations[0]
    if len(evaluations) == 1:
        conclusion = (
            '<span class="badge vert">Évaluation réussie : déploiement autorisé</span>'
            if premiere.reussie
            else '<span class="badge rouge">Évaluation en échec : déploiement bloqué</span>'
        )
    else:
        meilleur = recommandation(evaluations)
        conclusion = (
            f'<span class="badge vert">Recommandé : {escape(meilleur.modele)}</span> '
            "le moins cher qui réussit l'évaluation"
            if meilleur
            else '<span class="badge rouge">Aucun modèle ne réussit l\'évaluation</span>'
        )
    raisons = ""
    if len(evaluations) == 1 and not premiere.reussie:
        raisons = (
            f"<p>Sous le seuil : {', '.join(premiere.sous_le_seuil) or 'aucun'} · "
            f"cas critiques ratés : {', '.join(premiere.critiques_rates) or 'aucun'}</p>"
        )
    date = datetime.now(UTC).strftime("%d/%m/%Y %H:%M UTC")
    return (
        f"<!DOCTYPE html><html lang=fr><head><meta charset=utf-8><title>{escape(titre)}</title>"
        f"<style>{STYLE}</style></head><body><h1>{escape(titre)}</h1>"
        f"<p class=gris>Commit {escape(premiere.commit)} · {len(premiere.cas)} cas, "
        f"{premiere.seuils.passages} passages chacun · {date}</p><p>{conclusion}</p>{raisons}"
        f"{tableau_comparaison(evaluations)}"
        f"{''.join(detail(e) + echanges_juge(e) for e in evaluations)}"
        "</body></html>"
    )
