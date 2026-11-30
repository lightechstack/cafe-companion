"""Persistence layer backed by Google Cloud Firestore (with in-memory test mode)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import logging
import uuid

from google.cloud import firestore

from backend.config import settings
from backend.models import (
    CreateOrderRequest,
    CustomerPreferences,
    FeedbackRecord,
    FeedbackRequest,
    MenuItem,
    OrderItemRecord,
    OrderRecord,
    OrderStatus,
)
from backend.seed_data import (
    SEED_MENU,
    SEED_PROFILES,
    build_seed_feedback,
    build_seed_orders,
)
from backend.wait_engine import estimate_order_wait_minutes

logger = logging.getLogger(__name__)


class CafeStore:
    """Unified repository over Cloud Firestore or in-memory state for unit tests."""

    def __init__(self, use_memory: bool | None = None) -> None:
        self._use_memory = settings.use_memory_store if use_memory is None else use_memory
        self._db: firestore.Client | None = None
        if not self._use_memory:
            self._db = firestore.Client(project=settings.project_id)

        # In-memory collections used when use_memory=True
        self._mem_menu: dict[str, MenuItem] = {}
        self._mem_profiles: dict[str, CustomerPreferences] = {}
        self._mem_orders: dict[str, OrderRecord] = {}
        self._mem_feedback: dict[str, FeedbackRecord] = {}

        self.seed_if_empty()

    def _col(self, name: str):
        assert self._db is not None
        return self._db.collection(name)

    def seed_if_empty(self) -> None:
        """Populate starter café data if menu collection is empty."""
        if self._use_memory:
            if self._mem_menu:
                return
            self.reset_demo_data()
            return

        existing = list(self._col("menu_items").limit(1).stream())
        if not existing:
            logger.info("Seeding Cloud Firestore database for %s", settings.cafe_name)
            self.reset_demo_data()

    def reset_demo_data(self) -> None:
        """Reset orders, feedback, profiles, and menu to clean starter state."""
        now = datetime.now(timezone.utc)
        seed_orders = build_seed_orders(now)
        seed_feedback = build_seed_feedback(now)

        if self._use_memory:
            self._mem_menu = {m.id: m for m in SEED_MENU}
            self._mem_profiles = {p.customer_name.lower(): p for p in SEED_PROFILES}
            self._mem_orders = {o.id: o for o in seed_orders}
            self._mem_feedback = {f.id: f for f in seed_feedback}
            return

        for col_name in ("menu_items", "customer_profiles", "orders", "feedback"):
            for snap in self._col(col_name).stream():
                snap.reference.delete()

        for item in SEED_MENU:
            self._col("menu_items").document(item.id).set(item.model_dump())
        for profile in SEED_PROFILES:
            self._col("customer_profiles").document(profile.customer_name.lower()).set(profile.model_dump())
        for order in seed_orders:
            self._col("orders").document(order.id).set(order.model_dump())
        for fb in seed_feedback:
            self._col("feedback").document(fb.id).set(fb.model_dump())

    def list_menu(self) -> list[MenuItem]:
        """Return all menu items."""
        if self._use_memory:
            return list(self._mem_menu.values())
        return [MenuItem(**snap.to_dict()) for snap in self._col("menu_items").stream()]

    def get_customer_profile(self, customer_name: str) -> CustomerPreferences:
        """Fetch or initialize a guest preference profile."""
        key = customer_name.strip().lower() or "guest"
        if self._use_memory:
            profile = self._mem_profiles.get(key)
            if profile:
                return profile
            new_profile = CustomerPreferences(customer_name=customer_name.strip() or "Guest")
            self._mem_profiles[key] = new_profile
            return new_profile

        doc = self._col("customer_profiles").document(key).get()
        if doc.exists:
            return CustomerPreferences(**doc.to_dict())
        new_profile = CustomerPreferences(customer_name=customer_name.strip() or "Guest")
        self._col("customer_profiles").document(key).set(new_profile.model_dump())
        return new_profile

    def save_customer_profile(self, prefs: CustomerPreferences) -> CustomerPreferences:
        """Persist updated customer preferences."""
        key = prefs.customer_name.strip().lower()
        if self._use_memory:
            self._mem_profiles[key] = prefs
            return prefs
        self._col("customer_profiles").document(key).set(prefs.model_dump())
        return prefs

    def list_orders(self) -> list[OrderRecord]:
        """Return orders sorted newest first."""
        if self._use_memory:
            orders = list(self._mem_orders.values())
        else:
            orders = [OrderRecord(**snap.to_dict()) for snap in self._col("orders").stream()]
        return sorted(orders, key=lambda o: o.created_at, reverse=True)

    def create_order(self, req: CreateOrderRequest) -> OrderRecord:
        """Validate menu items, calculate live wait time, and store a new order."""
        menu = {m.id: m for m in self.list_menu()}
        active_orders = self.list_orders()

        order_items: list[OrderItemRecord] = []
        total_price = 0.0
        for item_req in req.items:
            menu_item = menu.get(item_req.item_id)
            if not menu_item:
                raise ValueError(f"Unknown menu item: {item_req.item_id}")
            total_price += menu_item.price * item_req.quantity
            order_items.append(
                OrderItemRecord(
                    item_id=menu_item.id,
                    name=menu_item.name,
                    station=menu_item.station,
                    quantity=item_req.quantity,
                    unit_price=menu_item.price,
                    base_prep_minutes=menu_item.base_prep_minutes,
                    customizations=item_req.customizations,
                )
            )

        wait_minutes = estimate_order_wait_minutes(req.items, menu, active_orders)
        next_ticket = max((o.ticket_number for o in active_orders), default=100) + 1
        now = datetime.now(timezone.utc)
        order = OrderRecord(
            id=f"ord-{next_ticket}-{uuid.uuid4().hex[:4]}",
            ticket_number=next_ticket,
            customer_name=req.customer_name.strip(),
            items=order_items,
            total_price=round(total_price, 2),
            status="queued",
            estimated_wait_minutes=wait_minutes,
            created_at=now.isoformat(),
            updated_at=now.isoformat(),
            estimated_ready_at=(now + timedelta(minutes=wait_minutes)).isoformat(),
            source=req.source,
            notes=req.notes,
        )

        if self._use_memory:
            self._mem_orders[order.id] = order
        else:
            self._col("orders").document(order.id).set(order.model_dump())

        # Record ordered item IDs into customer favorites if not already present
        profile = self.get_customer_profile(req.customer_name)
        updated_favs = list(dict.fromkeys([*profile.favorite_item_ids, *[i.item_id for i in order_items]]))
        if updated_favs != profile.favorite_item_ids:
            profile.favorite_item_ids = updated_favs[:6]
            self.save_customer_profile(profile)

        return order

    def update_order_status(self, order_id: str, new_status: OrderStatus) -> OrderRecord | None:
        """Transition an order status and adjust wait time accordingly."""
        now = datetime.now(timezone.utc)
        if self._use_memory:
            order = self._mem_orders.get(order_id)
            if not order:
                return None
        else:
            snap = self._col("orders").document(order_id).get()
            if not snap.exists:
                return None
            order = OrderRecord(**snap.to_dict())

        order.status = new_status
        order.updated_at = now.isoformat()
        if new_status == "preparing":
            order.estimated_wait_minutes = max(1, min(order.estimated_wait_minutes, 2))
            order.estimated_ready_at = (now + timedelta(minutes=order.estimated_wait_minutes)).isoformat()
        elif new_status in ("ready", "picked_up"):
            order.estimated_wait_minutes = 0
            order.estimated_ready_at = now.isoformat()

        if self._use_memory:
            self._mem_orders[order.id] = order
        else:
            self._col("orders").document(order.id).set(order.model_dump())
        return order

    def list_feedback(self) -> list[FeedbackRecord]:
        """Return guest feedback sorted newest first."""
        if self._use_memory:
            items = list(self._mem_feedback.values())
        else:
            items = [FeedbackRecord(**snap.to_dict()) for snap in self._col("feedback").stream()]
        return sorted(items, key=lambda f: f.created_at, reverse=True)

    def add_feedback(self, req: FeedbackRequest) -> FeedbackRecord:
        """Persist a new guest feedback item."""
        now = datetime.now(timezone.utc)
        record = FeedbackRecord(
            id=f"fb-{uuid.uuid4().hex[:8]}",
            customer_name=req.customer_name.strip() or "Guest",
            rating=req.rating,
            mood=req.mood,
            tags=req.tags,
            comment=req.comment.strip(),
            order_id=req.order_id,
            created_at=now.isoformat(),
        )
        if self._use_memory:
            self._mem_feedback[record.id] = record
        else:
            self._col("feedback").document(record.id).set(record.model_dump())
        return record
