"""Pydantic schemas for The Café Companion API and domain models."""

from typing import Literal
from pydantic import BaseModel, Field


StationType = Literal["espresso", "cold_bar", "bakery"]
OrderStatus = Literal["queued", "preparing", "ready", "picked_up"]
MoodType = Literal["delighted", "relaxed", "neutral", "rushed", "frustrated"]


class MenuItem(BaseModel):
    """A café menu item."""

    id: str
    name: str
    category: Literal["Hot Coffee", "Cold Drinks", "Tea & Matcha", "Bakery & Bites"]
    station: StationType
    price: float
    base_prep_minutes: float
    calories: int
    tags: list[str] = Field(default_factory=list)
    description: str
    custom_options: list[str] = Field(default_factory=list)
    pairing_ids: list[str] = Field(default_factory=list)


class CustomerPreferences(BaseModel):
    """Saved guest preferences used for personalized ordering."""

    customer_name: str
    favorite_milk: str = "Oat Milk"
    sweetness: str = "Lightly Sweet"
    temperature: str = "Iced"
    dietary_tags: list[str] = Field(default_factory=list)
    favorite_item_ids: list[str] = Field(default_factory=list)
    notes: str = ""


class OrderItemRequest(BaseModel):
    """Single line item in an order request."""

    item_id: str
    quantity: int = Field(default=1, ge=1, le=10)
    customizations: list[str] = Field(default_factory=list)


class OrderItemRecord(BaseModel):
    """Persisted line item inside an order."""

    item_id: str
    name: str
    station: StationType
    quantity: int
    unit_price: float
    base_prep_minutes: float
    customizations: list[str] = Field(default_factory=list)


class CreateOrderRequest(BaseModel):
    """Request body for placing a café order."""

    customer_name: str = Field(min_length=1, max_length=60)
    items: list[OrderItemRequest] = Field(min_length=1)
    notes: str = ""
    source: Literal["menu", "ai_chat"] = "menu"


class UpdateOrderStatusRequest(BaseModel):
    """Request body for transitioning an order's status."""

    status: OrderStatus


class OrderRecord(BaseModel):
    """Persisted café order."""

    id: str
    ticket_number: int
    customer_name: str
    items: list[OrderItemRecord]
    total_price: float
    status: OrderStatus
    estimated_wait_minutes: int
    created_at: str
    updated_at: str
    estimated_ready_at: str
    source: Literal["menu", "ai_chat"] = "menu"
    notes: str = ""


class FeedbackRequest(BaseModel):
    """Guest feedback submission."""

    customer_name: str = Field(default="Guest", max_length=60)
    rating: int = Field(ge=1, le=5)
    mood: MoodType
    tags: list[str] = Field(default_factory=list)
    comment: str = Field(min_length=1, max_length=500)
    order_id: str | None = None


class FeedbackRecord(BaseModel):
    """Persisted guest feedback entry."""

    id: str
    customer_name: str
    rating: int
    mood: MoodType
    tags: list[str] = Field(default_factory=list)
    comment: str
    order_id: str | None = None
    created_at: str


class ChatMessage(BaseModel):
    """Single message in chat history."""

    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    """Conversational ordering chat request."""

    customer_name: str = Field(default="Maya", min_length=1, max_length=60)
    message: str = Field(min_length=1, max_length=1500)
    history: list[ChatMessage] = Field(default_factory=list)


class ChatResponse(BaseModel):
    """Conversational ordering chat response."""

    reply: str
    suggested_items: list[MenuItem] = Field(default_factory=list)
    placed_order: OrderRecord | None = None
    tools_used: list[str] = Field(default_factory=list)
    model_used: str


class StationWait(BaseModel):
    """Wait-time status for a prep station."""

    station: StationType
    label: str
    active_items: int
    estimated_wait_minutes: int
    load_level: Literal["calm", "moderate", "busy"]


class HourlyForecastPoint(BaseModel):
    """Predicted wait time for an hour of the day."""

    hour: int
    label: str
    predicted_wait_minutes: int
    crowd_level: Literal["quiet", "steady", "peak"]
    is_current: bool = False
    is_recommended: bool = False


class WaitSummary(BaseModel):
    """Combined wait-time and best-time-to-visit report."""

    overall_wait_minutes: int
    best_window_label: str
    best_window_reason: str
    stations: list[StationWait]
    hourly_forecast: list[HourlyForecastPoint]


class RoomPulseInsight(BaseModel):
    """Live sentiment synthesis for the café team."""

    sentiment_score: int
    mood_label: str
    average_rating: float
    total_feedback_count: int
    active_orders_count: int
    delayed_orders_count: int
    mood_breakdown: dict[str, int]
    headline: str
    top_praise: list[str]
    friction_points: list[str]
    recommended_actions: list[str]
    powered_by: str
