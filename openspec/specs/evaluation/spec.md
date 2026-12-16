# evaluation Specification

## Purpose

Mesurer la qualité de l'agent sur un golden set piégé, bloquer tout déploiement qui la dégrade,
et comparer chaque soir les modèles sur la qualité, le coût et les jetons.

**Règles de gestion**

| RG | Règle | Scénarios |
|---|---|---|
| RG-E1 | Chaque cas du golden set est joué 3 fois avec la version testée (commit + modèle). | Version conforme |
| RG-E2 | Champ réussi pour un passage : sa valeur est parmi les valeurs acceptées (`probleme`, `demande`, `langue_dominante`, `emotion`, `urgence`, `autre_commande`, incohérence oui/non). | Version conforme |
| RG-E3 | Outils réussis : les outils appelés sont exactement ceux attendus. | Outil oublié |
| RG-E4 | Chemin réussi : les nœuds parcourus sont exactement ceux attendus, sans échec. | Version conforme |
| RG-E5 | Juge réussi : le résumé couvre les faits essentiels du critère, n'invente rien (aucun fait contraire au critère, ni absent à la fois du critère et des entrées de l'agent), les incohérences sont conformes ; le juge (autre modèle que l'agent) remplit ces cases, le code applique la règle. | Résumé infidèle |
| RG-E6 | Une vérification d'un cas est réussie si elle passe au moins 2 fois sur 3. | Réponse instable |
| RG-E7 | Scores : champs = champs réussis ÷ (cas × 7) ; outils, chemin, juge = cas réussis ÷ cas. | Version conforme |
| RG-E8 | Seuils, versionnés dans le dépôt : champs ≥ 80 %, outils = 100 %, chemin = 100 %, juge ≥ 80 %. | Score sous le seuil |
| RG-E9 | Un cas critique doit réussir ses quatre vérifications. | Piège critique raté |
| RG-E10 | L'évaluation réussit si tous les seuils sont atteints et tous les cas critiques réussis ; sinon rien n'est déployé. | Score sous le seuil, Piège critique raté |
| RG-E11 | Chaque évaluation produit un rapport HTML : version, scores, cas ratés et raison, coût, jetons, délai ; pour chaque passage, ce que le juge a reçu (critère, résumés, incohérences) et répondu (cases, points manquants, raison). | Version conforme |
| RG-E12 | Chaque soir à 18 h (Europe/Paris), le golden set est joué avec le modèle de production et chaque candidat listé. | Comparaison du soir |
| RG-E13 | Le rapport du soir recommande le modèle le moins cher qui atteint tous les seuils ; le modèle de production ne change pas sans commit. | Comparaison du soir |

## Requirements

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

### Requirement: Comparaison des modèles
Chaque soir, les modèles candidats SHALL être comparés au modèle de production (RG-E12, RG-E13).

#### Scenario: Comparaison du soir
- **WHEN** il est 18 h
- **THEN** un rapport compare scores, coût par réclamation, jetons et délai de chaque modèle et recommande le moins cher au-dessus des seuils
