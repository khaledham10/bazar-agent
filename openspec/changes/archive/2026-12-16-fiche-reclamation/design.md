# Conception technique

## Contexte

- Messages : Pub/Sub `chat-inbound`, abonnement `sub_chat` (ack 10 s, rétention 7 j), contrat du
  webhook ; médias dans `gs://…-chat-media/<commande>/`. Types : texte, audio, image, vidéo, document.
- Firestore `(default)` en `europe-west1` : `claims` (chat) existe ; `fiches` est nouvelle.
- En `europe-west1`, seuls Gemini 2.5 Flash et 2.5 Pro répondent (vérifié le 13/12/2026).
- Stack : Python 3.12, uv, LangGraph 1.3, google-genai, Terraform.

## Architecture

```mermaid
sequenceDiagram
    participant S as Opérateur (appel à la demande)
    participant A as Agent Runtime (query + graphe)
    participant P as Pub/Sub sub_chat
    participant G as Gemini (europe-west1)
    participant F as Firestore / bazar-ecom
    S->>A: POST :query
    A->>P: pull, paquets par commande (query, hors graphe)
    loop chaque paquet : une exécution du graphe, 4 en parallèle
        A->>G: analyser_<type> par nouveau message (Send, parallèle)
        A->>F: lire_commande (bazar-ecom)
        A->>G: rediger_fiche (+ outils lire_commande, reanalyser_media)
        A->>F: enregistrer (fiches + analyses)
        A->>P: confirmer (ack)
    end
```

Un seul graphe, une réclamation par exécution, état `Etat` : router `Send` par message reçu
(`recus`) vers `lire_texte` (texte rangé tel quel, sans modèle : l'agent le lit directement)
ou `analyser_audio|image|video|document` → reducer `operator.add` sur
`analyses` → `lire_commande` → `rediger_fiche` ⇄ `outils` → `enregistrer` → `confirmer` → END.

Autour du graphe, `query()` en Python : `lire` les paquets, puis une exécution du graphe par
réclamation (4 à la fois, `asyncio`), lot après lot tant que la file n'est pas vide ; une
réclamation en échec n'est pas confirmée et revient après son délai d'ack. Bilan renvoyé : statut et coût par réclamation.

## Décisions

- **Agent Runtime, classe Python `query()` ; déclenchement à la demande** : l'opérateur appelle
  `:query` (OAuth, `aiplatform.user`) quand il veut un passage. Écartés : Cloud Scheduler (retiré
  à la demande de l'utilisateur ; réactivable sans changer l'agent), adaptateur Cloud Run.
  Deux appels simultanés ne traitent pas deux fois un message : le délai d'ack est prolongé à 600 s.
  `verifier` répond sans rien lire ni écrire, pour tester un déploiement.
- **Le graphe décrit une réclamation ; l'ordonnancement (lecture, parallélisme)
  est du Python autour.** Écartés : graphe de passage avec sous-graphe (deux états à suivre),
  état unique avec toutes les réclamations (dictionnaires par commande partout).
- **Accès directs depuis l'agent, derrière un port `BoiteReception`** : Pub/Sub, `fiches`,
  `bazar-ecom`. `lire` prolonge le délai d'ack à 600 s ; un paquet non traité est relâché
  (délai 0). Écarté : serveur MCP, un service de plus pour un seul agent (à revoir au jalon 4).
- **Fiche recalculée des seules analyses ; chaque analyse porte l'émotion du message** (ton de
  la voix entendu par Gemini). Écarté : relire l'ancienne fiche (n'apporte rien que les analyses
  n'aient, et propagerait ses erreurs).
- **Analyses : google-genai, média passé par son lien `gs://`, sortie Pydantic** ; un message dont
  l'analyse existe déjà (champ `analyses` de la fiche) n'est pas réanalysé : c'est le dédoublonnage.
- **`rediger_fiche` : modèle lié aux outils `lire_commande`, `reanalyser_media` et `Fiche`** ;
  l'appel de `Fiche` termine la boucle, 3 tours max puis échec du paquet (non confirmé).
- **Un fichier par nœud, par arête et par outil ; dépendances par `context_schema`** (`Contexte`
  passé à `ainvoke(..., context=...)`, lu par `runtime.context` ou `get_runtime`). Écarté :
  nœuds en fonctions imbriquées dans la construction du graphe (tout dans un fichier).
- **Logs JSON sur la sortie standard** (lus par Cloud Logging) : une ligne par étape, chacune
  avec `passage_id` et `commande`, portés par
  des `contextvars`. Écarté pour l'instant : traces Cloud Trace.
- **Modèle par variable d'environnement**, Flash par défaut ; coût = jetons × tarif en constantes.
- **Évaluation locale `bazar-eval`** : lit `claims` + GCS, exécute le même graphe avec des
  boîte de réception en mémoire (ni Pub/Sub ni fiches), corrigé YAML, rapport Markdown versionné.

## Risques

- [Darija mal comprise par Gemini 2.5] → mesurée ; consignes et exemples ajustés, chiffres à l'appui.
- [Compte de l'agent trop large] → droits limités à `sub_chat`, Firestore et lecture des médias.

## Questions ouvertes

- Gemini 3.5 Flash et 3.1 Pro ne répondent qu'en `global` (données hors UE garanties) : les
  inclure dans la comparaison ?

## Analyses et incohérences dans la fiche

La fiche est lue par un futur agent aiguilleur (spécialistes paiement, livraison…). Elle est un
seul document `fiches/{commande}` : champs de routage fermés, résumés, `incoherences` (phrases :
entre messages, ou entre messages et commande/client) et `analyses` (toutes, dans l'ordre
d'envoi). Les analyses existantes sont relues depuis ce champ (dédoublonnage) ; plus de
sous-collection. « Commande introuvable » est ajoutée par le code, jamais par le modèle.
Écarté : preuves et manques typés (redondants avec les analyses et le résumé).
