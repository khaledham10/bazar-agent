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
| `modeles/` | données typées : `Reclamation` (numéro de commande, messages, analyses existantes), `Message`, `Media`, `Commande` (back-office), `Analyse`, `Fiche` (écrite par le modèle), `Dossier` (enregistré, contient la fiche), bilan, état du graphe |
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
   recevoir ─► router ─Send─► lire_texte (sans modèle) | analyser_audio | image | video | document   (parallèle, reducer)
          ─► lire_commande ─► rediger_fiche (agent create_agent : outils lire_commande,
             reanalyser_media, puis la Fiche)
          ─► aiguiller (problème → livraison | produit | paiement | humain, sans modèle)
          ─► enregistrer ─► confirmer
```

- `lire_commande` lit toute la commande du back-office (lignes, paiements, remboursements,
  livraisons, facture, actions) ; du client, seuls l'identifiant et le nom sont transmis au
  modèle (liste blanche, jamais e-mail, téléphone ni adresse).
- L'aiguilleur choisit le traitement par une table du code ; chaque traitement mène pour
  l'instant à `enregistrer`, en attendant son enquête. Le traitement est noté dans le dossier.

- Rien n'est confirmé à Pub/Sub avant l'enregistrement du dossier : en cas de panne, les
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

## Humain dans la boucle (paiement)

Un écart de 50 € ou moins est remboursé seul par l'agent. Au-delà, ou pour un cas douteux, le
traitement se met en pause : une **demande** attend un conseiller, et le client reçoit un message
fixe. La décision du conseiller reprend le traitement.

```bash
P=metal-calculus-508111-p8
URL=$(gcloud run services describe agent-reclamation --project $P --region europe-west1 --format 'value(status.url)')
JETON=$(gcloud auth print-identity-token)
```

**1. Créer une réclamation** dans le chat (`chat-reclamation`), avec une commande de
`../scenarios-de-test.md` :

| Commande | Client | Écart | Ce qui se passe |
|---|---|---|---|
| `BA-2026-000003` | Alex Munoz | 535,98 € (double prélèvement) | pause, demande à valider |
| `BA-2026-000222` | Monique Michaud | 23 € (montant trop élevé) | remboursé seul par l'agent |

Exemple de message : « J'ai été débité deux fois pour ma commande. »

**2. Lancer un passage** : l'agent lit le message, rédige la fiche, aiguille vers le paiement.

```bash
scripts/declencher.sh
```

**3. Voir les demandes en attente**

```bash
curl -sS "$URL/demandes" -H "Authorization: Bearer $JETON"
# {"BA-2026-000003": [{"type": "remboursement", "montant": "535.98", "motif": "…", …}]}
```

**4. Décider** : valider (le back-office rembourse) ou refuser.

```bash
curl -sS -X POST "$URL/demandes/BA-2026-000003/decision" -H "Authorization: Bearer $JETON" \
  -H "Content-Type: application/json" -d '{"valide": true, "commentaire": "double débit vu"}'
# {"montant_rembourse": "535.98", "message_client": "…"}

curl -sS -X POST "$URL/demandes/BA-2026-000003/decision" -H "Authorization: Bearer $JETON" \
  -H "Content-Type: application/json" -d '{"valide": false}'
```

| Réponse | Sens |
|---|---|
| 200 | décision appliquée et écrite dans le dossier |
| 404 | aucune demande en attente pour cette commande |
| 409 | action refusée par le back-office |

Si l'écart a changé pendant l'attente, rien n'est remboursé.

**5. Lire le résultat dans Firestore** : document `fiches/<commande>`, champ `paiement`
(console Firestore, base `(default)`, ou en ligne de commande) :

```bash
curl -sS -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  "https://firestore.googleapis.com/v1/projects/$P/databases/(default)/documents/fiches/BA-2026-000003?mask.fieldPaths=paiement"
```

| Moment | `paiement` |
|---|---|
| Après le passage | `message_client` : message d'attente ; `demandes` : la demande |
| Après validation | `message_client` : annonce du remboursement ; `demandes` : vide ; `remboursement` : montant, date, commentaire |
| Après refus | `demandes` : vide ; pas de `remboursement` |

Le remboursement est aussi visible dans le back-office : `GET /orders/<commande>`, liste `refunds`.

**Relancer** : pour rejouer une commande, envoyer un nouveau message dans le chat puis relancer
`scripts/declencher.sh`.

**Limites (projet de test)**

- Les pauses sont **en mémoire** de l'instance : un déploiement ou l'arrêt de l'instance (après
  environ 15 min sans requête) les efface. Valider peu après le passage.
- Le back-office efface ses remboursements à son redémarrage.
- La réponse n'est pas encore affichée dans le chat : elle est seulement dans le dossier.

## Déployer

**Chaque push sur `main` est livré par le pipeline Cloud Build** (`cloudbuild.yaml`,
déclencheur `bazar-agent`) : lint, tests, image `agent-reclamation:<commit>`, déploiement
sur Cloud Run. Une étape en échec arrête tout : la production ne change pas. Rien ne se
déploie depuis le poste.

**Version de l'agent = commit + modèle** : elle est dans chaque dossier (`version`), chaque trace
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

## Évaluer l'agent (golden set)

Golden set : `eval/golden/cas.json`, 11 réclamations piégées (fautes, arabizi, vocaux, photos,
vidéo, injection, contradiction, autre commande, commande introuvable) avec les valeurs
acceptées, les outils et le chemin attendus, et le critère du juge. Médias dans `eval/golden/medias/`
et `gs://…-agent-evaluation/golden/`.

Chaque cas est joué **3 fois** ; une vérification est réussie si elle passe **2 fois sur 3** :
champs fermés, outils appelés, chemin dans le graphe (code), résumé et incohérences (juge
Gemini 3 Flash en préversion, région `global`, avec référence ; verdict décidé par le code). Seuils : `eval/seuils.yaml` ; les
cas `critique` doivent tout réussir.

- **À chaque push** : étape `evaluation` du pipeline ; en échec, rien n'est déployé. Rapport
  HTML : lien dans le job, `gs://…-agent-evaluation/rapports/<commit>/rapport.html`.
- **Chaque soir à 18 h** : comparaison du modèle de production et de `eval/candidats.yaml`
  (qualité, coût, jetons, délai), recommandation du moins cher qui réussit ; rapport dans
  `gs://…-agent-evaluation/comparaisons/<jour>/`. Aucun changement de modèle automatique.

```bash
uv run bazar-eval golden                                   # modèle de production
uv run bazar-eval golden --candidats eval/candidats.yaml   # comparaison
```

## Modèles

En `europe-west1`, seuls Gemini 2.5 Flash et 2.5 Pro répondent (vérifié le 13/12/2026) ; les
versions plus récentes ne sont disponibles qu'en `global` (le juge, Gemini 3 Flash, y tourne).
