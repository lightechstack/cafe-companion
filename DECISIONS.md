# 🌿 DECISIONS & ARCHITECTURAL CHOICES — The Café Companion

*Follows Google Cloud Master Prompt (`http://g.dev/cloud/masterprompt`) specifications.*

---

## 1. Cloud Architecture & FinOps ($5 Budget Hard Cap)

| Layer | Service Selected | Why Selected | Monthly Cost Impact |
|---|---|---|---|
| **Hosting** | Cloud Run (v2) | Scales to 0 instances (`--min-instances 0`), CPU only allocated during request processing. | **$0.00** (inside free tier of 2M requests/month) |
| **Database** | Cloud Firestore (Native) | Native document DB, real-time sync capabilities, free tier includes 1GB storage + 50k reads/day. | **$0.00** (well inside free tier) |
| **AI Reasoning** | Gemini 3.5 Flash | Fastest, most cost-efficient flash model on Google Cloud Agent Platform (`global` endpoint). | **~$0.05 - $0.20** per demo cycle |
| **Build & Deploy** | Cloud Build + Artifact Registry | Automated container builds directly via `gcloud run deploy --source`. | **$0.00** (inside 120 free build-min/day) |
| **Security** | Dedicated Service Account + ADC | Least privilege IAM (`roles/aiplatform.user` + `roles/datastore.user`), no embedded API keys. | **$0.00** |

**Estimated Total Monthly Spend:** **<$0.50 / month** (well within the $5.00 limit).

---

## 2. Agentic Tool Calling & Guardrails

The conversational AI Barista operates on a **human-in-the-loop confirmation guardrail**:
1. **Discovery & Recommendation:** Queries Firestore menu via `get_menu` and matches flavor profiles.
2. **Contextual Recognition:** Fetches returning customer profile via `get_customer_preferences` (e.g. Maya's iced/lightly sweet preference).
3. **Queue Awareness:** Predicts wait times dynamically using `predict_wait_time` based on active tickets.
4. **Guardrail:** The agent *never* places an order automatically until the guest explicitly confirms items, customizations, and pricing in the dialogue.

---

## 3. Experience & Aesthetic Design ("Vibey Café")

- **Theme Palette:** Specialty coffee aesthetic — warm espresso, aged cream parchment, brushed brass accents, botanical sage green, terracotta glow.
- **Audio Ambience:** Integrated Lo-Fi Café acoustic player (ambient rain, vinyl crackle, espresso machine sounds) to create a multi-sensory café atmosphere.
- **Micro-Interactions:** Smooth pill filters, glassmorphic cards, live order stepper, ticket print animations, and sentiment mood gauges.
- **Dual Perspectives:**
  - **Customer View:** AI concierge, visual menu with pairing tags, interactive cart, vibe-check rating bar.
  - **Barista Team Console:** Live Kanban order board with one-tap status updates, real-time Gemini Room Pulse synthesis, and crowd flow alerts.
