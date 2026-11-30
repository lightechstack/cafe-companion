#!/usr/bin/env bash
# ==============================================================================
# The Café Companion — Google Cloud Infrastructure Setup Script
# Designed according to Master Prompt standards (g.dev/cloud/masterprompt)
# ==============================================================================

set -euo pipefail

PROJECT_ID="${GCP_PROJECT_ID:?Set GCP_PROJECT_ID to your Google Cloud project ID}"
REGION="${GCP_REGION:-us-central1}"
SA_NAME="cafe-companion-sa"
SA_EMAIL="${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"

echo "☕ [1/5] Setting active project and default region..."
gcloud config set project "${PROJECT_ID}"
gcloud config set run/region "${REGION}"

echo "⚡ [2/5] Enabling required Google Cloud APIs..."
# Enable Cloud Run, Firestore, Vertex AI / Agent Platform, Cloud Build, and Artifact Registry
gcloud services enable \
  run.googleapis.com \
  firestore.googleapis.com \
  aiplatform.googleapis.com \
  cloudbuild.googleapis.com \
  artifactregistry.googleapis.com \
  --project="${PROJECT_ID}"

echo "🔒 [3/5] Creating dedicated runtime Service Account with least privilege..."
if ! gcloud iam service-accounts describe "${SA_EMAIL}" --project="${PROJECT_ID}" &>/dev/null; then
  gcloud iam service-accounts create "${SA_NAME}" \
    --display-name="Cafe Companion Runtime Service Account" \
    --project="${PROJECT_ID}"
fi

# Bind least-privilege roles: AI inferencing + Firestore data access
gcloud projects add-iam-policy-binding "${PROJECT_ID}" \
  --member="serviceAccount:${SA_EMAIL}" \
  --role="roles/aiplatform.user" \
  --condition=None --quiet

gcloud projects add-iam-policy-binding "${PROJECT_ID}" \
  --member="serviceAccount:${SA_EMAIL}" \
  --role="roles/datastore.user" \
  --condition=None --quiet

echo "🗄️ [4/5] Initializing Firestore database in Native mode (if not exists)..."
if ! gcloud firestore databases list --project="${PROJECT_ID}" --format="value(name)" | grep -q "(default)"; then
  gcloud firestore databases create \
    --location="${REGION}" \
    --type=firestore-native \
    --project="${PROJECT_ID}"
else
  echo "Firestore (default) already exists."
fi

echo "🚀 [5/5] Infrastructure setup complete! Next: run 'gcloud run deploy' or execute Phase 5."
