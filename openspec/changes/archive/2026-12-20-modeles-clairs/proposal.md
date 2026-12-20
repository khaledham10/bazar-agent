# Proposal

## Besoin

Dans l'état du graphe, la commande et la fiche existent chacune sous deux formes, et « commande » désigne trois choses.
Un nom et un type par concept, avant d'y ajouter l'agent paiement.

## Ce qui change

- `Commande` : toute la commande du back-office, typée, avec les noms de son API ; remplace `CommandeInfo` et son dictionnaire.
- `Fiche` : seulement ce que le LLM a compris ; remplace `FicheModele`.
- `Dossier` : ce qui est enregistré ; contient la fiche au lieu d'en hériter.
- `reclamation.numero_commande` remplace `reclamation.commande`.
- Retrait de `client_id` et `nb_messages`, sans utilité.

## Hors périmètre

- Agent paiement, et historique de ses réponses dans le dossier : change `agent-paiement`.
- Collection Firestore : son nom et les documents déjà enregistrés ne sont pas modifiés.

## Capabilities

### New Capabilities

### Modified Capabilities

Aucune : le comportement ne change pas.

## Impact

- `agent/` : modèles, état, nœuds, accès, outil `lire_commande`, évaluation, tests.
- `eval/golden/cas.json` : clé `numero_commande`.
- Firestore : la fiche passe sous la clé `fiche` aux prochains enregistrements.
