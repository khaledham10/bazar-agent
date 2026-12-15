# Conception technique

## Contexte

- `bazar-eval` existe (rejeu sans effet de bord, comparaison de champs) ; aucun corrigé.
- Pipeline Cloud Build (change `versions-pipeline`) : qualité → image → publication →
  déploiement ; compte `agent-pipeline`.
- Premier passage du golden set (Flash) : champs 83 %, cas 09 raté (demande et émotion ne
  suivent pas le dernier message), cas 11 instable.

## Architecture

```mermaid
flowchart LR
    P[push main] --> Q[qualite] --> E[evaluation<br/>11 cas × 3 + juge] -->|seuils OK| I[image] --> D[deploiement]
    E -->|sous les seuils| X[arrêt]
    E --> H[(rapport HTML<br/>bucket evaluation)]
    S[Cloud Scheduler 18 h] --> C[comparaison<br/>prod + candidats] --> H
```

## Décisions

- **Golden set** `eval/golden/cas.json` : par cas, réclamation, valeurs acceptées par champ,
  outils, chemin, critère du juge, `critique`. Médias dans le dépôt et dans
  `gs://…-agent-evaluation/golden/` (sans expiration). Cas synthétiques assumés (voix et images
  générées) ; les vraies conversations du chat s'y ajouteront.
- **Exécution** : même graphe, contexte de rejeu (rien d'écrit, rien de confirmé) ; chemin lu
  par `astream(stream_mode="updates")`, outils (et leurs résultats) par un callback
  `on_tool_start`/`on_tool_end` ; entrées de l'agent (dossier lu par `rediger_fiche` + résultats
  des outils) relevées pour le juge.
- **Juge** : Gemini 3 Flash (préversion ; Pro écarté pour son coût, région `global`), autre génération que l'agent
  (Gemini 2.5) ; température 0, sortie structurée (`couvre_le_critere`,
  `points_manquants`, `invention`, `darija_fidele`, `incoherences_conformes`, `raison`) ; reçoit
  le critère, les entrées de l'agent (texte, pas les médias) et les textes de la fiche ; le
  critère prime sur les entrées. Invention = fait contraire au critère ou absent du critère et
  des entrées. Calibré une fois contre les verdicts de l'utilisateur (≥ 10/11 d'accord).
- **Seuils** `eval/seuils.yaml` ; champs à 80 % au départ (premier passage 83 %), remontés par
  commit. Cas critiques : 04, 06, 07, 08.
- **Pipeline** : étape `evaluation` après `qualite` ; code de sortie 1 sous les seuils.
  Compte `agent-pipeline` + `aiplatform.user`, lecture/écriture du bucket d'évaluation.
- **Rapport HTML** autonome (sans dépendance) : tableau des scores, cas ratés avec raison,
  coût, jetons, délai ; écrit dans `gs://…-agent-evaluation/rapports/<commit>/`, lien affiché
  dans les logs du job.
- **Comparaison du soir** : `cloudbuild-comparaison.yaml` sur un déclencheur manuel, lancé par
  Cloud Scheduler à 18 h (Europe/Paris) ; candidats dans `eval/candidats.yaml` ; rapport avec
  un tableau par modèle et la recommandation. Écarté : bascule automatique du modèle.

## Risques / Compromis

- [Cas synthétiques, voix générées] → moins réalistes que de vrais vocaux ; complétés par des
  conversations réelles.
- [Juge LLM qui se trompe] → calibration, règle de verdict appliquée par le code.
- [Juge en préversion, servi en `global` (hors UE possible)] → jeu synthétique, sans donnée
  client ; repasser sur une version stable dès qu'elle existe.
- [Pipeline plus long (~5 min) et payant] → accepté ; 3 passages en parallèle.
