# Conception technique

## Contexte

- `BackOfficeHttp.commande` lit `GET /orders/{n}` (toute la commande) puis n'en garde, dans
  `CommandeInfo`, que client, statut, date, articles et livraisons.
- `CommandeInfo` est le `back_office` du dossier envoyé au modèle, et le résultat de l'outil
  `lire_commande` (autre commande citée).

## Architecture

```mermaid
flowchart LR
    B[(bazar-ecom<br/>GET /orders/n)] --> F[sans_coordonnees]
    F --> C[CommandeInfo<br/>client, statut + commande complète]
    C --> D[dossier → rediger_fiche]
    C --> O[outil lire_commande]
    D --> FI[FicheModele<br/>paiement_non_debite, incohérences]
    FI --> A{aiguiller} -- paiement_non_debite --> P[paiement]
```

## Décisions

- **Commande transmise telle que le back-office la donne**, moins les coordonnées : un champ
  `commande` (JSON) dans `CommandeInfo` ; `client`, `client_id`, `statut` restent à part car le
  code s'en sert (fiche). Écarté : recopier chaque champ dans un modèle Pydantic (le back-office
  est la source de vérité, un champ ajouté là-bas arrive sans toucher à l'agent).
- **Coordonnées retirées par liste blanche** : du client, on ne garde que `id`, `first_name`,
  `last_name`. Écarté : retirer e-mail, téléphone, adresse un par un (un champ personnel
  ajouté plus tard passerait).
- **`articles` et `livraisons` supprimés de `CommandeInfo`** : ils sont dans la commande.
- **`paiement_non_debite`** ajouté à `Probleme` et à la table d'aiguillage ; le test
  d'exhaustivité garantit qu'il a un traitement.

- **Outils permis** (`Attendu.outils_permis`) : avec la commande complète, l'agent ne ré-analyse
  plus la photo du cas 04 (0/3) mais relève toujours l'incohérence ; la ré-analyse est une
  prudence, pas une obligation. Écarté : forcer l'appel par la consigne (un appel au modèle de
  plus à chaque média contradictoire).

## Risques

- [Plus de jetons par fiche] → la commande fait ~1 à 2 k caractères ; coût mesuré par le
  pipeline (colonne coût du rapport).
- [Le modèle voit plus de faits, donc plus de fausses incohérences] → consigne resserrée,
  scénario « Question sur un document », juge et golden set.
