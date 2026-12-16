# Proposal

## Besoin

Jalon 4 : chaque type de problème demande des vérifications différentes. Avant d'enquêter, il
faut envoyer chaque réclamation vers le bon traitement, sans donner à l'aiguilleur des outils
dont il n'a pas besoin (moindre privilège).

## Ce qui change

- Nouveau nœud `aiguiller` après `rediger_fiche` : une fonction du code, sans modèle ni outil,
  qui déduit le traitement de `fiche.probleme`.
- Quatre traitements : `livraison`, `produit`, `paiement`, `humain`.
- La fiche enregistrée gagne le champ `traitement`.
- Pour l'instant, chaque traitement continue vers `enregistrer` ; les sous-graphes d'enquête
  seront branchés par les changes suivants.

## Hors périmètre

- L'enquête dans les données, les actions (remboursement, renvoi…), la réponse au client, le chat.
- L'échange d'article sans défaut (reste `autre` → `humain`).
- L'affichage du traitement dans l'encadré du chat (`bazar-atlas`).

## Capabilities

### New Capabilities
- `aiguillage`: choix du traitement d'une réclamation à partir de sa fiche.

### Modified Capabilities

## Impact

- Code : `modeles/valeurs.py` (`Traitement`), `modeles/fiche.py` (`traitement`), nœud et arête
  d'aiguillage, `graphe/construction.py`, `enregistrer`.
- Évaluation : chemin attendu des 11 cas du golden set (`aiguiller` ajouté) ; aucun nouveau champ
  noté, le traitement découle de `probleme`.
- Docs : README (graphe), architecture.
