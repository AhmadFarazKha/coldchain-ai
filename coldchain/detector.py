"""Anomaly discrimination for cold-chain sensor streams.

Distinguishes four failure modes that naive threshold alarms conflate:
  excursion    - sustained rise above the safe band (compressor failure)
  drift        - slow monotonic creep, still near/inside band
  door_open    - sharp rise + humidity jump + door flag, then recovery
  sensor_fault - stuck value (zero variance) or isolated impossible spike
Pure stdlib. SYNTHETIC demo data.
"""
from __future__ import annotations
import math
import statistics
from dataclasses import dataclass
from .models import SAFE_HIGH_C, SAFE_LOW_C


@dataclass
class AnomalyResult:
    kind: str
    confidence: float          # 0..1
    peak_temp_c: float
    minutes_above_band: int
    degree_minutes: float      # integral of degrees above SAFE_HIGH_C
    slope_c_per_hour: float
    detail: str = ""


def _slope_per_hour(readings) -> float:
    if len(readings) < 2:
        return 0.0
    xs = [r.minute / 60.0 for r in readings]
    ys = [r.temp_c for r in readings]
    mx, my = statistics.fmean(xs), statistics.fmean(ys)
    denom = sum((x - mx) ** 2 for x in xs)
    if denom == 0:
        return 0.0
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / denom


def degree_minutes(readings) -> float:
    """Trapezoidal integral of degrees above the safe band (deg*min)."""
    total = 0.0
    for a, b in zip(readings, readings[1:]):
        dt = max(0, b.minute - a.minute)
        ea = max(0.0, a.temp_c - SAFE_HIGH_C) + max(0.0, SAFE_LOW_C - a.temp_c)
        eb = max(0.0, b.temp_c - SAFE_HIGH_C) + max(0.0, SAFE_LOW_C - b.temp_c)
        total += 0.5 * (ea + eb) * dt
    return round(total, 2)


def classify_stream(readings) -> AnomalyResult:
    if not readings:
        return AnomalyResult("sensor_fault", 0.9, 0.0, 0, 0.0, 0.0, "no readings")
    temps = [r.temp_c for r in readings]
    peak = max(temps)
    above = sum(1 for t in temps if t > SAFE_HIGH_C or t < SAFE_LOW_C)
    dm = degree_minutes(readings)
    slope = _slope_per_hour(readings)

    # --- sensor fault: stuck sensor (near-zero variance over long window)
    if len(temps) >= 12 and statistics.pstdev(temps[-12:]) < 0.01:
        return AnomalyResult("sensor_fault", 0.95, peak, above, dm, slope,
                             "stuck value: zero variance over last 12 readings")
    # --- sensor fault: isolated spike that instantly returns
    spikes = 0
    for i in range(1, len(temps) - 1):
        if abs(temps[i] - temps[i - 1]) > 6 and abs(temps[i + 1] - temps[i]) > 6:
            spikes += 1
    if spikes and above <= spikes + 1:
        return AnomalyResult("sensor_fault", 0.9, peak, above, dm, slope,
                             f"{spikes} isolated impossible spike(s)")

    door_frac = sum(1 for r in readings if r.door_open) / len(readings)
    hum = [r.humidity_pct for r in readings]
    hum_jump = max(hum) - statistics.fmean(hum[: max(3, len(hum) // 4)])
    recovered = temps[-1] <= SAFE_HIGH_C

    # --- door open: door flag / humidity surge, temperature recovered
    if door_frac > 0.05 and recovered and peak > SAFE_HIGH_C:
        return AnomalyResult("door_open", 0.88, peak, above, dm, slope,
                             f"door open {door_frac:.0%} of window, humidity +{hum_jump:.0f}%, recovered")
    # --- excursion: sustained above band, not recovered
    if above >= 6 and not recovered:
        conf = min(0.97, 0.7 + above / max(1, len(temps)) * 0.4)
        return AnomalyResult("excursion", round(conf, 2), peak, above, dm, slope,
                             f"{above} readings outside 2-8C band, still out of band")
    if above >= 6 and recovered and door_frac <= 0.05:
        return AnomalyResult("excursion", 0.8, peak, above, dm, slope,
                             "sustained excursion, since recovered")
    # --- drift: slow creep toward/over the edge
    if slope > 0.25 and temps[-1] > 6.5:
        return AnomalyResult("drift", 0.82, peak, above, dm, slope,
                             f"creeping +{slope:.2f} C/hour toward band edge")
    if slope < -0.25 and temps[-1] < 3.5:
        return AnomalyResult("drift", 0.82, peak, above, dm, slope,
                             f"creeping {slope:.2f} C/hour toward freeze edge")
    return AnomalyResult("normal", 0.93, peak, above, dm, slope,
                         "inside 2-8C band, stable")


def ewma(values, alpha=0.25):
    out, cur = [], None
    for v in values:
        cur = v if cur is None else alpha * v + (1 - alpha) * cur
        out.append(round(cur, 3))
    return out
