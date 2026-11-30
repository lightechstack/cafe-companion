#!/usr/bin/env bash
# ==============================================================================
# The Café Companion — Teardown Script (Master Prompt Phase 6)
# ==============================================================================

set -euo pipefail

PROJECT_ID="${GCP_PROJECT_ID:?Set GCP_PROJECT_ID to your Google Cloud project ID}"
REGION="${GCP_REGION:-us-central1}"
SERVICE_NAME="cafe-companion"
SA_EMAIL="cafe-companion-sa@${PROJECT_ID}.iam.gserviceaccount.com"

echo "⚠️ Are you sure you want to teardown ${SERVICE_NAME} on ${PROJECT_ID}? (y/N)"
read -r CONFIRM
if [[ "${CONFIRM}" =~ ^[Yy]$ ]]; then
  echo "Deleting Cloud Run service..."
  gcloud run services delete "${SERVICE_NAME}" --region="${REGION}" --project="${PROJECT_ID}" --quiet || true

  echo "Removing service account..."
  gcloud iam service-accounts delete "${SA_EMAIL}" --project="${PROJECT_ID}" --quiet || true

  echo "Teardown complete."
else
  echo "Teardown cancelled."
fi
