#!/usr/bin/env bash
# Déclenche un passage de l'agent (Cloud Run, privé : jeton d'identité de l'opérateur).
#   scripts/declencher.sh          → POST /passages : traite les messages en attente, renvoie le bilan
#   scripts/declencher.sh sante    → GET /sante : l'agent est-il prêt ? (ne lit ni n'écrit rien)
set -euo pipefail
PROJET="${AGENT_PROJET:-metal-calculus-508111-p8}"
URL="${AGENT_URL:-$(gcloud run services describe agent-reclamation --project "$PROJET" \
  --region europe-west1 --format 'value(status.url)')}"
JETON="$(gcloud auth print-identity-token)"
if [[ "${1:-}" == "sante" ]]; then
  curl -sS "$URL/sante" -H "Authorization: Bearer $JETON"
else
  curl -sS -X POST "$URL/passages" -H "Authorization: Bearer $JETON" --max-time 3620
fi
echo
