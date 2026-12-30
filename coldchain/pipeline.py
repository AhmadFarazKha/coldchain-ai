"""End-to-end pipeline: detect -> thermal ETA -> risk -> triage -> transfer.
All bundled data is SYNTHETIC (seeded simulation)."""
from __future__ import annotations
from .detector import classify_stream
from .thermal import remaining_safe_minutes
from .risk import spoilage_risk
from .triage import rank_alerts, recommend_transfer, priority
from .models import Alert

ACTIONS = {
    "excursion": "Transfer now to nearest safe fridge; quarantine for potency review",
    "drift": "Schedule maintenance today; watch hourly; pre-position backup box",
    "door_open": "Check door seal and staff routine; product likely usable, log event",
    "sensor_fault": "Quarantine box, inspect/replace sensor, manual thermometer check",
    "normal": "No action; keep monitoring",
}


def analyse_box(box, fridges):
    det = classify_stream(box.readings)
    therm = remaining_safe_minutes(box.readings, det.kind)
    risk = spoilage_risk(det.degree_minutes, det.peak_temp_c,
                         det.minutes_above_band, det.kind,
                         n_readings=len(box.readings), expected_readings=61)
    origin = next((f for f in fridges if f.fridge_id == box.fridge_id), fridges[0])
    transfer, dist = (None, None)
    if det.kind in ("excursion", "drift"):
        transfer, dist = recommend_transfer(box, fridges, origin)
    alert = Alert(box_id=box.box_id, kind=det.kind,
                  severity=round(risk.score / 100 if not risk.abstain else 0.55, 2),
                  doses_at_risk=box.doses, risk_score=risk.score,
                  remaining_safe_min=therm.remaining_min,
                  action=ACTIONS[det.kind],
                  transfer_to=(f"{transfer.fridge_id} ({dist} km)" if transfer else None),
                  abstain=risk.abstain, detail=det.detail)
    return {
        "box_id": box.box_id, "product": box.product, "doses": box.doses,
        "fridge_id": box.fridge_id, "synthetic": True,
        "latest_temp_c": box.latest.temp_c if box.latest else None,
        "kind": det.kind, "confidence": det.confidence,
        "peak_temp_c": det.peak_temp_c,
        "minutes_outside_band": det.minutes_above_band * 2,
        "degree_minutes": det.degree_minutes,
        "slope_c_per_hour": round(det.slope_c_per_hour, 2),
        "remaining_safe_min": therm.remaining_min,
        "thermal_note": therm.abstain_reason,
        "risk_score": risk.score, "risk_band": risk.band,
        "risk_uncertainty": risk.uncertainty, "abstain": risk.abstain,
        "potency_loss_pct_est": risk.potency_loss_pct_est,
        "action": alert.action, "transfer_to": alert.transfer_to,
        "priority": priority(alert), "detail": det.detail,
        "temps": [r.temp_c for r in box.readings],
        "minutes": [r.minute for r in box.readings],
    }, alert


def run(boxes, fridges):
    rows, alerts = [], []
    for box in boxes:
        row, alert = analyse_box(box, fridges)
        rows.append(row)
        if alert.kind != "normal":
            alerts.append(alert)
    ranked = rank_alerts(alerts)
    order = {a.box_id: i + 1 for i, a in enumerate(ranked)}
    for r in rows:
        r["triage_rank"] = order.get(r["box_id"])
    summary = {
        "synthetic_data": True,
        "boxes_monitored": len(rows),
        "total_doses": sum(r["doses"] for r in rows),
        "alerts": len(alerts),
        "excursions": sum(1 for r in rows if r["kind"] == "excursion"),
        "drifts": sum(1 for r in rows if r["kind"] == "drift"),
        "door_open_events": sum(1 for r in rows if r["kind"] == "door_open"),
        "sensor_faults": sum(1 for r in rows if r["kind"] == "sensor_fault"),
        "normal": sum(1 for r in rows if r["kind"] == "normal"),
        "doses_at_risk": sum(a.doses_at_risk for a in alerts),
        "top_priority_box": ranked[0].box_id if ranked else None,
        "transfers_recommended": sum(1 for r in rows if r["transfer_to"]),
    }
    return {"summary": summary, "boxes": rows}
