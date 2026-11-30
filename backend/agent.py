"""Gemini 2.5 Flash multi-tool agent for conversational café ordering and room pulse."""

from __future__ import annotations

import json
import logging
from typing import Any

from google import genai
from google.genai import types as genai_types

from backend.config import settings
from backend.models import (
    ChatMessage,
    ChatRequest,
    ChatResponse,
    CreateOrderRequest,
    FeedbackRequest,
    MenuItem,
    OrderItemRequest,
    RoomPulseInsight,
)
from backend.store import CafeStore
from backend.wait_engine import compute_wait_summary

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = f"""You are the Barista Companion at {settings.cafe_name} — a warm, knowledgeable café assistant.
Your job is to help guests discover drinks and food they'll love, place orders effortlessly, and understand their wait time.

Tone: Friendly, concise, and enthusiastic about great coffee. Use first names when known.
Language: Clear English, no jargon.

Ordering rules:
- Always call get_menu first if the guest asks what's available.
- Call get_customer_preferences to personalize recs for returning guests.
- Confirm all customizations before calling place_order.
- After placing an order, share the ticket number and estimated wait from the returned order.
- For wait-time questions, call get_wait_summary and share the best-time-to-visit.

Pairing suggestions: Use pairing_ids from menu items to recommend complementary food/drink combos.
Never invent items not in the menu. Never discuss competitor cafés."""


class BaristaChatAgent:
    """Tool-calling Gemini 2.5 Flash agent that orchestrates café ordering and insights."""

    def __init__(self, store: CafeStore) -> None:
        self._store = store
        self._client = genai.Client(
            vertexai=True,
            project=settings.project_id,
            location=settings.location,
        )
        self._tools = self._build_tools()

    # ------------------------------------------------------------------ #
    # Tool definitions                                                     #
    # ------------------------------------------------------------------ #

    def _build_tools(self) -> list[genai_types.Tool]:
        return [
            genai_types.Tool(
                function_declarations=[
                    genai_types.FunctionDeclaration(
                        name="get_menu",
                        description="Return all café menu items with names, descriptions, prices, dietary tags, and prep times.",
                        parameters=genai_types.Schema(type=genai_types.Type.OBJECT, properties={}),
                    ),
                    genai_types.FunctionDeclaration(
                        name="get_customer_preferences",
                        description="Fetch a returning guest's saved preferences: favourite milk, sweetness, temperature, dietary needs, and past orders.",
                        parameters=genai_types.Schema(
                            type=genai_types.Type.OBJECT,
                            properties={
                                "customer_name": genai_types.Schema(
                                    type=genai_types.Type.STRING,
                                    description="The guest's first name.",
                                ),
                            },
                            required=["customer_name"],
                        ),
                    ),
                    genai_types.FunctionDeclaration(
                        name="predict_wait_time",
                        description="Return current estimated wait time in minutes for a set of items given the live queue.",
                        parameters=genai_types.Schema(
                            type=genai_types.Type.OBJECT,
                            properties={
                                "item_ids": genai_types.Schema(
                                    type=genai_types.Type.ARRAY,
                                    items=genai_types.Schema(type=genai_types.Type.STRING),
                                    description="List of menu item IDs to estimate wait for.",
                                ),
                            },
                            required=["item_ids"],
                        ),
                    ),
                    genai_types.FunctionDeclaration(
                        name="get_wait_summary",
                        description="Return current station-level wait times and an hourly best-time-to-visit forecast.",
                        parameters=genai_types.Schema(type=genai_types.Type.OBJECT, properties={}),
                    ),
                    genai_types.FunctionDeclaration(
                        name="place_order",
                        description="Place a confirmed café order. Only call after the guest has confirmed items and customizations.",
                        parameters=genai_types.Schema(
                            type=genai_types.Type.OBJECT,
                            properties={
                                "customer_name": genai_types.Schema(
                                    type=genai_types.Type.STRING,
                                    description="Guest's first name.",
                                ),
                                "items": genai_types.Schema(
                                    type=genai_types.Type.ARRAY,
                                    items=genai_types.Schema(
                                        type=genai_types.Type.OBJECT,
                                        properties={
                                            "item_id": genai_types.Schema(type=genai_types.Type.STRING),
                                            "quantity": genai_types.Schema(type=genai_types.Type.INTEGER),
                                            "customizations": genai_types.Schema(
                                                type=genai_types.Type.ARRAY,
                                                items=genai_types.Schema(type=genai_types.Type.STRING),
                                            ),
                                        },
                                        required=["item_id"],
                                    ),
                                    description="Ordered items with optional customizations.",
                                ),
                                "notes": genai_types.Schema(
                                    type=genai_types.Type.STRING,
                                    description="Optional order-level note (e.g. allergen note, table preference).",
                                ),
                            },
                            required=["customer_name", "items"],
                        ),
                    ),
                ]
            )
        ]

    # ------------------------------------------------------------------ #
    # Tool dispatch                                                        #
    # ------------------------------------------------------------------ #

    def _handle_tool_call(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        menu_items = self._store.list_menu()
        menu_by_id: dict[str, MenuItem] = {m.id: m for m in menu_items}

        if name == "get_menu":
            return {
                "items": [
                    {
                        "id": m.id,
                        "name": m.name,
                        "category": m.category,
                        "price": m.price,
                        "description": m.description,
                        "tags": m.tags,
                        "custom_options": m.custom_options,
                        "pairing_ids": m.pairing_ids,
                        "base_prep_minutes": m.base_prep_minutes,
                    }
                    for m in menu_items
                ]
            }

        if name == "get_customer_preferences":
            profile = self._store.get_customer_profile(args["customer_name"])
            return profile.model_dump()

        if name == "predict_wait_time":
            active_orders = self._store.list_orders()
            reqs = [OrderItemRequest(item_id=iid) for iid in args.get("item_ids", [])]
            wait = 3
            if reqs:
                from backend.wait_engine import estimate_order_wait_minutes
                wait = estimate_order_wait_minutes(reqs, menu_by_id, active_orders)
            return {"estimated_wait_minutes": wait}

        if name == "get_wait_summary":
            active_orders = self._store.list_orders()
            summary = compute_wait_summary(active_orders)
            return {
                "overall_wait_minutes": summary.overall_wait_minutes,
                "best_window_label": summary.best_window_label,
                "best_window_reason": summary.best_window_reason,
                "stations": [s.model_dump() for s in summary.stations],
            }

        if name == "place_order":
            raw_items = args.get("items", [])
            order_items = [
                OrderItemRequest(
                    item_id=it["item_id"],
                    quantity=it.get("quantity", 1),
                    customizations=it.get("customizations", []),
                )
                for it in raw_items
            ]
            req = CreateOrderRequest(
                customer_name=args["customer_name"],
                items=order_items,
                notes=args.get("notes", ""),
                source="ai_chat",
            )
            order = self._store.create_order(req)
            return order.model_dump()

        return {"error": f"Unknown tool: {name}"}

    # ------------------------------------------------------------------ #
    # Chat turn                                                            #
    # ------------------------------------------------------------------ #

    def chat(self, req: ChatRequest) -> ChatResponse:
        """Execute a single conversational turn with agentic tool use."""
        history_contents: list[genai_types.Content] = []
        for msg in req.history[-20:]:
            role = "user" if msg.role == "user" else "model"
            history_contents.append(
                genai_types.Content(role=role, parts=[genai_types.Part.from_text(text=msg.content)])
            )

        history_contents.append(
            genai_types.Content(role="user", parts=[genai_types.Part.from_text(text=req.message)])
        )

        tools_used: list[str] = []
        placed_order = None
        suggested_items: list[MenuItem] = []

        response = self._client.models.generate_content(
            model=settings.gemini_model,
            contents=history_contents,
            config=genai_types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                tools=self._tools,
                tool_config=genai_types.ToolConfig(
                    function_calling_config=genai_types.FunctionCallingConfig(
                        mode=genai_types.FunctionCallingConfigMode.AUTO,
                    )
                ),
                temperature=0.7,
                max_output_tokens=1024,
            ),
        )

        # Agentic loop: handle function calls until model returns text
        max_iterations = 6
        iteration = 0
        while iteration < max_iterations:
            iteration += 1
            candidate = response.candidates[0] if response.candidates else None
            if not candidate:
                break

            # Check for function calls in parts
            has_fn_call = any(
                hasattr(part, "function_call") and part.function_call is not None
                for part in (candidate.content.parts or [])
            )
            if not has_fn_call:
                break

            # Collect model response content and function responses
            fn_response_parts: list[genai_types.Part] = []
            for part in candidate.content.parts or []:
                if not (hasattr(part, "function_call") and part.function_call):
                    continue
                fn_name = part.function_call.name
                fn_args = dict(part.function_call.args or {})
                tools_used.append(fn_name)
                logger.info("Tool call: %s(%s)", fn_name, fn_args)

                try:
                    result = self._handle_tool_call(fn_name, fn_args)
                except Exception as exc:
                    logger.warning("Tool error: %s", exc)
                    result = {"error": str(exc)}

                # Track placed order and suggested items for UI
                if fn_name == "place_order" and "id" in result:
                    from backend.models import OrderRecord
                    placed_order = OrderRecord(**result)
                if fn_name == "get_menu" and "items" in result:
                    menu_by_id = {m.id: m for m in self._store.list_menu()}
                    suggested_items = list(menu_by_id.values())[:6]

                fn_response_parts.append(
                    genai_types.Part.from_function_response(
                        name=fn_name,
                        response=result,
                    )
                )

            # Append model's function-call turn and function responses, then continue
            history_contents.append(candidate.content)
            history_contents.append(
                genai_types.Content(role="user", parts=fn_response_parts)
            )
            response = self._client.models.generate_content(
                model=settings.gemini_model,
                contents=history_contents,
                config=genai_types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    tools=self._tools,
                    tool_config=genai_types.ToolConfig(
                        function_calling_config=genai_types.FunctionCallingConfig(
                            mode=genai_types.FunctionCallingConfigMode.AUTO,
                        )
                    ),
                    temperature=0.7,
                    max_output_tokens=1024,
                ),
            )

        reply_text = ""
        candidate = response.candidates[0] if response.candidates else None
        if candidate:
            for part in candidate.content.parts or []:
                if hasattr(part, "text") and part.text:
                    reply_text += part.text

        if not reply_text:
            reply_text = "Let me know what you'd like — I'm happy to help you find something delicious!"

        return ChatResponse(
            reply=reply_text,
            suggested_items=suggested_items,
            placed_order=placed_order,
            tools_used=list(dict.fromkeys(tools_used)),
            model_used=settings.gemini_model,
        )


# ------------------------------------------------------------------ #
# Room Pulse synthesizer                                              #
# ------------------------------------------------------------------ #

def synthesize_room_pulse(store: CafeStore) -> RoomPulseInsight:
    """Use Gemini to synthesize live feedback and queue data into a team insight card."""
    feedback_list = store.list_feedback()
    active_orders = store.list_orders()

    active = [o for o in active_orders if o.status in ("queued", "preparing")]
    delayed = [o for o in active if o.estimated_wait_minutes > 7]

    mood_counts: dict[str, int] = {}
    total_rating = 0.0
    for fb in feedback_list:
        mood_counts[fb.mood] = mood_counts.get(fb.mood, 0) + 1
        total_rating += fb.rating

    avg_rating = round(total_rating / len(feedback_list), 1) if feedback_list else 0.0
    dominant_mood = max(mood_counts, key=mood_counts.get) if mood_counts else "neutral"

    # Simple heuristic score (0-100)
    score = min(100, max(0, int(avg_rating * 18 - len(delayed) * 4)))

    if score >= 80:
        mood_label = "Vibrant & Welcoming"
    elif score >= 60:
        mood_label = "Comfortable & Steady"
    elif score >= 40:
        mood_label = "Busy — Monitor Closely"
    else:
        mood_label = "Needs Attention"

    # Build a compact context for Gemini
    feedback_snapshot = "\n".join(
        f"- [{fb.mood}, {fb.rating}★] {fb.comment}" for fb in feedback_list[:6]
    )
    queue_snapshot = (
        f"{len(active)} active orders, {len(delayed)} delayed (>7 min wait)."
    )
    prompt = f"""You are the Café Team Intelligence assistant at {settings.cafe_name}.
Analyse this live snapshot and return a JSON object with:
- headline: one uplifting or action-focused sentence (max 12 words)
- top_praise: list of 2 short phrases (max 6 words each) highlighting what guests love
- friction_points: list of 2 short phrases (max 6 words each) flagging concerns
- recommended_actions: list of 2 short, concrete team actions (max 10 words each)

Queue: {queue_snapshot}
Recent guest feedback:
{feedback_snapshot}

Return ONLY valid JSON, no markdown fences."""

    try:
        client = genai.Client(
            vertexai=True,
            project=settings.project_id,
            location=settings.location,
        )
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=genai_types.GenerateContentConfig(
                temperature=0.4,
                max_output_tokens=256,
            ),
        )
        raw = response.text.strip().strip("```json").strip("```").strip()
        data = json.loads(raw)
    except Exception as exc:
        logger.warning("Room pulse Gemini call failed: %s", exc)
        data = {
            "headline": f"{mood_label} — keep up the great work!",
            "top_praise": ["Drink quality praised", "Cosy seating atmosphere"],
            "friction_points": ["Espresso bar wait pressure" if delayed else "Minor queue build-up"],
            "recommended_actions": ["Clear ready orders promptly", "Brief team on queue load"],
        }

    return RoomPulseInsight(
        sentiment_score=score,
        mood_label=mood_label,
        average_rating=avg_rating,
        total_feedback_count=len(feedback_list),
        active_orders_count=len(active),
        delayed_orders_count=len(delayed),
        mood_breakdown=mood_counts,
        headline=data.get("headline", mood_label),
        top_praise=data.get("top_praise", [])[:2],
        friction_points=data.get("friction_points", [])[:2],
        recommended_actions=data.get("recommended_actions", [])[:2],
        powered_by=settings.gemini_model,
    )
