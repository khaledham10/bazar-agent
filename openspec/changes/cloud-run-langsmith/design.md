# Conception technique

## Contexte

- Agent sur Agent Runtime (change `fiche-reclamation`) : classe `AgentReclamation`, `query`
  asynchrone, logs JSON. Graphe et `passage()` inchangés par ce change.
- Briques voisines : Cloud Run, image construite en local, poussée dans Artifact Registry,
  `gcloud run deploy` ; Terraform décrit le service et ignore l'image.
- Compte LangSmith existant de l'utilisateur, instance US (`api.smith.langchain.com`).

## Architecture

```mermaid
sequenceDiagram
    participant O as Opérateur (declencher.sh)
    participant R as Cloud Run agent-reclamation (privé)
    participant P as Pub/Sub sub_chat
    participant G as Gemini / Firestore / bazar-ecom
    participant L as LangSmith (US)
    O->>R: POST /passages (jeton d'identité)
    R->>P: pull
    loop chaque réclamation
        R->>G: graphe (analyses, fiche, enregistrement)
        R-->>L: trace (arrière-plan)
        R->>P: ack
    end
    R-->>O: bilan
```

## Décisions

- **Cloud Run privé, `run.invoker` pour l'opérateur seul**, jeton `gcloud auth
  print-identity-token`. Écarté : service public + clé maison (un secret de plus, porte ouverte).
- **FastAPI, `POST /passages` et `GET /sante`** ; un passage par requête, délai de requête
  Cloud Run 60 min (max), 1 instance max, CPU alloué pendant la requête.
  Les clients sont créés à chaque passage, comme aujourd'hui.
- **Image : uv, multi-étapes, utilisateur non root**, sur le modèle de `chat-webhook` ;
  dépôt Artifact Registry `agent-reclamation`. Terraform crée le service avec une image de
  démarrage et ignore l'image ensuite. Écarté : déploiement par la CI (hors périmètre).
- **LangSmith par variables d'environnement** (`LANGSMITH_TRACING`, `LANGSMITH_PROJECT=bazar-agent`), clé dans Secret Manager `langsmith-api-key` (valeur saisie
  par l'utilisateur). Métadonnées de trace : `commande`, `passage_id`, pour
  relier LangSmith et Cloud Logging. Les analyses google-genai sont tracées par `@traceable`
  (LangChain ne les voit pas). Envoi en arrière-plan, vidé avant la réponse HTTP.
  Instance US acceptée (portfolio, compte existant) ; écarté : instance UE (espace
  et clé à recréer). Écartés aussi : Cloud Trace (affichage peu lisible pour un graphe), Langfuse auto-hébergé
  (un service de plus).
- Écarté : garder Agent Runtime et Cloud Run (deux consommateurs de `sub_chat`).

- **Plus de borne de temps** (demande de l'utilisateur) : un passage tire la file lot après lot
  jusqu'à la vider. Une réclamation en échec n'est plus relâchée (elle reviendrait aussitôt dans
  le même passage) : elle revient après son délai d'ack (600 s). Écarté : borne de 4 min.
- **Refacto, comportement inchangé** (tests existants gardés, adaptés aux types) :
  - `modeles/reclamation.py` : `Reclamation(commande, messages, analyses_existantes)`,
    `Message`, `Media`, `TypeMessage` ; `modeles/commande.py` : `CommandeInfo`, `Livraison` ;
    `Bilan` du passage typé. Pydantic là où la donnée circule ; `JsonObject` seulement aux
    frontières (Pub/Sub, Firestore, HTTP, mises à jour partielles de l'état).
  - `acces/` : `pubsub.py`, `firestore.py`, `back_office.py` (un fichier par système) et
    `reclamations.py`, qui les assemble derrière le port `Reclamations` (`en_attente`,
    `enregistrer`, `confirmer`, `relacher`, `commande`). Remplace `boite/`.
  - `llm/` remplace `gemini/` (analyseur, clients, coût).
  - `passage.py` : une classe `Passage` lue de haut en bas, sans fonction imbriquée.
  - Aucun `__init__.py` de réexport : on importe depuis le module.
  Écarté : garder le dictionnaire « paquet » (schéma implicite, erreurs à l'exécution).
- **Rédaction par `create_agent` (LangChain 1.x)** : `rediger_fiche` lance un agent natif avec
  les outils `lire_commande`, `reanalyser_media` et `response_format=ToolStrategy(FicheModele)` ;
  la fiche sort dans `structured_response`. L'agent voit la réclamation et les analyses dans son
  propre état (`state_schema`) et ses dépendances par le même `Contexte`. Disparaissent : le nœud
  `outils`, l'arête `apres_redaction`, `appel_fiche`, le compteur de tours (remplacé par une
  limite d'étapes de l'agent). Le graphe devient `lire_commande ─► rediger_fiche ─► enregistrer`.
  Écarté : boucle maison avec `FicheModele` en faux outil (réécrit ce que LangChain fournit).
- **Code Agent Runtime retiré tout de suite** (`agent_runtime.py`, `deploiement.py`, extra
  `deploy`, `requirements-runtime.txt`, vérification CI) ; l'agent déployé reste jusqu'à la
  vérification de Cloud Run, puis il est supprimé avec son bucket.

## Risques

- [Données clients chez LangChain, hors UE] → 14 jours, politique de confidentialité mise à jour.
- [File trop longue pour 60 min] → la requête est coupée ; les messages non confirmés reviennent
  et sont repris au passage suivant.
- [Clé LangSmith absente ou invalide] → le traitement continue, seules les traces manquent.
