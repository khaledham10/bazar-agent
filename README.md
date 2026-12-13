# Bazar Agent

Agent de réclamation de **Bazar Atlas** (jalon 3) : il lit les messages du chat publiés par le
webhook, comprend textes, vocaux, photos, vidéos et documents (français, darija, arabe) et tient
**une fiche par réclamation** dans Firestore. Specs : `openspec/`.

```
appel à la demande (:query) ─► Agent Runtime : graphe LangGraph + Gemini (europe-west1)
                                 │
                                 ▼
             Pub/Sub sub_chat · Firestore fiches · back-office bazar-ecom · médias GCS
```

| Dossier | Contenu |
|---|---|
| `agent/` | graphe LangGraph, analyse Gemini, boîte de réception (Pub/Sub, Firestore, back-office), classe Agent Runtime, `bazar-eval`, `bazar-deployer` |
| `infra/` | Terraform : comptes, IAM, bucket de staging, TTL des fiches |
| `eval/` | corrigé du jeu de référence et rapports de mesure |

## Démarrer

```bash
uv sync --all-packages --all-extras
uv run pytest            # Gemini, Pub/Sub et Firestore simulés
uv run ruff check . && uv run ruff format --check .
```

## Structure de `agent/src/agent_reclamation/`

| Dossier | Contenu |
|---|---|
| `modeles/` | données : valeurs fermées, analyse, fiche, message reçu, état du graphe |
| `graphe/` | `construction.py` (le plan : nœuds et arêtes), `noeuds/` (un fichier par nœud), `aretes/` (arêtes conditionnelles) |
| `outils/` | outils de l'agent qui rédige la fiche : `lire_commande`, `reanalyser_media` |
| `consignes/` | consignes données à Gemini |
| `gemini/` | analyse des messages, modèle de chat, coût |
| `boite/` | Pub/Sub, Firestore `fiches`, back-office |
| `evaluation/` | rejeu, mesure, `bazar-eval` |
| `contexte.py` | dépendances des nœuds et outils (`context_schema`), lues par `runtime.context` |
| `passage.py` | boucle autour du graphe (lecture, parallélisme, borne de 4 min) |

## Graphe

```
query() (Python) : lire les paquets ─► une exécution du graphe par réclamation, 4 à la fois

graphe d'une réclamation :
   router ─Send─► analyser_texte | audio | image | video | document   (parallèle, reducer)
          ─► lire_commande ─► rediger_fiche ⇄ outils (lire_commande, reanalyser_media)
          ─► enregistrer ─► confirmer
```

- Rien n'est confirmé à Pub/Sub avant l'enregistrement de la fiche : une panne laisse les
  messages disponibles, la réclamation est relâchée et reprise au passage suivant.
- Un message déjà analysé n'est jamais réanalysé (dédoublonnage par identifiant).
- Un passage ne prend plus de réclamation après 4 minutes ; le reste attend le suivant.

## Déclencher un traitement

L'agent ne tourne que quand on l'appelle (pas de planification) :

```bash
scripts/declencher.sh            # passage : traite les messages en attente, renvoie le bilan
scripts/declencher.sh verifier   # l'agent répond-il ? (ne lit ni n'écrit rien)
```

C'est un `POST …/reasoningEngines/3010763003525070848:query` avec
`{"class_method": "query", "input": {}}` et un jeton `gcloud` (rôle `aiplatform.user`). Logs :
Cloud Logging, filtrer sur `jsonPayload.commande`, `jsonPayload.traitement_id` ou
`jsonPayload.passage_id`.

## Déployer

```bash
P=metal-calculus-508111-p8
cd infra && export GOOGLE_OAUTH_ACCESS_TOKEN=$(gcloud auth print-access-token)
terraform init && terraform plan -out=tfplan && terraform apply tfplan && rm tfplan && cd ..

# Agent : mise à jour de l'agent existant (sans --id : création d'un nouvel agent)
GOOGLE_CLOUD_PROJECT=$P uv run --package agent-reclamation --extra deploy bazar-deployer \
  --id 3010763003525070848
```

Après un changement de dépendances : `uv export --package agent-reclamation --extra deploy
--no-dev --no-hashes --no-emit-workspace --no-header -o agent/requirements-runtime.txt`
(la CI vérifie qu'il est à jour).

## Voir le graphe (LangGraph Studio)

`uv run langgraph dev`, puis https://smith.langchain.com/studio/?baseUrl=http://127.0.0.1:2024
(compte LangSmith gratuit). Mode rejeu : vrai Gemini, rien lu ni confirmé dans Pub/Sub, aucune
fiche écrite. Entrée : le champ `paquet` seul (exemple : `eval/exemples/paquet-autre-commande.json`).
En console : `graphe.ainvoke(..., debug=True)`.

## Mesurer la compréhension

Le jeu de référence : ~24 réclamations envoyées dans le chat (8 darija, 8 français, 8 arabe).

```bash
export GOOGLE_CLOUD_PROJECT=metal-calculus-508111-p8
uv run bazar-eval gabarit BA-2026-… BA-2026-…   # eval/corrige.yaml pré-rempli : à corriger
uv run bazar-eval rejeu                          # Flash et Pro → eval/rapports/<date>.md
```

Le rejeu relit l'historique du chat (Firestore `claims` + médias GCS) et n'écrit ni fiche ni
Pub/Sub. « Commande » juste = bon client et bonne autre commande citée. Seuil du jalon :
commande ≥ 95 % et problème ≥ 85 % dans chaque langue. Coût : tarifs Vertex AI du
13/12/2026 et 1 USD = 0,86 € (`agent/src/agent_reclamation/cout.py`).

## Modèles

En `europe-west1`, seuls Gemini 2.5 Flash et 2.5 Pro répondent (vérifié le 13/12/2026) ; les
versions plus récentes ne sont disponibles qu'en `global`.
