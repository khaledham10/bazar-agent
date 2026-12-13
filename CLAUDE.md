# Bazar Agent

**Agent de réclamation** de Bazar Atlas : il lit les messages des clients (chat, plus tard
WhatsApp et e-mail), les comprend et en tient une fiche par réclamation.

Dépôts voisins : `../bazar-atlas` (back-office `bazar-ecom` et chat de réclamation),
`../whatsapp-webhook` (réception des messages, Pub/Sub `chat-inbound`), `../architecture`
(schéma global). Feuille de route : `../plan-projet.md` (jalons).

Tout le reste (périmètre, stack, déploiement) est défini au fil des changements OpenSpec.
Ne rien supposer qui n'ait pas été décidé dans un changement validé.

## Façon de travailler : OpenSpec

- `openspec/specs/` : comportement actuel (source de vérité).
- `openspec/changes/<nom>/` : changement en cours (proposal, design, tasks, deltas de specs).
- `openspec/changes/archive/` : changements terminés.
- `openspec/schemas/bazar/` : schéma custom (besoin → specs → conception Mermaid → tâches),
  concis (skill `specs-concises`). Activé dans `openspec/config.yaml`.

Cycle d'un changement :

1. L'utilisateur décrit ce qu'il faut faire. **Explore** (optionnel) : challenger avec le
   skill `grilling`, **une question à la fois**, avec recommandation, jusqu'à ce que
   l'utilisateur confirme la compréhension partagée.
2. **Propose** : si le besoin n'a pas été challengé, `grilling` d'abord ; puis rédiger le
   changement et le faire relire.
3. **Apply** : implémenter seulement après validation, en suivant `tasks.md`. Toutes les
   tâches faites → skill `sync-architecture` (`../architecture/README.md`).
4. **Archive** : fusionner les deltas dans `openspec/specs/`.

## Règles pour l'agent de code

- L'utilisateur dit ce qu'il faut faire, l'agent le fait. Pas d'initiative hors périmètre.
- Aucun code hors d'un changement OpenSpec validé.
- Artefacts OpenSpec et documentation **en français**. Titres structurels OpenSpec et
  mots-clés SHALL/MUST en anglais.
- Ne pas committer ni pousser sans demande explicite.
- Qualité du code : skills `clean-code` et `solid` à toute conception, implémentation et revue.
- Secrets : jamais dans la conversation, le code, les journaux ni le dépôt.
