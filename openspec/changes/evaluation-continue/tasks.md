# Tâches

## 1. Golden set

- [x] 1.1 11 cas piégés, médias générés, premier passage (champs 83 %)
- [x] 1.2 Bucket `…-agent-evaluation` (Terraform), médias déplacés ; réponses attendues validées par l'utilisateur

## 2. Évaluation

- [x] 2.1 Vérifications champs, outils, chemin ; 3 passages, majorité ; scores et seuils — tests
- [x] 2.2 Juge avec référence, verdict par le code — tests ✓ ; faits essentiels seulement, invention toujours stricte, entrées de l'agent fournies ; calibré avec l'utilisateur sur les 11 cas (15/12/2026)
- [x] 2.3 Rapport HTML (avec ce que le juge reçoit et répond, par passage) — tests ; résultats d'outil rendus en texte (y compris `Command`)

## 3. Pipeline

- [x] 3.1 Étape `evaluation` dans `cloudbuild.yaml`, droits du compte — commit sous le seuil bloqué ✓ (14af255), lien du rapport dans le job ✓ ; commit conforme déployé ✓ (80edcce : champs 99 %, outils 100 %, chemin 100 %, juge 91 %)
- [x] 3.2 Comparaison du soir : `cloudbuild-comparaison.yaml`, candidats, Cloud Scheduler 18 h — un passage manuel, rapport lu

## 4. Docs

- [x] 4.1 README (évaluation, golden set, rapports), architecture
