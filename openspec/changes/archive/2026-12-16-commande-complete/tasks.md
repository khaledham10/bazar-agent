# Tâches

## 1. Commande complète

- [x] 1.1 `CommandeInfo.commande` sans coordonnées (liste blanche du client), `articles`/`livraisons` retirés — tests : aucune coordonnée, paiements présents
- [x] 1.2 `paiement_non_debite` dans `Probleme` et `TRAITEMENT_PAR_PROBLEME` — tests d'aiguillage
- [x] 1.3 Consigne : incohérences = faits qui contredisent le client (paiement réussi, montant) ; ni question ni détail absent d'une analyse — tests, lint

## 2. Évaluation et livraison

- [x] 2.1 Golden set : cas 12 « pas débité » (BA-2026-000012) — tests
- [x] 2.3 `outils_permis` ; cas 04 : `reanalyser_media` permis (1er pipeline : outils 92 %, cas 04 sans ré-analyse) — tests
- [x] 2.2 Pipeline au-dessus des seuils, révision déployée — 2bf7ca5 : champs 98 %, outils 100 %, chemin 100 %, juge 92 %, révision 00012

## 3. Docs

- [x] 3.1 README, architecture ; archiver `aiguillage` avant ce change
