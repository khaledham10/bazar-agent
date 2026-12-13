#!/usr/bin/env bash
# Déclenche un passage de l'agent (ou `verifier` : répond sans rien lire ni écrire).
#   scripts/declencher.sh            → passage : traite les messages en attente, renvoie le bilan
#   scripts/declencher.sh verifier   → l'agent est-il prêt ?
set -euo pipefail
METHODE="${1:-query}"
PROJET="${AGENT_PROJET:-metal-calculus-508111-p8}"
REGION="europe-west1"
AGENT_ID="${AGENT_ID:-3010763003525070848}"
URL="https://${REGION}-aiplatform.googleapis.com/v1/projects/${PROJET}/locations/${REGION}/reasoningEngines/${AGENT_ID}:query"
curl -sS -X POST "$URL" \
  -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  -H "Content-Type: application/json" \
  -d "{\"class_method\": \"${METHODE}\", \"input\": {}}"
