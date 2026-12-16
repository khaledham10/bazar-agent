# aiguillage Specification

## Purpose

Envoyer chaque réclamation vers le traitement qui correspond à son problème, avant toute enquête,
sans appel au modèle.

**Règles de gestion**

| RG | Règle | Scénarios |
|---|---|---|
| RG-A1 | Le traitement se déduit du problème de la fiche : retard, colis perdu, livré non reçu, où est ma commande → `livraison` ; produit abîmé → `produit` ; double prélèvement, montant incorrect, remboursement en attente → `paiement` ; autre → `humain`. | Colis perdu, Produit abîmé, Double prélèvement, Problème autre |
| RG-A2 | L'aiguillage n'appelle ni le modèle ni aucun outil. | Colis perdu |
| RG-A3 | Le traitement est enregistré dans la fiche, recalculé à chaque passage. | Le problème change |

## Requirements

### Requirement: Choix du traitement
Chaque fiche rédigée SHALL recevoir le traitement de son problème, choisi par le code (RG-A1, RG-A2).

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

#### Scenario: Problème autre
- **WHEN** la fiche a le problème `autre`
- **THEN** le traitement est `humain`

### Requirement: Traitement dans la fiche
Le traitement MUST être enregistré dans la fiche avec le reste de la réclamation (RG-A3).

#### Scenario: Le problème change
- **WHEN** un nouveau message fait passer le problème de `retard` à `produit_abime`
- **THEN** la fiche enregistrée a le traitement `produit`
