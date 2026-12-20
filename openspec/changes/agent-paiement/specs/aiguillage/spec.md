## MODIFIED Requirements

### Requirement: Choix du traitement
Chaque fiche rédigée SHALL recevoir le traitement de son problème, choisi par le code (RG-A1, RG-A2).
Pas débité, annulation et question de paiement vont à `paiement` ; question de livraison à
`livraison` ; question de produit à `produit`.

#### Scenario: Colis perdu
- **WHEN** la fiche a le problème `colis_perdu`
- **THEN** le traitement est `livraison`, sans appel au modèle

#### Scenario: Produit abîmé
- **WHEN** la fiche a le problème `produit_abime`
- **THEN** le traitement est `produit`

#### Scenario: Double prélèvement
- **WHEN** la fiche a le problème `double_prelevement`
- **THEN** le traitement est `paiement`

#### Scenario: Pas débité
- **WHEN** la fiche a le problème `paiement_non_debite`
- **THEN** le traitement est `paiement`

#### Scenario: Annulation
- **WHEN** la fiche a le problème `annulation`
- **THEN** le traitement est `paiement`

#### Scenario: Questions
- **WHEN** la fiche a le problème `question_paiement`, `question_livraison` ou `question_produit`
- **THEN** le traitement est respectivement `paiement`, `livraison` ou `produit`

#### Scenario: Problème autre
- **WHEN** la fiche a le problème `autre`
- **THEN** le traitement est `humain`

## ADDED Requirements

### Requirement: Suite du traitement
Une réclamation de traitement `paiement` SHALL être confiée à l'agent paiement ; les autres sont
seulement enregistrées (RG-A4).

#### Scenario: Traitement paiement
- **WHEN** le traitement est `paiement`
- **THEN** l'agent paiement traite la réclamation

#### Scenario: Autre traitement
- **WHEN** le traitement est `livraison`, `produit` ou `humain`
- **THEN** la fiche est enregistrée sans action ni réponse au client
