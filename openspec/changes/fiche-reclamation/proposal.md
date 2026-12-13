# Proposal

## Besoin

Les clients envoient des textes, vocaux, photos, vidéos et factures, en français, darija ou arabe ;
personne ne lit encore les messages publiés par le webhook. Il faut en tirer, sans perte, une fiche
claire par réclamation et mesurer ce que l'IA en comprend (jalon 3).

## Ce qui change

- Un agent lit, quand on le déclenche, les nouveaux messages du chat, sans perte ni doublon.
- Chaque message est analysé selon son type ; la fiche de la réclamation est créée ou recalculée.
- La fiche dit qui, quelle commande, quel problème, quelle demande, quelle émotion, quelle urgence.
- Un jeu de référence de ~24 réclamations mesure la justesse par champ et par langue, Flash vs Pro.
- Nouveau dépôt `bazar-agent` : agent sur Agent Runtime, Terraform, CI.

## Hors périmètre

- Réponse au client, enquête et vérification du bien-fondé (jalon 4).
- Affichage de la fiche dans le chat : change `encadre-fiche` de `bazar-atlas`.
- WhatsApp, e-mail et regroupement entre canaux (jalon 6) ; notation des résumés (jalon 5).

## Capabilities

### New Capabilities
- `lecture-messages`: lecture à la demande des messages du chat, sans perte ni doublon.
- `fiche-reclamation`: analyse des messages et fiche structurée par réclamation.
- `mesure-comprehension`: rejeu du jeu de référence et rapport de justesse, coût et délai.

### Modified Capabilities

## Impact

- GCP : Agent Runtime (appelé à la demande), Firestore `fiches`, Vertex AI Gemini.
- Abonnement `sub_chat` : premier consommateur (pull).
- Lecture seule : back-office `bazar-ecom`, médias du bucket du chat, historique `claims`.
