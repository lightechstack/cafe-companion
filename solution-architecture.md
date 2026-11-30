# Google Cloud solution architecture: The Café Companion

## 1. Executive summary and workload overview

**The Café Companion** is an AI-powered café experience application and multi-agent assistant designed for both customers and café teams, deployed on Google Cloud (`us-central1`). It focuses on three core pillars from the problem statement:

1. **Smarter Ordering**: Conversational ordering with Gemini on Vertex AI, customer preference memory, dietary awareness, and tailored drink/pastry pairings.
2. **Better Waits**: Real-time queue-aware wait-time estimation, live order readiness countdowns, and an hourly "best time to visit" crowd forecast.
3. **Understand the Room**: Real-time feedback capture and Gemini-powered sentiment synthesis that surfaces live mood scores, recurring themes, bottlenecks, and actionable prompts for the café team.

The workload runs as a containerized full-stack application on **Cloud Run** (`us-central1`), backed by **Vertex AI (Gemini Flash)** for low-latency conversational orchestration and sentiment synthesis, and **Cloud Firestore (Native mode)** for real-time operational state, preference memory, queue telemetry, and feedback streams.

## 2. Requirements and current state

### 2.1. Functional requirements

* **Business processes**:
  * **Customer ordering & personalization**: Guests browse or chat naturally with the Barista Companion to customize drinks (milk, sweetness, temperature, espresso shots, dietary tags), get tailored recommendations, and place orders.
  * **Wait-time & crowd intelligence**: Customers see dynamic prep wait estimates calculated from active queue items and station complexity (espresso bar vs. batch brew vs. kitchen), track their order from *Queued* → *Preparing* → *Ready*, and inspect predicted best times to visit.
  * **Team queue & room pulse**: Café staff manage active orders across prep stages and view a live "Understand the Room" dashboard summarizing customer sentiment, praise/friction themes, and AI-recommended interventions.
* **Activities and use cases**:
  * Natural-language order placement and modification (`place_order`, `get_menu`, `get_customer_preferences`).
  * Live wait-time and best-time-to-visit calculation (`predict_wait_time`, `get_best_visit_times`).
  * Customer feedback submission and live café-team sentiment brief (`submit_feedback`, `get_room_pulse`).

### 2.2. Non-functional requirements

* **Security**: Application Default Credentials (ADC) in local dev and dedicated least-privilege Cloud Run runtime service account in production (`roles/aiplatform.user`, `roles/datastore.user`, `roles/logging.logWriter`); input validation on all API endpoints; no static service account keys.
* **Reliability**: Stateless Cloud Run application tier backed by persistent Cloud Firestore in `us-central1`; graceful fallback calculations when external model calls are throttled or unavailable.
* **Cost**: Scale-to-zero serverless Cloud Run (`min-instances=0`), lightweight `gemini-2.5-flash` inference, and Firestore document reads scoped to active café state.
* **Operations**: Structured JSON logging routed to Cloud Logging, health/readiness endpoints (`/api/health`), and deterministic seeding for demo/pop-up readiness.
* **Performance**: Sub-second REST/UI updates for queue & wait-time state; fast streaming/single-turn Gemini tool calls for conversational ordering.
* **Sustainability**: Serverless scale-to-zero compute and Flash-tier model routing to minimize idle energy and inference footprint.

### 2.3. Current state

* **Current infrastructure**: Greenfield Google Cloud project created for the event with billing enabled and required APIs (`aiplatform.googleapis.com`, `run.googleapis.com`, `cloudbuild.googleapis.com`, `artifactregistry.googleapis.com`, `firestore.googleapis.com`) enabled.
* **Pain points and drivers**: Standard café ordering apps separate static menus, opaque wait times, and post-visit surveys. Unifying these into a conversational AI companion and real-time team pulse closes the loop between guest experience and barista operations.

### 2.4. Dependencies

* **Internal dependencies**: Vertex AI Gemini API, Cloud Firestore Native database `(default)` in `us-central1`, Cloud Build, Artifact Registry, Cloud Run, Cloud Logging.
* **External dependencies**: None required (self-contained realistic café catalog, queue telemetry, and seed feedback data included for immediate demonstration).

## 3. Technical decomposition of the workload

1. **Web Experience Layer (React + Vite SPA)**:
   * **Customer Companion Mode**: Conversational Barista AI chat, interactive menu & cart, preference profile pills, live order readiness tracker, wait-time & best-time-to-visit visualizer, and quick vibe/feedback submission.
   * **Café Team Console Mode**: Live order queue board (Queued / Preparing / Ready), station load indicators, and the **Understand the Room** live sentiment gauge, feedback stream, and AI action plan.
2. **Backend & Agent Orchestration Layer (Python FastAPI + Google GenAI / ADK-style Multi-Tool Orchestrator)**:
   * Routes customer chat through tool-enabled Gemini 2.5 Flash calls (`get_menu`, `get_customer_preferences`, `predict_wait_time`, `place_order`, `get_best_visit_times`).
   * Computes deterministic station-aware wait times and hourly crowd curves from Firestore operational state.
   * Synthesizes live customer feedback and wait-time telemetry into structured team insights using Gemini.
3. **Operational & Memory Store (Cloud Firestore)**:
   * Collections: `menu_items`, `customer_profiles`, `orders`, `feedback`, `hourly_forecast`.

## 4. Proposed solution architecture

### 4.1. Google Cloud products and features mapping

| Component | Recommended Google Cloud product/feature | Justification | Alternatives considered | Pros and cons of alternatives |
| :--- | :--- | :--- | :--- | :--- |
| **Frontend & API Runtime** | **Cloud Run** (`us-central1`) | Serves both the compiled React SPA and FastAPI agent backend from one scalable, scale-to-zero container. | GKE, Firebase App Hosting | **Pros**: Fine-grained cluster control (GKE) or automated GitHub builds (Firebase). <br> **Cons**: GKE adds operational & cost overhead; single Cloud Run service keeps demo deployment cohesive and fast. |
| **Model Runtime & Selection** | **Vertex AI — Gemini 2.5 Flash** | Fast, cost-efficient tool calling and structured JSON output for conversational ordering and real-time sentiment analysis. | Gemini Pro, self-hosted Gemma on Cloud Run | **Pros**: Deeper reasoning (Pro) or open-weights control (Gemma). <br> **Cons**: Higher latency/cost (Pro) or GPU/container overhead (Gemma). |
| **Operational & Preference Store** | **Cloud Firestore (Native mode)** | Serverless NoSQL document store with low-latency reads/writes for live orders, customer preferences, and feedback streams. | Cloud SQL, Memorystore for Redis | **Pros**: Relational ACID joins (Cloud SQL) or sub-ms cache (Memorystore). <br> **Cons**: Higher base cost and VPC connector/instance management overhead. |
| **Build & Container Registry** | **Cloud Build + Artifact Registry** | Managed container builds directly from source (`gcloud run deploy --source .`). | Local Docker push | **Pros**: Local build cache. <br> **Cons**: Requires local Docker daemon and manual registry setup. |
| **Observability** | **Cloud Logging & Cloud Monitoring** | Automatic stdout/stderr structured log ingestion and request/latency metrics from Cloud Run. | Custom log shippers | **Pros**: Vendor portability. <br> **Cons**: Extra agents and maintenance. |

### 4.2. Architecture diagram

```mermaid
flowchart LR
    Customer(["Customer Web UI"]) -->|"HTTPS"| CloudRun["Cloud Run Service (us-central1)<br/>React SPA + FastAPI"]
    Team(["Café Team Console"]) -->|"HTTPS"| CloudRun

    subgraph AgentLayer["AI Agent & Domain Services"]
        Barista["Smarter Ordering Agent<br/>(Tool-Calling Gemini 2.5 Flash)"]
        WaitEngine["Better Waits Engine<br/>(Queue & Hourly Forecast)"]
        RoomPulse["Understand the Room<br/>(Live Sentiment Synthesizer)"]
    end

    CloudRun --> Barista
    CloudRun --> WaitEngine
    CloudRun --> RoomPulse

    Barista -->|"Vertex AI SDK"| Vertex["Vertex AI<br/>Gemini 2.5 Flash"]
    RoomPulse -->|"Vertex AI SDK"| Vertex

    Barista <-->|"Preferences, Menu, Orders"| Firestore[("Cloud Firestore<br/>(default, us-central1)")]
    WaitEngine <-->|"Active Queue & Crowd Data"| Firestore
    RoomPulse <-->|"Live Feedback & Alerts"| Firestore
    CloudRun -->|"Structured Logs & Metrics"| Ops["Cloud Logging & Monitoring"]
```

### 4.3. Architecture description

* **Data flow**: Customer messages and UI actions hit the FastAPI backend on Cloud Run. The Ordering Agent loads menu items, customer preferences, and live queue wait times from Firestore, invokes Gemini 2.5 Flash on Vertex AI with function declarations, and commits confirmed orders back to Firestore. Customer feedback entries are stored in Firestore and aggregated with active queue delays by the Room Pulse synthesizer to generate live sentiment scores and barista action cards.
* **Tasks/control flow**: Cloud Run scales container instances automatically (`0` to `4` for pop-up scale). All Google Cloud API calls authenticate automatically via Application Default Credentials (ADC) locally and the attached Cloud Run service account in production.

## 5. Design and configuration recommendations

### 5.1. Security, privacy, and compliance
* **Access control**: Use a dedicated least-privilege runtime service account for Cloud Run (`roles/aiplatform.user`, `roles/datastore.user`), avoiding static keys.
* **Data protection**: TLS in transit via Cloud Run managed HTTPS; Google-managed encryption at rest in Firestore; prompt-input sanitization and schema validation via Pydantic.

### 5.2. Reliability
* **Redundant deployment**: Regional Cloud Run deployment in `us-central1` with automated health checks (`/api/health`) and deterministic fallback logic if Gemini API calls experience transient errors.

### 5.3. Operational excellence
* **Monitoring and logging**: Structured logs to Cloud Logging; request latency and error-rate tracking in Cloud Monitoring.

### 5.4. Cost optimization
* **Sizing and scaling**: Scale-to-zero Cloud Run (`--min-instances=0`) and `gemini-2.5-flash` for low per-request token cost.

### 5.5. Performance efficiency
* **Database and query optimization**: Compact menu and queue snapshots cached briefly in-memory or fetched via bounded Firestore queries (`orders` filtered/ordered by timestamp) to keep agent turns fast.

### 5.6. Sustainability
* **Serverless & SLM-tier inference**: Zero idle compute footprint and Flash-class inference minimize compute and energy usage.
