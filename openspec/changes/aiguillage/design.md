# Conception technique

## Contexte

- Graphe d'une réclamation : `recevoir` → analyses → `lire_commande` → `rediger_fiche` (agent) →
  `enregistrer` → `confirmer`. `probleme` est une valeur fermée (9 valeurs), forcée par le schéma
  `FicheModele`.
- Pipeline : le golden set compare chemin, outils, champs et résumé ; toute modification du graphe
  change le chemin attendu.

## Architecture

```mermaid
flowchart LR
    R[rediger_fiche] --> A{aiguiller<br/>fiche.probleme}
    A -- livraison --> E[enregistrer]
    A -- produit --> E
    A -- paiement --> E
    A -- humain --> E
    E --> C[confirmer]
```

Les quatre flèches vers `enregistrer` seront remplacées, une par une, par les sous-graphes
d'enquête.

## Décisions

- **Aiguillage par le code** (`TRAITEMENT_PAR_PROBLEME`, dictionnaire exhaustif) : gratuit,
  déterministe, testable ; `probleme` est déjà mesuré par le golden set. Écarté : un agent LLM
  aiguilleur (coût, latence, second classement du même fait).
- **Nœud `aiguiller` + arête conditionnelle `vers_traitement`** : le nœud écrit `traitement` dans
  l'état, l'arête lit `traitement` et choisit la suite (aujourd'hui `enregistrer` pour tous).
  Les sous-graphes viendront s'ajouter aux destinations sans toucher au nœud.
- **`traitement` dans `Fiche`, pas dans `FicheModele`** : c'est le code qui le remplit, jamais le
  modèle ; il n'entre pas dans le schéma vu par Gemini.
- **Même graphe, même dépôt** : l'enquête a besoin de l'état du passage, et l'ack reste en
  dernier. Écarté : projet séparé déclenché par un événement Firestore (infra en plus, sans gain).

## Risques

- [Un 10e problème ajouté sans traitement] → test qui vérifie que chaque valeur de `Probleme` a
  un traitement.
