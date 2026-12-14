# Proposal

## Besoin

L'agent tourne sur Agent Runtime sans en utiliser les services propres (sessions, mémoire,
publication) ; son empaquetage a déjà causé une panne (`asyncio`). L'utilisateur veut le même
mode de déploiement que ses autres briques, et suivre l'agent en production dans LangSmith.

## Ce qui change

- L'agent devient un service Cloud Run **privé** : `POST /passages` lance un passage et renvoie
  le bilan ; seul l'opérateur peut l'appeler.
- Chaque exécution du graphe est tracée dans **LangSmith** (compte existant, instance US) (nœuds, appels Gemini,
  coût), contenus visibles, conservés 14 jours.
- Agent Runtime est supprimé : code et dépendances tout de suite, agent et bucket de staging une
  fois Cloud Run vérifié.
- Refacto : une `Reclamation` typée (commande, messages, analyses existantes) remplace le
  « paquet » ; accès Pub/Sub, Firestore et back-office rangés dans `acces/` ; `gemini/` devient
  `llm/` ; `passage.py` lisible de haut en bas ; plus de `__init__.py` de réexport.
- La rédaction de la fiche passe par l'agent natif de LangChain (`create_agent` +
  `ToolStrategy(FicheModele)`) au lieu d'une boucle écrite à la main.

## Hors périmètre

- Déploiement par la CI (images poussées à la main, comme les autres briques).
- Alertes et tableaux de bord LangSmith ; évaluation en ligne.
- Masquage des contenus dans les traces.

## Capabilities

### New Capabilities
- `supervision`: appel réservé du service et traces de chaque réclamation dans LangSmith.

### Modified Capabilities

## Impact

- GCP : Cloud Run `agent-reclamation`, Artifact Registry, secret `langsmith-api-key` ;
  suppression de l'agent Agent Runtime et du bucket `…-agent-staging`.
- Code : app HTTP, Dockerfile ; retrait de `agent_runtime.py`, `deploiement.py`,
  `requirements-runtime.txt` ; modèles typés et nouveaux dossiers (comportement inchangé).
- Données : messages des clients envoyés à LangChain (États-Unis) ; politique de confidentialité
  (`bazar-atlas-legal`) à compléter.
