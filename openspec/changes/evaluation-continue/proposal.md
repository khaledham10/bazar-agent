# Proposal

## Besoin

Rien n'empêche aujourd'hui une consigne ou un modèle moins bons d'arriver en production, et le
choix du modèle n'est pas mesuré. Jalon 5 : « une modification qui dégrade la qualité est
bloquée automatiquement » ; et connaître le meilleur rapport qualité / prix / jetons.

## Ce qui change

- **Golden set** de 11 réclamations piégées (`eval/golden/`) : fautes, arabizi, vocaux,
  photos, vidéo, injection, contradiction, autre commande, commande introuvable ; médias
  générés (Gemini image et voix), réponses attendues et critère du juge par cas.
- **Évaluation** : chaque cas joué 3 fois ; champs, outils, chemin vérifiés par le code ; résumé
  et incohérences par un juge LLM avec référence ; scores et seuils versionnés.
- **Barrière dans le pipeline** : étape `evaluation` avant l'image ; sous les seuils, rien
  n'est déployé.
- **Comparaison des modèles chaque soir à 18 h** : le modèle de production et des candidats,
  rapport qualité / coût / jetons / délai avec recommandation ; aucun changement automatique.
- **Rapport HTML** de chaque évaluation, lien affiché dans le job Cloud Build.

## Hors périmètre

- Évaluation en ligne sur les traces de prod, juge multimodal.
- Expériences LangSmith (le rapport HTML suffit pour l'instant).
- Changement de modèle automatique.

## Capabilities

### New Capabilities
- `evaluation`: golden set, calcul des scores, barrière de déploiement, comparaison des modèles.

### Modified Capabilities

## Impact

- Code : `evaluation/` (jeu, vérifications, juge, scores, rapport HTML), `eval/golden/`,
  `eval/seuils.yaml`, `eval/candidats.yaml` ; `cloudbuild.yaml` (étape `evaluation`),
  `cloudbuild-comparaison.yaml`.
- GCP : bucket `…-agent-evaluation` (médias du golden set, rapports) ; droits Vertex AI du
  compte du pipeline ; déclencheur manuel et Cloud Scheduler 18 h (Europe/Paris).
- Coût : ~0,30 $ par push, ~1 $ par soir.
