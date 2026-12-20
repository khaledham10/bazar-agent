# supervision Specification

## Purpose

Réserver le déclenchement de l'agent à l'opérateur et rendre chaque traitement de réclamation
consultable en production, étape par étape, dans LangSmith.

**Règles de gestion**

| RG | Règle | Scénarios |
|---|---|---|
| RG-S1 | Seul l'opérateur peut déclencher un passage ; tout autre appel est refusé. | Appel non autorisé, Déclenchement par l'opérateur |
| RG-S2 | Chaque traitement d'une réclamation produit une trace : nœuds, appels Gemini, coût. | Réclamation tracée |
| RG-S3 | Les traces sont conservées 14 jours chez LangSmith (instance US). | Réclamation tracée |
| RG-S4 | Une panne de LangSmith n'empêche pas le traitement. | LangSmith indisponible |

## Requirements

### Requirement: Déclenchement réservé
Le service SHALL n'accepter un passage que de l'opérateur (RG-S1).

#### Scenario: Déclenchement par l'opérateur
- **WHEN** l'opérateur appelle `POST /passages` avec son identité Google
- **THEN** un passage a lieu et le bilan est renvoyé

#### Scenario: Appel non autorisé
- **WHEN** un appel arrive sans identité autorisée
- **THEN** il est refusé et aucun message n'est lu

### Requirement: Trace par réclamation
Chaque traitement SHALL être tracé dans LangSmith (RG-S2, RG-S3, RG-S4).

#### Scenario: Réclamation tracée
- **WHEN** une réclamation est traitée
- **THEN** sa trace, avec la commande, montre chaque nœud et chaque appel Gemini avec son coût

#### Scenario: LangSmith indisponible
- **WHEN** LangSmith ne répond pas
- **THEN** la fiche est enregistrée et les messages confirmés quand même
