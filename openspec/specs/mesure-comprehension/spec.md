# mesure-comprehension Specification

## Purpose

Mesurer, chiffres à l'appui, ce que l'agent comprend des réclamations dans chaque langue, pour
choisir le modèle et régler les consignes.

**Règles de gestion**

| RG | Règle | Scénarios |
|---|---|---|
| RG-M1 | Le corrigé est écrit par un humain, pour les champs à valeurs fermées et la commande. | Gabarit pré-rempli |
| RG-M2 | Le rejeu lit l'historique du chat et ne modifie ni les fiches ni Pub/Sub. | Rejeu avec un autre modèle |
| RG-M3 | Justesse d'un champ = part des réclamations où il égale le corrigé, par langue. | Darija sous le seuil |
| RG-M4 | Seuil : commande ≥ 95 % et problème ≥ 85 % dans chaque langue. | Darija sous le seuil |
| RG-M5 | Le rapport donne, par modèle, le coût moyen en euros et le délai moyen par réclamation. | Flash contre Pro |
| RG-M6 | Les résumés ne sont pas notés. | Gabarit pré-rempli |

## Requirements

### Requirement: Jeu de référence
Le dépôt SHALL contenir le corrigé de chaque réclamation de référence (RG-M1, RG-M6).

#### Scenario: Gabarit pré-rempli
- **WHEN** l'utilisateur a envoyé ses réclamations de référence dans le chat
- **THEN** un gabarit de corrigé, sans résumés, est généré pour être corrigé à la main

### Requirement: Rejeu sans effet de bord
Le rejeu SHALL produire les fiches des réclamations de référence sans toucher à la démo (RG-M2).

#### Scenario: Rejeu avec un autre modèle
- **WHEN** le rejeu est lancé avec le modèle Pro
- **THEN** les fiches de la démo restent inchangées

### Requirement: Rapport
Le rapport SHALL chiffrer justesse, coût et délai, et dire si le seuil est atteint (RG-M3 à RG-M5).

#### Scenario: Darija sous le seuil
- **WHEN** le problème est juste pour 6 réclamations en darija sur 8
- **THEN** le rapport indique 75 % en darija et seuil non atteint

#### Scenario: Flash contre Pro
- **WHEN** le rejeu est lancé avec les deux modèles
- **THEN** le rapport compare leur justesse, leur coût moyen et leur délai moyen
