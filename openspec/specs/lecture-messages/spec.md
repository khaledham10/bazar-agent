# lecture-messages Specification

## Purpose

Faire lire par l'agent, à chaque déclenchement, chaque message publié par le chat, sans en perdre
ni en traiter deux fois.

**Règles de gestion**

| RG | Règle | Scénarios |
|---|---|---|
| RG-L1 | Un passage est déclenché à la demande, par un appel à l'agent ; aucun passage automatique. | Aucun message, Déclenchement manuel |
| RG-L2 | Un passage traite les messages tant que la file en contient ; il n'a pas de durée limite. | File de plusieurs lots |
| RG-L3 | Les messages sont regroupés par n° de commande, dans l'ordre d'envoi. | Vocal puis photo |
| RG-L4 | Un message n'est confirmé qu'après l'enregistrement de la fiche de sa réclamation. | Panne au milieu d'un passage |
| RG-L5 | Un message non confirmé revient après son délai d'ack et est repris par un passage suivant. | Panne au milieu d'un passage |
| RG-L6 | Un message déjà analysé est confirmé sans être réanalysé. | Message republié |

## Requirements

### Requirement: Passage à la demande
L'agent SHALL passer quand on l'appelle et vider la file (RG-L1, RG-L2).

#### Scenario: Déclenchement manuel
- **WHEN** l'opérateur appelle l'agent alors que des messages attendent
- **THEN** l'agent les traite et renvoie le bilan : statut et coût par réclamation

#### Scenario: Aucun message
- **WHEN** un passage ne trouve aucun nouveau message
- **THEN** il se termine sans rien écrire

#### Scenario: File de plusieurs lots
- **WHEN** plus de messages attendent qu'un tirage n'en ramène
- **THEN** le passage tire de nouveau jusqu'à vider la file, puis renvoie le bilan de tout

### Requirement: Regroupement par réclamation
Les nouveaux messages SHALL être traités par réclamation, dans l'ordre d'envoi (RG-L3).

#### Scenario: Vocal puis photo
- **WHEN** un vocal puis une photo de la même commande arrivent dans le même passage
- **THEN** ils sont traités ensemble, le vocal avant la photo

### Requirement: Aucune perte
Un message MUST rester disponible tant que sa réclamation n'est pas enregistrée (RG-L4, RG-L5).

#### Scenario: Panne au milieu d'un passage
- **WHEN** l'analyse d'un message échoue
- **THEN** le message n'est pas confirmé et sa réclamation est retraitée au passage suivant

### Requirement: Aucun doublon
Un message reçu plusieurs fois MUST n'être analysé et compté qu'une fois (RG-L6).

#### Scenario: Message republié
- **WHEN** le même message est reçu deux fois
- **THEN** une seule analyse existe et la fiche n'en tient compte qu'une fois
