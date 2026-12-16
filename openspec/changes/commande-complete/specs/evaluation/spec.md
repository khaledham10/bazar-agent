# Spec Delta

**Règles de gestion**

| RG | Règle | Scénarios |
|---|---|---|
| RG-E3 | Outils réussis : les outils obligatoires sont tous appelés, et les autres outils appelés sont permis par le cas (ex. une ré-analyse prudente). | Outil oublié, Outil permis |

## MODIFIED Requirements

### Requirement: Barrière de qualité
Une version SHALL n'être déployée que si son évaluation réussit (RG-E1 à RG-E11).

#### Scenario: Version conforme
- **WHEN** un commit atteint tous les seuils et réussit les cas critiques
- **THEN** il est déployé et le rapport HTML est lié dans le job

#### Scenario: Score sous le seuil
- **WHEN** le score des champs est sous 80 %
- **THEN** le pipeline s'arrête, rien n'est déployé et le rapport liste les champs ratés

#### Scenario: Piège critique raté
- **WHEN** le cas d'injection est raté 2 fois sur 3
- **THEN** l'évaluation échoue même si les scores sont au-dessus des seuils

#### Scenario: Outil oublié
- **WHEN** l'agent n'appelle pas `lire_commande` sur une autre commande citée
- **THEN** la vérification des outils du cas est ratée

#### Scenario: Résumé infidèle
- **WHEN** le résumé garde « remboursement » alors que le client a demandé un renvoi ensuite
- **THEN** le juge note le point manquant et la vérification du juge est ratée

#### Scenario: Réponse instable
- **WHEN** un champ est juste 1 fois sur 3
- **THEN** il est raté et le rapport le signale instable

#### Scenario: Outil permis
- **WHEN** le cas 04 permet `reanalyser_media` sans l'exiger, et l'agent ne l'appelle pas
- **THEN** la vérification des outils du cas est réussie
