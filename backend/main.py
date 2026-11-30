"""FastAPI application entry point for The Café Companion."""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.agent import BaristaChatAgent, synthesize_room_pulse
from backend.models import (
    ChatRequest,
    ChatResponse,
    CreateOrderRequest,
    FeedbackRequest,
    FeedbackRecord,
    MenuItem,
    OrderRecord,
    RoomPulseInsight,
    UpdateOrderStatusRequest,
    WaitSummary,
)
from backend.store import CafeStore
from backend.wait_engine import compute_wait_summary

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)

store: CafeStore
agent: BaristaChatAgent


@asynccontextmanager
async def lifespan(app: FastAPI):
    global store, agent
    store = CafeStore()
    agent = BaristaChatAgent(store)
    logger.info("Café Companion backend ready.")
    yield


app = FastAPI(
    title="The Café Companion API",
    description="AI-powered café ordering, wait-time prediction, and room pulse.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Health ───────────────────────────────────────────────────────────────────

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "cafe-companion"}


# ── Menu ─────────────────────────────────────────────────────────────────────

@app.get("/api/menu", response_model=list[MenuItem])
def get_menu():
    return store.list_menu()


# ── Customer profiles ────────────────────────────────────────────────────────

@app.get("/api/profile/{customer_name}")
def get_profile(customer_name: str):
    return store.get_customer_profile(customer_name)


# ── Orders ───────────────────────────────────────────────────────────────────

@app.get("/api/orders", response_model=list[OrderRecord])
def list_orders():
    return store.list_orders()


@app.post("/api/orders", response_model=OrderRecord, status_code=201)
def create_order(req: CreateOrderRequest):
    try:
        return store.create_order(req)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.patch("/api/orders/{order_id}", response_model=OrderRecord)
def update_order_status(order_id: str, req: UpdateOrderStatusRequest):
    order = store.update_order_status(order_id, req.status)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


# ── Wait times ───────────────────────────────────────────────────────────────

@app.get("/api/wait-summary", response_model=WaitSummary)
def wait_summary():
    orders = store.list_orders()
    return compute_wait_summary(orders)


# ── Feedback ─────────────────────────────────────────────────────────────────

@app.get("/api/feedback", response_model=list[FeedbackRecord])
def list_feedback():
    return store.list_feedback()


@app.post("/api/feedback", response_model=FeedbackRecord, status_code=201)
def add_feedback(req: FeedbackRequest):
    return store.add_feedback(req)


# ── Room Pulse ────────────────────────────────────────────────────────────────

@app.get("/api/room-pulse", response_model=RoomPulseInsight)
def room_pulse():
    return synthesize_room_pulse(store)


# ── AI Chat ───────────────────────────────────────────────────────────────────

@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    try:
        return agent.chat(req)
    except Exception as exc:
        logger.error("Chat error: %s", exc)
        raise HTTPException(status_code=500, detail="AI agent error — please try again.")


# ── Demo reset ────────────────────────────────────────────────────────────────

@app.post("/api/demo/reset")
def demo_reset():
    store.reset_demo_data()
    return {"message": "Demo data reset successfully."}


# ── Serve React SPA (production build) ───────────────────────────────────────

STATIC_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend", "dist")
if os.path.isdir(STATIC_DIR):
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
