# CLAUDE.md

## What this repo is

Vibe-coded event project: a café ordering agent. FastAPI backend in `backend/`, React and Vite frontend in `frontend/`, Gemini on Vertex AI, Firestore, one Cloud Run service. Known gaps are listed in the README.

## Build/test

- Backend: `pip install -r backend/requirements.txt`, then `USE_MEMORY_STORE=1 uvicorn backend.main:app --port 8080`.
- Frontend: `cd frontend && npm install && npm run dev`.
- There are no tests.

## Deploy

`infra/setup.sh`, then `gcloud run deploy` as shown in the README. Both need `GCP_PROJECT_ID`. Deploying costs money: ask first.

## Secrets

No keys in the repo. The app uses Application Default Credentials locally and the Cloud Run service account in production. Never commit a project ID, a service URL or an email address.
