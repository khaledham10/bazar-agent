# Spec Delta

**Règles de gestion**

| RG | Règle | Scénarios |
|---|---|---|
| RG-F6 | Toute la commande vient du back-office (lignes et prix, montants, paiements, remboursements, avoirs, livraisons, facture, actions), sans coordonnées personnelles : du client, seuls le nom et l'identifiant ; commande introuvable → incohérence signalée. | Pas débité, Commande inconnue |
| RG-F7 | Problème : retard, colis perdu, livré non reçu, abîmé ou défectueux, double prélèvement, montant incorrect, remboursement en attente, paiement non débité, où est ma commande, autre. | Pas débité |
| RG-F12 | Une incohérence est un fait du back-office ou d'un média qui contredit le client (livrée mais déclarée non reçue, article absent, commande introuvable, autre nom, paiement réussi mais déclaré non débité, montant différent). Une question du client, un retard, un statut en cours ou un détail qu'une analyse ne décrit pas n'en sont pas. | Pas débité, Question sur un document |

## MODIFIED Requirements

### Requirement: Contenu de la fiche
La fiche SHALL dire qui, quelle commande, quel problème, quelle demande, quelle émotion, quelle
urgence, avec ses analyses et ses incohérences, à partir de toute la commande du back-office ;
les coordonnées du client MUST NOT être transmises au modèle (RG-F4, RG-F6, RG-F7, RG-F15).

#### Scenario: Vocal et photo d'un produit abîmé
- **WHEN** un vocal en darija dit que le produit est arrivé cassé, avec la photo du produit
- **THEN** la fiche indique « produit abîmé » et le client de la commande, et contient les analyses du vocal et de la photo

#### Scenario: Commande inconnue
- **WHEN** le n° de commande n'existe pas dans le back-office
- **THEN** la fiche est créée et a l'incohérence « commande introuvable »

#### Scenario: Pas débité
- **WHEN** le client écrit ne pas avoir été débité et la commande a un paiement réussi de 387,98 €
- **THEN** la fiche a le problème `paiement_non_debite` et une incohérence citant le paiement réussi

#### Scenario: Aucune coordonnée transmise
- **WHEN** le modèle reçoit la commande
- **THEN** elle ne contient ni e-mail, ni téléphone, ni adresse du client

### Requirement: Incohérences
Seul un fait du back-office ou d'un média qui contredit le client MUST être signalé comme
incohérence (RG-F12).

#### Scenario: Photo sans dommage visible
- **WHEN** le client dit « produit cassé » et la photo montre un produit intact
- **THEN** la fiche a une incohérence entre ses dires et la photo

#### Scenario: Article différent
- **WHEN** le client réclame un service à thé rouge et la commande contient un service bleu
- **THEN** la fiche a une incohérence entre ses dires et la commande

#### Scenario: Question sur un document
- **WHEN** le client demande pourquoi sa facture contient de l'arabe
- **THEN** la fiche n'a pas d'incohérence
