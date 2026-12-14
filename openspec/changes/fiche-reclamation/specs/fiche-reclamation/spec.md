# Spec Delta

## Purpose

Comprendre tout ce que le client envoie et le résumer en une fiche par réclamation, lisible par un
conseiller et réutilisable par les agents suivants.

**Règles de gestion**

| RG | Règle | Scénarios |
|---|---|---|
| RG-F1 | Chaque message est analysé selon son type : texte, vocal, image, vidéo, document. | Vocal en darija, Photo d'un produit abîmé |
| RG-F2 | Un vocal ou une vidéo est transcrit ; la darija est transcrite en lettres arabes. | Vocal en darija |
| RG-F3 | Une image est décrite : ce qui est visible, dommage compris. | Photo d'un produit abîmé |
| RG-F4 | Une réclamation (n° de commande) a une seule fiche. | Vocal et photo d'un produit abîmé |
| RG-F5 | La fiche est recalculée à partir de toutes les analyses à chaque nouveau message ; l'ancienne fiche n'est pas relue. | Le client se calme |
| RG-F6 | Client et statut de la commande viennent du back-office ; commande introuvable → manque signalé. | Vocal et photo d'un produit abîmé, Commande inconnue |
| RG-F7 | Problème : retard, colis perdu, livré non reçu, abîmé ou défectueux, double prélèvement, montant incorrect, remboursement en attente, où est ma commande, autre. | Vocal et photo d'un produit abîmé, Problème hors liste |
| RG-F8 | Demande : remboursement, remplacement, information, annulation, autre. | Le client se calme |
| RG-F9 | Émotion : calme, inquiet, mécontent, en colère, détresse. Urgence : basse, normale, haute, avec sa raison. | Le client se calme |
| RG-F10 | Langue : français, darija, arabe, mélange ; par message et dominante pour la fiche. | Vocal en darija |
| RG-F11 | La fiche a un résumé en français et un résumé en darija algérienne, en lettres arabes. | Réclamation en français |
| RG-F12 | Chaque manque a un type fermé (pièce absente, information absente, contradiction, commande introuvable), un détail et, s'il y a lieu, le message concerné ; un média qui contredit le client est une contradiction. | Photo sans dommage visible, Produit abîmé sans photo, Commande inconnue |
| RG-F13 | Une fiche est supprimée 1 an après sa dernière mise à jour. | Fiche ancienne |
| RG-F14 | Chaque analyse note l'émotion du message, ton de la voix compris pour un vocal ou une vidéo. | Vocal en colère |

## ADDED Requirements

### Requirement: Analyse par message
Chaque nouveau message SHALL être analysé selon son type, sa langue et son émotion (RG-F1, RG-F2,
RG-F3, RG-F10, RG-F14).

#### Scenario: Vocal en darija
- **WHEN** un vocal en darija arrive
- **THEN** son analyse donne la langue « darija » et une transcription en lettres arabes

#### Scenario: Photo d'un produit abîmé
- **WHEN** une photo montre un écran fissuré
- **THEN** son analyse décrit le dommage visible

#### Scenario: Vocal en colère
- **WHEN** un client crie dans un vocal sans employer de mot de colère
- **THEN** l'analyse du vocal note « en colère », et la fiche aussi

### Requirement: Contenu de la fiche
La fiche SHALL dire qui, quelle commande, quel problème, quelle demande, quelle émotion, quelle
urgence, avec les preuves et les manques (RG-F4, RG-F6, RG-F7).

#### Scenario: Vocal et photo d'un produit abîmé
- **WHEN** un vocal en darija dit que le produit est arrivé cassé, avec la photo du produit
- **THEN** la fiche indique « produit abîmé », la photo comme preuve, et le client de la commande

#### Scenario: Commande inconnue
- **WHEN** le n° de commande n'existe pas dans le back-office
- **THEN** la fiche est créée avec un manque de type « commande introuvable »

### Requirement: Valeurs fermées
Problème, demande, émotion, urgence et langue MUST prendre une valeur de leur liste (RG-F7 à RG-F10).

#### Scenario: Problème hors liste
- **WHEN** le client se plaint d'une couleur différente de la photo du site
- **THEN** le problème est `autre` et le résumé décrit la plainte

### Requirement: Résumés bilingues
La fiche SHALL être résumée en français et en darija algérienne (RG-F11).

#### Scenario: Réclamation en français
- **WHEN** toute la réclamation est en français
- **THEN** la fiche a aussi son résumé en darija algérienne, en lettres arabes

### Requirement: Fiche tenue à jour
La fiche SHALL refléter toute la réclamation, à chaque nouveau message, pendant 1 an (RG-F5, RG-F13).

#### Scenario: Le client se calme
- **WHEN** un client en colère écrit ensuite qu'il accepte un remplacement
- **THEN** la demande devient « remplacement » et l'émotion est recalculée

#### Scenario: Fiche ancienne
- **WHEN** une fiche n'a pas changé depuis 1 an
- **THEN** elle est supprimée

### Requirement: Cohérence des preuves
Une contradiction entre un média et les dires du client MUST être signalée (RG-F12).

#### Scenario: Photo sans dommage visible
- **WHEN** le client dit « produit cassé » et la photo montre un produit intact
- **THEN** la fiche a un manque de type « contradiction » qui cite la photo

#### Scenario: Produit abîmé sans photo
- **WHEN** le client dit « produit cassé » sans envoyer de photo
- **THEN** la fiche a un manque de type « pièce absente »
