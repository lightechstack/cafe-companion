# ☕ The Café Companion — Solstice Roastery & Café

> An AI-powered specialty café operating system and intelligent guest experience platform built exclusively with Google Cloud technology for the **Google builder pop-up** hackathon.

**How this was built:** built solo in one session at a Google Cloud event, mostly with AI coding tools (vibe coding). I chose the architecture, the Google Cloud services and the agent's tools, and I reviewed the IAM, deploy and teardown scripts. The application code is as generated, with small fixes. The live demo is offline because the event project's billing has ended. See [Known gaps](#known-gaps).

[![AI Engine Gemini 3.5 Flash](https://img.shields.io/badge/AI%20Model-Gemini%203.5%20Flash-34A853?logo=google&logoColor=white)](https://cloud.google.com/vertex-ai)
[![Database Firestore](https://img.shields.io/badge/Database-Cloud%20Firestore-FFCA28?logo=firebase&logoColor=black)](https://cloud.google.com/firestore)
[![License MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**📍 GCP Region:** `us-central1` (Inference via Google Cloud Agent Platform / Enterprise Gemini)

---

## 📖 Table of Contents
1. [Project Overview & Problem Statement](#-project-overview--problem-statement)
2. [Key Features & Selected Pillars](#-key-features--selected-pillars)
3. [Complete Technology Stack & Tools Used](#-complete-technology-stack--tools-used)
4. [AI Barista Agent Tools (Function Declarations)](#-ai-barista-agent-tools-function-declarations)
5. [System Architecture & Data Flow](#-system-architecture--data-flow)
6. [How This Was Built (Step-by-Step Build Log)](#-how-this-was-built-step-by-step-build-log)
7. [Directory Structure](#-directory-structure)
8. [Local Development & Setup Guide](#-local-development--setup-guide)
9. [Deployment Guide (Google Cloud Run)](#-deployment-guide-google-cloud-run)
10. [FinOps & Budget Optimization ($5 Hard Cap)](#-finops--budget-optimization-5-hard-cap)
11. [Known gaps](#known-gaps)
12. [License](#-license)

---

## 🎯 Project Overview & Problem Statement

### The Hackathon Challenge
> **"Design a smarter café experience powered by AI."**  
> Cafés are places to work, meet, connect, and unwind. The challenge is to create an application or AI agent that makes the café experience more personal, convenient, and connected for both customers and café teams.  
> **Mandatory:** Your solution must use Google technology.

### My Solution: The Café Companion
I designed and deployed an end-to-end, multi-sensory web application and autonomous agent service that seamlessly bridges **Customer Delight** with **Artisan Barista Efficiency**.

---

## 🌟 Key Features & Selected Pillars

### 1. Smarter Ordering (Conversational AI Barista)
- **Autonomous Tool-Calling Agent:** Powered by **Gemini 3.5 Flash** on the Google Cloud Agent Platform with a multi-step execution loop (up to 6 tool iterations per conversation turn).
- **Personalized Profile Recall:** Recognizes returning guests by name, reads their saved taste profiles from Cloud Firestore, and suggests orders tailored to milk choice, sweetness, and temperature.
- **Flavor & Dietary Pairings:** Proactively recommends complementary bakery items (e.g., *Cardamom Oat Latte* paired with *Twice-Baked Almond Croissant*).
- **Human-in-the-Loop Guardrail:** The AI *never* submits an order without explicit customer confirmation of items, customizations, and pricing.

### 2. Better Waits (Station-Aware Predictive Pacing)
- **Workstation Bottleneck Detection:** Independently models queue depths across 3 dedicated stations:
  - ☕ **Espresso Bar** (pulled shots, steaming, latte art)
  - 🧊 **Cold Bar & Tea** (cold brews, matcha whisking, tonics)
  - 🥐 **Bakery & Kitchen** (croissant warming, avocado tartines)
- **Real-Time Wait Estimates:** Predicts order wait down to the minute.
- **Daily Flow Forecast & "Best Window to Visit":** Hourly wait predictions highlighting optimal visit times with open seating and zero queue pressure.
- **Visual Live Order Stepper:** Real-time polling tracker showing order progression: *Ticket Received ➔ Artisan Barista Preparing ➔ Ready at Counter!*

### 3. Understand the Room (Gemini Room Pulse Console)
- **Live Guest Feedback Ticker:** Real-time star ratings and multi-mood check-ins (*Delighted*, *Relaxed*, *Focused*, *Inspired*, *Rushed*).
- **AI Sentiment Synthesis:** Automatically aggregates feedback comments and queue load to calculate a live **0–100 Sentiment Score** with dynamic mood labels (*Vibey & Harmonious*, *Steady Flow*, *Needs Attention*).
- **Actionable Team Insights:** Highlights operational friction points (e.g., espresso backlog) and generates actionable barista interventions.
- **Barista Kanban Board:** Live 3-column ticket manager (*Queued / In Prep / Ready at Bar*) with one-tap status advancement.

### 4. Aesthetic & Sensory Ambiance
- **Editorial Specialty Coffee Theme:** Warm espresso noir (`#15110e`), aged parchment cream (`#f5ede4`), brushed brass (`#d4af37`), and botanical sage accents (`#7d9d85`).
- **Built-in Lo-Fi Ambient Audio Synthesizer:** Real-time brown noise and low-pass filtered audio mimicking gentle coffee shop background rain and warm grinder hum with an animated equalizer.

---

## 🛠️ Complete Technology Stack & Tools Used

### Google Cloud Platform & AI
| Tool / Technology | Version / Type | Role in Project |
|---|---|---|
| **Google Cloud Run (v2)** | Serverless Container | Hosts the unified FastAPI backend and compiled React 18 single-page app. Configured with `--min-instances 0` to scale to zero when idle. |
| **Gemini 3.5 Flash** | `gemini-3.5-flash` | Foundation model via Google Cloud Agent Platform (`global` endpoint) executing function calling and room pulse synthesis. |
| **Google Cloud Firestore** | Native Mode (`(default)`) | Serverless NoSQL document database storing menu items, guest profiles, orders, and feedback. |
| **Google Cloud Build** | Dockerfile build | Builds the container from source with the repository's multi-stage Dockerfile and pushes it to Artifact Registry. |
| **Google Artifact Registry** | Docker Repository | Manages versioned container images for Cloud Run deployments. |
| **Google Cloud IAM** | Least-Privilege SA | Dedicated runtime Service Account (`cafe-companion-sa`) with `roles/aiplatform.user` and `roles/datastore.user`. |
| **Google Cloud Logging** | Default Cloud Run logs | Request and error logs for Cloud Run revisions. |
| **Google Cloud CLI (`gcloud`)** | Version `594.0.1` | Automated infrastructure provisioning, API enablement, and deployments. |

### Backend Stack (Python 3.12)
| Library / Framework | Version | Purpose |
|---|---|---|
| **FastAPI** | `^0.115.0` | High-performance asynchronous REST API framework. |
| **Uvicorn** | `^0.32.0` | ASGI web server serving REST endpoints and static SPA files. |
| **google-genai** | `^1.0.0` | Official Google GenAI SDK for Gemini Interactions & Tool Calling (`vertexai=True`). |
| **google-cloud-firestore** | `^2.19.0` | Official Google Cloud client library for Firestore CRUD and real-time queries. |
| **Pydantic** | `^2.9.0` | Schema validation and serialization for menu, orders, feedback, and chat messages. |
| **pytest & httpx** | `^8.3.0` | Listed in requirements. No tests are written yet. |

### Frontend Stack (Node.js 20 & React 18)
| Tool / Library | Version | Purpose |
|---|---|---|
| **React 18** | `^18.3.1` | Declarative component UI library for Customer & Team views. |
| **Vite** | `^5.4.21` | Next-generation frontend build tool and local dev server. |
| **Web Audio API** | Native Browser API | Custom synthesized ambient Lo-Fi coffee shop sound generator. |
| **CSS3 Custom Properties** | Native | Complete dark specialty coffee design tokens, glassmorphism, and responsive layouts. |

---

## 🤖 AI Barista Agent Tools (Function Declarations)

The conversational agent in `backend/agent.py` uses Gemini tool calling (`FunctionDeclaration`) with an iterative reasoning loop:

```mermaid
flowchart TD
    User["Guest Message in Chat"] --> Gemini["Gemini 3.5 Flash (Agent Loop)"]
    Gemini --> Decision{"Tool Required?"}
    Decision -- Yes --> ToolCall["Execute Autonomous Tool"]
    ToolCall --> T1["get_menu()"]
    ToolCall --> T2["get_customer_preferences(name)"]
    ToolCall --> T3["predict_wait_time(item_ids)"]
    ToolCall --> T4["get_wait_summary()"]
    ToolCall --> T5["place_order(name, items, notes)"]
    T1 & T2 & T3 & T4 & T5 --> Firestore[("Cloud Firestore")]
    Firestore --> ToolResult["Tool Result Returned"]
    ToolResult --> Gemini
    Decision -- No --> FinalReply["Final Conversational Response"]
    FinalReply --> User
```

### Detailed Tool Specifications:
1. **`get_menu()`**
   - *Description:* Returns complete menu catalog with categories, flavor notes, dietary tags (`dairy-free`, `vegan`, `low-sugar`), prep times, and prices.
2. **`get_customer_preferences(customer_name: str)`**
   - *Description:* Fetches returning guest profile including saved milk choices, sweetness preferences, dietary constraints, and past favorites.
3. **`predict_wait_time(item_ids: list[str])`**
   - *Description:* Calculates dynamic wait times based on live station load in the kitchen.
4. **`get_wait_summary()`**
   - *Description:* Provides station-by-station wait times and daily hourly crowd forecasts.
5. **`place_order(customer_name: str, items: list, notes: str)`**
   - *Description:* Creates an official ticket in Cloud Firestore with ticket number, total price, and station routing.

---

## 🏗️ System Architecture & Data Flow

```mermaid
graph TB
    subgraph Client["Browser Client (React 18 SPA)"]
        CV["Customer Experience View\n• AI Barista Chat\n• Visual Menu & Cart\n• Live Order Stepper\n• Vibe Check Form\n• Lo-Fi Audio Player"]
        TV["Barista Command Console\n• 3-Lane Kanban Queue\n• Gemini Room Pulse\n• Real-Time Feedback Ticker"]
    end

    subgraph GCP["Google Cloud Platform (your project)"]
        subgraph CloudRun["Cloud Run Service (cafe-companion)"]
            FASTAPI["FastAPI REST API / Static SPA Host (Uvicorn :8080)"]
            AGENT["BaristaChatAgent\n(Multi-Turn Tool Calling Loop)"]
            ENGINE["Station-Aware Wait Engine\n(Espresso / Cold Bar / Bakery)"]
        end

        subgraph AI["Google Cloud Agent Platform / Vertex AI"]
            GEMINI["Gemini 3.5 Flash (Global Endpoint)"]
        end

        subgraph Storage["Database & State"]
            FS[("Cloud Firestore (Native Mode)\n• menu/\n• customer_preferences/\n• orders/\n• feedback/")]
        end
    end

    Client -->|HTTPS / REST API| FASTAPI
    FASTAPI --> AGENT
    FASTAPI --> ENGINE
    AGENT -->|Function Calling| GEMINI
    AGENT -->|Read / Write| FS
    ENGINE -->|Queue Query| FS
```

---

## 🚀 How This Was Built (Step-by-Step Build Log)

### Phase 1: Problem Definition & Solution Architecture
- Analyzed the hackathon prompt requirements: **Smarter Ordering**, **Better Waits**, **Understand the Room** using Google Cloud technology.
- Authored the architectural blueprint ([`solution-architecture.md`](solution-architecture.md)).

### Phase 2: Google Cloud Infrastructure & Permissions Setup
- Authenticated the `gcloud` CLI and created a new Google Cloud project for the event.
- Enabled required GCP APIs: `run.googleapis.com`, `firestore.googleapis.com`, `aiplatform.googleapis.com`, `cloudbuild.googleapis.com`, `artifactregistry.googleapis.com`.
- Created Cloud Firestore database `(default)` in Native mode (`us-central1`).
- Installed 220 official Google Agent Skills via `npx skills add https://github.com/google/skills`.

### Phase 3: Backend & Agent Development
- Implemented `backend/models.py` with Pydantic schemas for menu items, customer profiles, orders, and room pulse insights.
- Built `backend/seed_data.py` with 11 artisan menu items, pre-configured customer profiles (Maya, Elena, Marcus), and baseline hourly wait distributions.
- Built `backend/wait_engine.py` to calculate workstation-specific load plying espresso, cold bar, and bakery prep algorithms.
- Built `backend/store.py` providing seamless Cloud Firestore persistence with automatic fallback to in-memory mode for unit testing.
- Built `backend/agent.py` implementing `BaristaChatAgent` with Gemini 3.5 Flash tool calling and `synthesize_room_pulse()`.
- Built `backend/main.py` exposing REST endpoints (`/api/menu`, `/api/orders`, `/api/wait-summary`, `/api/feedback`, `/api/room-pulse`, `/api/chat`, `/api/demo/reset`).

### Phase 4: Frontend Development & Aesthetic Redesign
- Initialized React 18 + Vite frontend with custom styling tokens.
- Created `frontend/src/api.js` client wrapping all backend endpoints.
- Built `frontend/src/components/CustomerView.jsx` featuring conversational chat, visual menu with cart, live order tracking stepper, and vibe check feedback form.
- Built `frontend/src/components/TeamView.jsx` featuring 3-column ticket Kanban, Gemini Room Pulse sentiment gauge, and live feedback stream.
- Built `frontend/src/components/LoFiPlayer.jsx` using browser Web Audio API to synthesize relaxing coffee shop rain and warm grinder hum.
- Designed complete dark specialty coffee aesthetic system in `frontend/src/index.css`.

### Phase 5: Containerization & Cloud Run Deployment
- Authored a multi-stage `Dockerfile`:
  - **Stage 1 (Node.js 20):** Compiles React SPA using Vite (`npm run build`).
  - **Stage 2 (Python 3.12):** Installs FastAPI backend dependencies and copies compiled frontend bundle to `frontend/dist/`.
- Deployed from source with Cloud Build (it uses the Dockerfile):
  ```bash
  gcloud run deploy cafe-companion \
    --source . \
    --region us-central1 \
    --allow-unauthenticated \
    --min-instances 0 \
    --max-instances 4 \
    --memory 1Gi \
    --set-env-vars GCP_PROJECT_ID=YOUR_PROJECT_ID,GCP_LOCATION=global,GEMINI_MODEL=gemini-3.5-flash,GOOGLE_GENAI_USE_ENTERPRISE=TRUE
  ```

### Phase 6: Live Verification & Testing
Manual checks during the event on 29 Nov 2026. The demo is now offline.
- Tested live health endpoint (`/api/health`) ➔ `HTTP 200 OK`.
- Verified autonomous conversational ordering with Gemini 3.5 Flash:
  - AI Barista recognized customer name "Maya", fetched her saved preference for iced/lightly sweet oat milk, recommended food pairings, estimated wait time (~7 min), and placed **Ticket #105** directly into Cloud Firestore.
- Verified Barista Console Kanban board updated with ticket in real time.

---

## 📁 Directory Structure

```
cafe-companion/
├── Dockerfile                         # Multi-stage container build (Node.js + Python)
├── README.md                          # Comprehensive project documentation
├── DECISIONS.md                       # Architectural choices & FinOps rationale
├── solution-architecture.md           # Original architecture document
├── .gcloudignore                      # Excludes node_modules, dist, venv from build
│
├── backend/                           # FastAPI Python 3.12 Backend
│   ├── __init__.py
│   ├── main.py                        # FastAPI routes & static SPA mounting
│   ├── config.py                      # Environment configuration & settings
│   ├── models.py                      # Pydantic schemas (Menu, Order, Chat, Pulse)
│   ├── agent.py                       # BaristaChatAgent (Gemini 3.5 Flash + Tools)
│   ├── store.py                       # Cloud Firestore & in-memory data store
│   ├── seed_data.py                   # Artisan menu, profiles, seed orders & feedback
│   ├── wait_engine.py                 # Multi-station wait time prediction engine
│   └── requirements.txt               # Python package dependencies
│
├── frontend/                          # React 18 + Vite Frontend SPA
│   ├── index.html                     # HTML5 shell with Google Fonts
│   ├── package.json                   # Frontend npm package dependencies
│   ├── vite.config.js                 # Vite build configuration with API proxy
│   └── src/
│       ├── main.jsx                   # React root entrypoint
│       ├── App.jsx                    # Header, view switcher, footer shell
│       ├── api.js                     # REST API client
│       ├── index.css                  # Specialty coffee aesthetic design system
│       └── components/
│           ├── CustomerView.jsx       # Customer chat, menu, order tracking & feedback
│           ├── TeamView.jsx           # Barista Kanban & Gemini Room Pulse console
│           └── LoFiPlayer.jsx         # Web Audio API ambient café noise player
│
└── infra/                             # Google Cloud Infrastructure Scripts
    ├── setup.sh                       # Idempotent GCP provisioning script
    └── teardown.sh                    # Resource cleanup script
```

---

## 💻 Local Development & Setup Guide

### Prerequisites
- Python 3.11+
- Node.js 18+ and npm
- Google Cloud CLI (`gcloud`) authenticated with a GCP project

### 1. Clone & Configure Workspace
```bash
git clone <repo-url>
cd cafe-companion
```

### 2. Run Backend Locally
```bash
# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r backend/requirements.txt

# Run backend (uses in-memory store for quick local development)
export USE_MEMORY_STORE=1
export GCP_PROJECT_ID=YOUR_PROJECT_ID
export GCP_LOCATION=global
export GEMINI_MODEL=gemini-3.5-flash
uvicorn backend.main:app --port 8080 --reload
```

### 3. Run Frontend Locally
In a separate terminal:
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser. The Vite development server automatically proxies `/api/*` calls to `http://localhost:8080`.

---

## ☁️ Deployment Guide (Google Cloud Run)

To deploy your own instance to Google Cloud:

```bash
# 1. Set your target project
gcloud config set project YOUR_PROJECT_ID
gcloud config set run/region us-central1

# 2. Run the bootstrap setup script
chmod +x infra/setup.sh
./infra/setup.sh

# 3. Deploy directly to Cloud Run
gcloud run deploy cafe-companion \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --min-instances 0 \
  --max-instances 4 \
  --memory 1Gi \
  --cpu 1 \
  --set-env-vars GCP_PROJECT_ID=YOUR_PROJECT_ID,GCP_LOCATION=global,GEMINI_MODEL=gemini-3.5-flash,GOOGLE_GENAI_USE_ENTERPRISE=TRUE \
  --project YOUR_PROJECT_ID \
  --quiet
```

---

## 💰 FinOps & Budget Optimization ($5 Hard Cap)

Designed in strict accordance with the **Google Cloud Master Prompt** (`g.dev/cloud/masterprompt`) to aim for near-zero operational costs. The figures below are estimates, not measured:

1. **Cloud Run Scales to Zero:** `--min-instances 0` ensures zero CPU/memory billing during idle periods. 2 million requests per month are free.
2. **Cloud Firestore Free Tier:** 1 GB storage, 50,000 document reads/day, and 20,000 document writes/day easily cover all café operations.
3. **Gemini 3.5 Flash Cost Efficiency:** Utilizes Google's fastest flash-tier model on the Agent Platform global endpoint, costing fractions of a cent per conversational turn.
4. **Estimated Monthly Operating Cost:** **<$0.50 / month**, safely below the $5.00 threshold.

---

## Known gaps

This is a vibe-coded event project. These gaps are known and not fixed:

- No tests. `pytest` and `httpx` are in `backend/requirements.txt`, but there are no test files.
- No authentication. Anyone who can reach the service can chat (each message is a paid Gemini call) and call `POST /api/demo/reset`.
- CORS allows every origin (`allow_origins=["*"]` in `backend/main.py`).
- "Real-time" means polling. The UI refreshes every 6 to 20 seconds with `setInterval`.
- If a Gemini call fails, chat has no fallback reply. Only the Room Pulse summary has a fallback.
- Cost figures are estimates. They were not measured.
- I have not reviewed every line of the generated application code.
- `DECISIONS.md` and `solution-architecture.md` are AI-generated planning documents. Where they disagree with the code, the code is correct.

---

## 📄 License
Licensed under the MIT License. See [LICENSE](LICENSE).
