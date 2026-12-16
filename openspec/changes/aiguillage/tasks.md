# Tâches

## 1. Aiguillage

- [x] 1.1 `Traitement` (enum) et `TRAITEMENT_PAR_PROBLEME` — test : chaque problème a un traitement, les 4 cas de la spec
- [x] 1.2 Nœud `aiguiller`, arête `vers_traitement`, branchés entre `rediger_fiche` et `enregistrer` — test du graphe (chemin, aucun appel au modèle en plus)
- [x] 1.3 `Fiche.traitement` rempli par `enregistrer` — test : le problème change → le traitement suit

## 2. Évaluation et livraison

- [x] 2.1 Golden set : `aiguiller` dans le chemin attendu des 11 cas — tests, lint
- [x] 2.2 Push → pipeline au-dessus des seuils, révision déployée — efa1290 : champs 97 %, outils 100 %, chemin 100 %, juge 91 %, révision 00011

## 3. Docs

- [x] 3.1 README (graphe), architecture (`sync-architecture`)
