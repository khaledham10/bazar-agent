# Tâches

## 1. Socle du dépôt

- [x] 1.1 Workspace uv `agent/`, ruff, pytest, README — `uv run pytest` vert
- [x] 1.2 CI GitHub : lint, format, tests, dépendances Agent Runtime à jour — CI verte

## 2. Boîte de réception

- [x] 2.1 `lire` : pull, prolongation, paquets par commande triés, fiche et analyses existantes — tests
- [x] 2.2 `enregistrer_fiche`, `confirmer`, `relacher`, `lire_commande` (bazar-ecom) — tests

## 3. Graphe

- [x] 3.1 Modèles Pydantic : Analyse, Fiche, valeurs fermées — tests de validation
- [x] 3.2 Nœuds d'analyse par type et router `Send`, reducer — tests Gemini simulé, parallèle
- [x] 3.3 `rediger_fiche` ⇄ outils, limite de tours ; dédoublonnage — tests
- [x] 3.4 Graphe complet, ack après enregistrement, panne → non confirmé — tests
- [x] 3.5 Classe Agent Runtime `query()` (+ `verifier`) et script de déploiement — appel réussi
- [x] 3.6 Logs JSON par étape, avec `passage_id` et `commande` sur chaque ligne — test

## 4. Infra et déploiement

- [x] 4.1 Terraform : comptes, IAM, TTL `fiches`, bucket de staging (sans Scheduler) — plan relu, apply
- [x] 4.3 Fiche pour l'aiguilleur : analyses dans la fiche, `incoherences` à la place de preuves et manques ; fiches existantes migrées — tests, redéploiement
- [x] 4.4 Calibrage : texte rangé sans analyse (`lire_texte`), consigne de la fiche précisée (RG-F12, RG-F16) — tests, golden set
- [x] 4.5 Français seulement : résumé darija retiré, vocaux et vidéos traduits en français ; demande toujours dite, autre client = incohérence (RG-F2, RG-F11, RG-F12) — tests
- [x] 4.6 Quota Gemini dépassé (429) : 3 nouveaux essais puis reprise au passage suivant, au lieu de déclarer le média illisible — tests
- [x] 4.2 Déploiement de l'agent, appelable à la demande ; vocal darija + photo dans le chat, appel → fiche juste — testé par l'utilisateur en prod (16/12/2026), fiche juste

## 5. Mesure

- [x] 5.1 `bazar-eval` : gabarit du corrigé, rejeu sans effet de bord, rapport — tests
- [x] 5.2 Jeu de 24 réclamations (utilisateur), rapport Flash vs Pro versionné — seuils lus — remplacé par le golden set (11 cas, juge calibré) et la comparaison des modèles chaque soir ; Pro écarté (coût)
