"""Alert triage ranked by doses at risk + nearest safe-fridge transfer."""
from __future__ import annotations
import math
from .models import Alert


def haversine_km(lat1, lon1, lat2, lon2) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.asin(math.sqrt(a)), 2)


def recommend_transfer(box, fridges, origin):
    """Nearest fridge that is in the safe band AND has room for the doses."""
    candidates = []
    for f in fridges:
        if f.fridge_id == box.fridge_id or not f.is_safe:
            continue
        if f.free_doses < box.doses:
            continue
        candidates.append((haversine_km(origin.lat, origin.lon, f.lat, f.lon), f))
    if not candidates:
        return None, None
    dist, best = min(candidates, key=lambda c: c[0])
    return best, dist


def priority(alert: Alert) -> float:
    """Doses-weighted urgency. Abstains still rank (inspect first)."""
    if alert.abstain:
        return alert.doses_at_risk * 0.55
    urgency = alert.risk_score / 100.0
    if alert.remaining_safe_min is not None and alert.remaining_safe_min < 60:
        urgency += 0.35
    return round(alert.doses_at_risk * urgency, 1)


def rank_alerts(alerts):
    return sorted(alerts, key=priority, reverse=True)
