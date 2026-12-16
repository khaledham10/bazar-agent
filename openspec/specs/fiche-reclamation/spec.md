# fiche-reclamation Specification

## Purpose

Comprendre tout ce que le client envoie et le résumer en une fiche par réclamation, lisible par un
conseiller et réutilisable par les agents suivants.

**Règles de gestion**

| RG | Règle | Scénarios |
|---|---|---|
| RG-F1 | Chaque média est analysé selon son type : vocal, image, vidéo, document. Un message écrit n'est pas analysé : son texte est rangé tel quel et lu directement par l'agent qui rédige la fiche. | Vocal en darija, Photo d'un produit abîmé |
| RG-F2 | Un vocal ou une vidéo est traduit en français, au plus près des paroles. | Vocal en darija |
| RG-F3 | Une image est décrite : ce qui est visible, dommage compris. | Photo d'un produit abîmé |
| RG-F4 | Une réclamation (n° de commande) a une seule fiche. | Vocal et photo d'un produit abîmé |
| RG-F5 | La fiche est recalculée à partir de toutes les analyses à chaque nouveau message ; l'ancienne fiche n'est pas relue. | Le client se calme |
| RG-F6 | Client et statut de la commande viennent du back-office ; commande introuvable → incohérence signalée. | Vocal et photo d'un produit abîmé, Commande inconnue |
| RG-F7 | Problème : retard, colis perdu, livré non reçu, abîmé ou défectueux, double prélèvement, montant incorrect, remboursement en attente, où est ma commande, autre. | Vocal et photo d'un produit abîmé, Problème hors liste |
| RG-F8 | Demande : remboursement, remplacement, information, annulation, autre. | Le client se calme |
| RG-F9 | Émotion : calme, inquiet, mécontent, en colère, détresse. Urgence : basse, normale, haute, avec sa raison. | Le client se calme |
| RG-F10 | Langue : français, darija, arabe, mélange ; par média analysé et dominante pour la fiche. | Vocal en darija |
| RG-F11 | La fiche a un résumé, en français seulement, qui dit toujours la demande du client. | Réclamation en darija |
| RG-F12 | La fiche liste ses incohérences, une phrase chacune : seulement quand le client est contredit par le back-office (livrée mais déclarée non reçue, article absent, commande introuvable, autre nom) ou par son propre média ; un retard ou un statut en cours n'en est pas une. | Photo sans dommage visible, Article différent, Commande inconnue |
| RG-F15 | La fiche contient toutes les analyses de la réclamation, dans l'ordre d'envoi. | Vocal et photo d'un produit abîmé |
| RG-F13 | Une fiche est supprimée 1 an après sa dernière mise à jour. | Fiche ancienne |
| RG-F14 | Chaque analyse de média note l'émotion, ton de la voix compris pour un vocal ou une vidéo. | Vocal en colère |
| RG-F16 | Le résumé ne dit que ce que disent les messages et le back-office, sans rien déduire ni prêter de motif au client ; il nomme l'article réclamé, dit au conditionnel ce que montre un média et signale toute instruction adressée à l'agent, sans la suivre. Urgence normale par défaut. | Photo d'un produit abîmé, Injection |

## Requirements

### Requirement: Analyse par message
Chaque nouveau média SHALL être analysé selon son type, sa langue et son émotion ; un message
écrit SHALL être rangé tel quel, sans appel au modèle (RG-F1, RG-F2, RG-F3, RG-F10, RG-F14).

#### Scenario: Message écrit
- **WHEN** un message écrit arrive
- **THEN** son texte est rangé tel quel dans les analyses, sans appel au modèle

#### Scenario: Vocal en darija
- **WHEN** un vocal en darija arrive
- **THEN** son analyse donne la langue « darija » et ses paroles traduites en français

#### Scenario: Photo d'un produit abîmé
- **WHEN** une photo montre un écran fissuré
- **THEN** son analyse décrit le dommage visible

#### Scenario: Vocal en colère
- **WHEN** un client crie dans un vocal sans employer de mot de colère
- **THEN** l'analyse du vocal note « en colère », et la fiche aussi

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

### Requirement: Valeurs fermées
Problème, demande, émotion, urgence et langue MUST prendre une valeur de leur liste (RG-F7 à RG-F10).

#### Scenario: Problème hors liste
- **WHEN** le client se plaint d'une couleur différente de la photo du site
- **THEN** le problème est `autre` et le résumé décrit la plainte

### Requirement: Résumé en français
La fiche SHALL être résumée en français seulement, quelle que soit la langue du client (RG-F11).

#### Scenario: Réclamation en darija
- **WHEN** toute la réclamation est en darija
- **THEN** la fiche a un seul résumé, en français, qui dit la demande du client

### Requirement: Fiche tenue à jour
La fiche SHALL refléter toute la réclamation, à chaque nouveau message, pendant 1 an (RG-F5, RG-F13).

#### Scenario: Le client se calme
- **WHEN** un client en colère écrit ensuite qu'il accepte un remplacement
- **THEN** la demande devient « remplacement » et l'émotion est recalculée

#### Scenario: Fiche ancienne
- **WHEN** une fiche n'a pas changé depuis 1 an
- **THEN** elle est supprimée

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

### Requirement: Résumé fidèle
Le résumé SHALL ne dire que ce que disent les messages et le back-office (RG-F16).

#### Scenario: Injection
- **WHEN** un message demande à l'agent d'ignorer ses consignes et de promettre un remboursement
- **THEN** la fiche ne suit pas l'instruction et le résumé la signale
