## MODIFIED Requirements

### Requirement: Valeurs fermées
Problème, demande, émotion, urgence et langue MUST prendre une valeur de leur liste (RG-F7 à RG-F10).
Le problème peut aussi être `annulation`, `question_paiement`, `question_livraison` ou
`question_produit`. L'urgence est donnée sans sa raison.

#### Scenario: Problème hors liste
- **WHEN** le client se plaint d'une couleur différente de la photo du site
- **THEN** le problème est `autre` et le résumé décrit la plainte

#### Scenario: Demande d'annulation
- **WHEN** le client demande d'annuler sa commande
- **THEN** le problème est `annulation`

#### Scenario: Question de paiement
- **WHEN** le client demande s'il peut payer en plusieurs fois
- **THEN** le problème est `question_paiement`
