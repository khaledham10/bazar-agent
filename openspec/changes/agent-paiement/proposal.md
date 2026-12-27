# Proposal

## Besoin

Les réclamations aiguillées vers `paiement` sont enregistrées sans être traitées.
Le jalon 4 demande d'enquêter, d'agir et de répondre au client en respectant la politique.

## Ce qui change

- Un agent paiement traite double prélèvement, trop-perçu, remboursement en attente, paiement non débité, annulation et questions de paiement.
- Il agit par ses outils, dont les contrôles sont faits par le code : chercher la politique, rembourser l'écart, annuler, transmettre à un conseiller.
- Il rembourse seul un écart constaté de 50 € ou moins (`REM-7`) ; au-delà, un conseiller valide par un endpoint. Il annule seul une commande non expédiée.
- Sa réponse est écrite dans le dossier Firestore, sans contrôle avant envoi ; elle peut être une question au client. La décision du conseiller et le remboursement validé y sont aussi écrits.
- Un nouveau message du client abandonne la demande en attente et relance l'agent.
- Une instruction adressée à l'agent, dans un message ou un média, bloque toute action seule : le dossier part chez un conseiller.
- La fiche gagne les problèmes `annulation`, `question_paiement`, `question_livraison` et `question_produit`, et perd `raison_urgence`.

## Hors périmètre

- Agents livraison et produit : leurs questions sont classées, puis seulement enregistrées.
- Avoir et geste commercial (`REM-8`, `REM-9`) : transmis à un conseiller.
- Page « À valider » et réception des réponses dans le chat : changes séparés dans `bazar-atlas`.
- Clé d'idempotence et base durable du back-office : un redémarrage efface les remboursements.

## Capabilities

### New Capabilities
- `traitement-paiement` : enquête, actions, validation par un conseiller et réponse au client.
- `evaluation-paiement` : mesure de l'agent paiement, séparée de l'évaluation de la fiche, cas d'injection par image, vocal et PDF compris.

### Modified Capabilities
- `aiguillage` : nouveaux problèmes, et suite du traitement `paiement`.
- `fiche-reclamation` : nouveaux problèmes, retrait de `raison_urgence`.

## Impact

- `agent/` : agent paiement, client MCP, endpoint de validation, état en attente en mémoire.
- API appelées : `chercher_politique`, `POST /refunds`, `POST /cancellation`, chat.
- Cloud Build : évaluation paiement avant le déploiement.
