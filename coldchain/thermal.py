"""Remaining safe-time estimate with a simple Newtonian thermal model.

Model: inside a failing fridge/box, temperature relaxes toward ambient:
    T(t) = T_amb - (T_amb - T0) * exp(-k t)
We fit k from the observed rise (when possible) and solve for the time
until T crosses SAFE_HIGH_C. Abstains (returns None) when the sensor is
faulty or data is too sparse - an honest "I don't know" beats a fake ETA.
SYNTHETIC demo data; illustrative model, not a medical device.
"""
from __future__ import annotations
import math
from dataclasses import dataclass
from .models import SAFE_HIGH_C, SAFE_LOW_C


@dataclass
class ThermalEstimate:
    remaining_min: float | None   # None = abstain
    k_per_min: float | None
    ambient_c: float
    abstain_reason: str = ""


def fit_k(readings, ambient_c=32.0):
    """Least-squares-ish fit of k using log transform on rising segment."""
    pts = [(r.minute, r.temp_c) for r in readings if r.temp_c < ambient_c - 0.5]
    if len(pts) < 4:
        return None
    t0, temp0 = pts[0]
    num = den = 0.0
    for t, temp in pts[1:]:
        dt = t - t0
        if dt <= 0:
            continue
        ratio = (ambient_c - temp) / max(1e-9, (ambient_c - temp0))
        if ratio <= 0:
            continue
        y = -math.log(ratio)          # y = k * dt
        num += dt * y
        den += dt * dt
    if den == 0:
        return None
    k = num / den
    return k if 0 < k < 0.5 else None


def remaining_safe_minutes(readings, kind="normal", ambient_c=32.0) -> ThermalEstimate:
    if kind == "sensor_fault":
        return ThermalEstimate(None, None, ambient_c,
                               "sensor fault: cannot trust readings, abstaining")
    if len(readings) < 4:
        return ThermalEstimate(None, None, ambient_c, "too few readings")
    last = readings[-1].temp_c
    if last >= SAFE_HIGH_C:
        return ThermalEstimate(0.0, fit_k(readings, ambient_c), ambient_c,
                               "already above safe band")
    if last <= SAFE_LOW_C:
        return ThermalEstimate(0.0, None, ambient_c, "already below safe band (freeze risk)")
    k = fit_k(readings, ambient_c)
    # Stable cold box: temperature not rising -> long safe horizon, cap it.
    slope = (readings[-1].temp_c - readings[0].temp_c) / max(1, readings[-1].minute - readings[0].minute)
    if k is None or slope <= 0.005:   # <0.3 C/hour = stable
        return ThermalEstimate(720.0, k, ambient_c, "stable: capped 12h horizon")
    # Solve T_amb - (T_amb-last)*exp(-k t) = SAFE_HIGH_C
    ratio = (ambient_c - SAFE_HIGH_C) / (ambient_c - last)
    if ratio <= 0:
        return ThermalEstimate(0.0, k, ambient_c, "ambient at/below band edge")
    t = -math.log(ratio) / k
    return ThermalEstimate(round(min(t, 720.0), 1), round(k, 5), ambient_c)
