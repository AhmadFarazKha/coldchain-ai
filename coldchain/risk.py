"""Spoilage-risk score with uncertainty and abstain.

Risk is driven by cumulative degree-minutes outside the 2-8C band
(heat exposure integral), peak temperature, and time out of band.
Uncertainty widens when readings are sparse or the sensor is faulty;
on sensor fault we abstain from a potency verdict entirely.
Illustrative scoring on SYNTHETIC data - not a regulatory decision tool.
"""
from __future__ import annotations
import math
from dataclasses import dataclass


@dataclass
class RiskScore:
    score: float               # 0..100
    band: str                  # low|watch|high|critical|abstain
    uncertainty: float         # +/- points
    abstain: bool
    potency_loss_pct_est: float
    detail: str = ""


def spoilage_risk(degree_minutes, peak_c, minutes_above, kind,
                  n_readings=60, expected_readings=60) -> RiskScore:
    if kind == "sensor_fault":
        return RiskScore(0.0, "abstain", 50.0, True, 0.0,
                         "sensor fault: quarantine and inspect, no potency verdict")
    # Logistic in degree-minutes: 300 deg-min ~ mid risk.
    x = (degree_minutes - 300.0) / 180.0
    base = 100.0 / (1.0 + math.exp(-x))
    if peak_c > 15:
        base = min(100.0, base + (peak_c - 15) * 1.5)
    if kind == "drift" and degree_minutes < 50:
        base = max(base, 28.0)          # early warning, not yet damaged
    if kind == "door_open":
        base = min(base, 45.0)          # brief, recovered: capped
    if kind == "normal":
        base = min(base, 5.0)           # no exposure, no risk
    coverage = n_readings / max(1, expected_readings)
    uncertainty = round(4.0 + max(0.0, 1.0 - coverage) * 30.0, 1)
    score = round(max(0.0, min(100.0, base)), 1)
    band = ("low" if score < 20 else "watch" if score < 45
            else "high" if score < 70 else "critical")
    potency = round(min(95.0, degree_minutes / 18.0), 1)
    return RiskScore(score, band, uncertainty, False, potency,
                     f"{degree_minutes:.0f} degree-min outside band, peak {peak_c:.1f}C")
