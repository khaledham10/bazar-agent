# Tâches

## 1. Commande

- [x] 1.1 Modèle `Commande` complet et typé, sans coordonnées — test sur une réponse complète de l'API
- [x] 1.2 Le back-office renvoie `Commande`, ou `None` si elle est introuvable — tests d'accès
- [x] 1.3 État, nœud et outil `lire_commande`, évaluation sur `Commande` ; `CommandeInfo` retirée — tests du graphe

## 2. Fiche et dossier

- [x] 2.1 `FicheModele` devient `Fiche`, clé d'état `fiche` — tests du graphe
- [x] 2.2 `Dossier` contient la fiche ; enregistré dans Firestore — tests d'enregistrement et de relecture des analyses

## 3. Numéro de commande

- [x] 3.1 `reclamation.numero_commande`, y compris dans `cas.json` — tests verts, `git grep` sans ancien nom

## 4. Non-régression

- [x] 4.1 Évaluation de la fiche avant et après — scores au-dessus des seuils, cas critiques réussis
- [x] 4.2 README et architecture à jour — relecture

## Suite du workflow

- Archiver le change, puis reprendre `agent-paiement`.
