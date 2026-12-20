# livraison Specification

## Purpose

Savoir quelle version de l'agent (commit et modèle) a produit chaque fiche et chaque trace, et
livrer chaque commit de `main` en production par un pipeline, sans action sur le poste.

**Règles de gestion**

| RG | Règle | Scénarios |
|---|---|---|
| RG-V1 | La version de l'agent est le commit de son code et le nom de son modèle. | Fiche versionnée |
| RG-V2 | Chaque fiche, chaque trace et `GET /sante` donnent la version qui tourne. | Fiche versionnée, Version en service |
| RG-V3 | Chaque push sur `main` lance lint, tests, image, déploiement, dans cet ordre. | Push réussi |
| RG-V4 | Une étape en échec arrête le pipeline ; la production reste sur la version précédente. | Tests en échec |
| RG-V5 | L'image en production est construite par le pipeline depuis un commit et porte ce commit en étiquette. | Push réussi, Retour arrière |

## Requirements

### Requirement: Version de l'agent
Chaque résultat de l'agent SHALL dire quelle version l'a produit (RG-V1, RG-V2).

#### Scenario: Fiche versionnée
- **WHEN** une fiche est enregistrée
- **THEN** elle porte le commit et le modèle de l'agent qui l'a rédigée, et sa trace aussi

#### Scenario: Version en service
- **WHEN** l'opérateur appelle `GET /sante`
- **THEN** la réponse donne le commit et le modèle en production

### Requirement: Livraison par pipeline
Tout commit poussé sur `main` SHALL être livré en production par le pipeline, et seulement
s'il passe lint et tests (RG-V3, RG-V4, RG-V5).

#### Scenario: Push réussi
- **WHEN** un commit passe lint et tests
- **THEN** son image, étiquetée par le commit, est déployée sur Cloud Run et `/sante` donne ce commit

#### Scenario: Tests en échec
- **WHEN** un test échoue
- **THEN** aucune image n'est déployée et la production garde la version précédente

#### Scenario: Retour arrière
- **WHEN** l'opérateur redéploie l'image d'un commit précédent
- **THEN** `/sante` donne ce commit
