# Spec Delta

**Règles de gestion**

| RG | Règle | Scénarios |
|---|---|---|
| RG-A1 | Retard, colis perdu, livré non reçu, où est ma commande → `livraison` ; produit abîmé → `produit` ; double prélèvement, montant incorrect, remboursement en attente, paiement non débité → `paiement` ; autre → `humain`. | Colis perdu, Produit abîmé, Double prélèvement, Pas débité, Problème autre |

## MODIFIED Requirements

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
