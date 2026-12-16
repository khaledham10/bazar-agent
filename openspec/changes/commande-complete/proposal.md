# Proposal

## Besoin

L'agent ne lit du back-office que le client, le statut, les articles et les livraisons : il ne
voit ni paiements, ni montants, ni remboursements. Un client qui dit « je n'ai pas été débité »
alors qu'un paiement a réussi n'est donc pas contredit, et ce cas tombe en `autre` → `humain`.

## Ce qui change

- L'agent reçoit **toute la commande du back-office** (lignes et prix, montants, paiements,
  remboursements, avoirs, livraisons, facture, actions), **sans coordonnées personnelles** :
  le client se réduit à son nom et son identifiant.
- Nouveau problème `paiement_non_debite` (le client dit ne pas avoir été débité) → `paiement`.
- Consigne des incohérences resserrée : seul un fait du back-office ou d'un média qui contredit
  le client en est une ; une question du client ou un détail absent d'une analyse n'en est pas.
- Golden set : cas 12 « pas débité » (BA-2026-000012, paiement réussi) ; un cas peut permettre un
  outil sans l'exiger (`outils_permis`) : `reanalyser_media` au cas 04.

## Hors périmètre

- Les sous-graphes d'enquête (dont `paiement`).
- Les coordonnées du client (e-mail, téléphone, adresse) : jamais transmises au modèle.

## Capabilities

### New Capabilities

### Modified Capabilities
- `fiche-reclamation`: commande complète lue, problème `paiement_non_debite`, incohérences.
- `aiguillage`: `paiement_non_debite` → `paiement`.
- `evaluation`: outils permis sans être obligatoires.

## Impact

- Code : `modeles/commande.py`, `acces/back_office.py`, `modeles/valeurs.py`, table
  d'aiguillage, consigne `consignes/fiche.py`.
- Évaluation : `eval/golden/cas.json` (cas 12) ; les 11 cas restent inchangés.
- Docs : README, architecture.
