# Bazar Agent

Agent de réclamation de **Bazar Atlas** (jalon 3) : il lit les messages du chat publiés par le
webhook, comprend textes, vocaux, photos, vidéos et documents (français, darija, arabe) et tient
**une fiche par réclamation** dans Firestore. Specs : `openspec/`.

```
POST /passages (privé) ─► Cloud Run agent-reclamation : FastAPI + graphe LangGraph + Gemini
                           │                                         │ traces
                           ▼                                         ▼
     Pub/Sub sub_chat · Firestore fiches · bazar-ecom · médias GCS   LangSmith
```

| Dossier | Contenu |
|---|---|
| `agent/` | API FastAPI, graphe LangGraph, analyse Gemini, accès Pub/Sub, Firestore et back-office, `bazar-eval` |
| `infra/` | Terraform : service Cloud Run privé, dépôt d'images, secret LangSmith, compte et IAM, TTL des fiches |
| `Dockerfile` | image du service (uv, non root) |
| `eval/` | corrigé du jeu de référence et rapports de mesure |

## Démarrer

```bash
uv sync --all-packages
uv run pytest            # Gemini, Pub/Sub et Firestore simulés
uv run ruff check . && uv run ruff format --check .
```

## Structure de `agent/src/agent_reclamation/`

| Dossier | Contenu |
|---|---|
| `modeles/` | données typées : `Reclamation` (commande, messages, analyses existantes), `Message`, `Media`, `CommandeInfo`, analyse, fiche, bilan, état du graphe |
| `graphe/` | `construction.py` (le plan : nœuds et arêtes), `noeuds/` (un fichier par nœud), `aretes/` (arêtes conditionnelles) |
| `outils/` | outils de l'agent qui rédige la fiche (`create_agent`) : `lire_commande`, `reanalyser_media` |
| `consignes/` | consignes données à Gemini |
| `llm/` | Gemini : analyse des messages, modèle de chat, coût |
| `acces/` | un fichier par système (`pubsub.py`, `firestore.py`, `back_office.py`) et `reclamations.py`, qui les assemble pour le graphe |
| `evaluation/` | rejeu, mesure, `bazar-eval` |
| `contexte.py` | dépendances des nœuds et outils (`context_schema`), lues par `runtime.context` |
| `passage.py` | boucle autour du graphe : lots tant que la file n'est pas vide, 4 réclamations à la fois |
| `serveur.py` | API : `POST /passages`, `GET /sante` |
| `assemblage.py` | branche les vrais clients (Pub/Sub, Firestore, back-office, Gemini) |
| `config.py` | réglages lus dans les variables d'environnement (`AGENT_…`) |

## Graphe

```
POST /passages ─► passage (Python) : tant que la file n'est pas vide, lire un lot
                 ─► une exécution du graphe par réclamation, 4 à la fois

graphe d'une réclamation :
   recevoir ─► router ─Send─► analyser_texte | audio | image | video | document   (parallèle, reducer)
          ─► lire_commande ─► rediger_fiche (agent create_agent : outils lire_commande,
             reanalyser_media, puis fiche FicheModele) ─► enregistrer ─► confirmer
```

- Rien n'est confirmé à Pub/Sub avant l'enregistrement de la fiche : en cas de panne, les
  messages reviennent après leur délai d'ack (10 min) et sont repris au passage suivant.
- Un message déjà analysé n'est jamais réanalysé (dédoublonnage par identifiant).
- Un passage n'a pas de limite de temps : il traite la file jusqu'à la vider (requête Cloud Run : 60 min au plus).

## Déclencher un traitement

L'agent ne tourne que quand on l'appelle (pas de planification) :

```bash
scripts/declencher.sh          # POST /passages : traite les messages en attente, renvoie le bilan
scripts/declencher.sh sante    # GET /sante : l'agent répond-il ? (ne lit ni n'écrit rien)
```

Le service est privé : seul le compte qui a appliqué Terraform a `run.invoker` ; le script
envoie son jeton d'identité (`gcloud auth print-identity-token`).

- **Logs** : Cloud Logging, filtrer sur `jsonPayload.commande` ou
  `jsonPayload.passage_id`.
- **Traces** : LangSmith, projet `bazar-agent` (instance US, 14 jours) ; une trace
  `reclamation <commande>` par réclamation, avec les mêmes identifiants en métadonnées.

## Déployer

**Chaque push sur `main` est livré par le pipeline Cloud Build** (`cloudbuild.yaml`,
déclencheur `bazar-agent`) : lint, tests, image `agent-reclamation:<commit>`, déploiement
sur Cloud Run. Une étape en échec arrête tout : la production ne change pas. Rien ne se
déploie depuis le poste.

**Version de l'agent = commit + modèle** : elle est dans chaque fiche (`version`), chaque trace
LangSmith (métadonnées `commit`, `modele`) et `GET /sante`.

```bash
P=metal-calculus-508111-p8
# Suivre le pipeline
gcloud builds list --region europe-west1 --project $P --limit 5
# Retour arrière : redéployer l'image d'un commit précédent
gcloud run deploy agent-reclamation --region europe-west1 --project $P \
  --image europe-west1-docker.pkg.dev/$P/agent-reclamation/agent-reclamation:<commit>
```

Infrastructure (Terraform, appliqué à la main) :

```bash
cd infra && export GOOGLE_OAUTH_ACCESS_TOKEN=$(gcloud auth print-access-token)
terraform init && terraform plan -out=tfplan && terraform apply tfplan && rm tfplan
```

Application GitHub « Google Cloud Build » : installée une fois sur le dépôt, depuis la console
Cloud Build (Déclencheurs → Connecter un dépôt). Terraform gère ensuite le déclencheur.

Clé LangSmith (une fois, saisie par l'opérateur, jamais écrite ailleurs) :
`read -rs K && printf %s "$K" | gcloud secrets versions add langsmith-api-key --data-file=- && unset K`.

## Voir le graphe (LangGraph Studio)

`uv run langgraph dev`, puis https://smith.langchain.com/studio/?baseUrl=http://127.0.0.1:2024
(compte LangSmith gratuit). Mode rejeu : vrai Gemini, rien lu ni confirmé dans Pub/Sub, aucune
fiche écrite. Entrée : `{"reclamation": …}` (exemple : `eval/exemples/reclamation-autre-commande.json`).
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
13/12/2026 et 1 USD = 0,86 € (`agent/src/agent_reclamation/llm/cout.py`).

## Modèles

En `europe-west1`, seuls Gemini 2.5 Flash et 2.5 Pro répondent (vérifié le 13/12/2026) ; les
versions plus récentes ne sont disponibles qu'en `global`.
