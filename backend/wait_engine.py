"""Station-aware wait time and best-time-to-visit prediction engine."""

from datetime import datetime, timezone

from backend.models import (
    HourlyForecastPoint,
    MenuItem,
    OrderItemRequest,
    OrderRecord,
    StationType,
    StationWait,
    WaitSummary,
)
from backend.seed_data import BASELINE_HOURLY_WAITS

STATION_LABELS: dict[StationType, str] = {
    "espresso": "Espresso Bar",
    "cold_bar": "Cold Bar & Tea",
    "bakery": "Bakery & Kitchen",
}

STATION_CONCURRENCY: dict[StationType, float] = {
    "espresso": 1.25,
    "cold_bar": 1.5,
    "bakery": 1.6,
}


def compute_station_waits(active_orders: list[OrderRecord]) -> list[StationWait]:
    """Estimate current wait time in minutes per café prep station."""
    station_minutes: dict[StationType, float] = {
        "espresso": 0.0,
        "cold_bar": 0.0,
        "bakery": 0.0,
    }
    station_counts: dict[StationType, int] = {
        "espresso": 0,
        "cold_bar": 0,
        "bakery": 0,
    }

    for order in active_orders:
        if order.status not in ("queued", "preparing"):
            continue
        progress_factor = 0.45 if order.status == "preparing" else 1.0
        for item in order.items:
            station_counts[item.station] += item.quantity
            station_minutes[item.station] += item.base_prep_minutes * item.quantity * progress_factor

    results: list[StationWait] = []
    for station in ("espresso", "cold_bar", "bakery"):
        raw_wait = station_minutes[station] / STATION_CONCURRENCY[station]
        est_minutes = max(1, round(raw_wait)) if station_counts[station] > 0 else 1
        if est_minutes <= 3:
            load_level = "calm"
        elif est_minutes <= 7:
            load_level = "moderate"
        else:
            load_level = "busy"
        results.append(
            StationWait(
                station=station,
                label=STATION_LABELS[station],
                active_items=station_counts[station],
                estimated_wait_minutes=est_minutes,
                load_level=load_level,
            )
        )
    return results


def estimate_order_wait_minutes(
    items: list[OrderItemRequest],
    menu_by_id: dict[str, MenuItem],
    active_orders: list[OrderRecord],
) -> int:
    """Estimate total wait minutes for a prospective order given live station loads."""
    station_waits = {sw.station: sw.estimated_wait_minutes for sw in compute_station_waits(active_orders)}
    per_station_own: dict[StationType, float] = {}
    for req in items:
        menu_item = menu_by_id.get(req.item_id)
        if not menu_item:
            continue
        prev = per_station_own.get(menu_item.station, 0.0)
        per_station_own[menu_item.station] = prev + menu_item.base_prep_minutes * req.quantity

    if not per_station_own:
        return 3

    max_total = max(
        station_waits.get(station, 1) + own_minutes * 0.75
        for station, own_minutes in per_station_own.items()
    )
    return max(2, round(max_total))


def compute_wait_summary(
    active_orders: list[OrderRecord],
    now: datetime | None = None,
) -> WaitSummary:
    """Compute overall wait status, station breakdown, and hourly best-time-to-visit forecast."""
    stations = compute_station_waits(active_orders)
    overall_wait = max((s.estimated_wait_minutes for s in stations), default=1)

    local_now = now or datetime.now(timezone.utc).astimezone()
    current_hour = local_now.hour
    if current_hour < 7:
        current_hour = 7
    elif current_hour > 20:
        current_hour = 20

    baseline_at_now = BASELINE_HOURLY_WAITS.get(current_hour, 4)
    live_delta = overall_wait - baseline_at_now

    # Choose the quietest upcoming (or current) window in the next 4 hours
    candidate_hours = [h for h in sorted(BASELINE_HOURLY_WAITS) if h >= current_hour]
    if not candidate_hours:
        candidate_hours = [20]

    def adjusted_wait(hour: int) -> int:
        base = BASELINE_HOURLY_WAITS[hour]
        decay = 1.0 if hour == current_hour else (0.5 if hour == current_hour + 1 else 0.0)
        return max(1, round(base + live_delta * decay))

    best_hour = min(candidate_hours[:5], key=adjusted_wait)
    best_wait = adjusted_wait(best_hour)

    forecast: list[HourlyForecastPoint] = []
    for hour in sorted(BASELINE_HOURLY_WAITS):
        pred = adjusted_wait(hour)
        crowd_level = "quiet" if pred <= 3 else ("steady" if pred <= 6 else "peak")
        suffix = "AM" if hour < 12 else "PM"
        display_hour = hour if hour <= 12 else hour - 12
        forecast.append(
            HourlyForecastPoint(
                hour=hour,
                label=f"{display_hour}{suffix}",
                predicted_wait_minutes=pred,
                crowd_level=crowd_level,
                is_current=(hour == current_hour),
                is_recommended=(hour == best_hour),
            )
        )

    best_point = next((p for p in forecast if p.hour == best_hour), forecast[0])
    if best_hour == current_hour and overall_wait <= 4:
        best_window_label = f"Right now ({best_point.label})"
        best_window_reason = f"Calm floor traffic right now — only ~{best_wait} min average wait."
    else:
        next_hour = min(20, best_hour + 1)
        next_suffix = "AM" if next_hour < 12 else "PM"
        next_disp = next_hour if next_hour <= 12 else next_hour - 12
        best_window_label = f"{best_point.label} – {next_disp}{next_suffix}"
        best_window_reason = f"Forecasted ~{best_wait} min wait with open seating and light bar load."

    return WaitSummary(
        overall_wait_minutes=overall_wait,
        best_window_label=best_window_label,
        best_window_reason=best_window_reason,
        stations=stations,
        hourly_forecast=forecast,
    )
