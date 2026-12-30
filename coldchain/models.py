"""Core data models. SYNTHETIC data only in the bundled demo."""
from __future__ import annotations
from dataclasses import dataclass, field

SAFE_LOW_C = 2.0    # WHO-style 2-8 C band for many vaccines (illustrative)
SAFE_HIGH_C = 8.0


@dataclass(frozen=True)
class Reading:
    minute: int            # minutes since stream start
    temp_c: float
    humidity_pct: float
    door_open: bool = False

    def in_safe_band(self) -> bool:
        return SAFE_LOW_C <= self.temp_c <= SAFE_HIGH_C


@dataclass
class Box:
    box_id: str
    product: str
    doses: int
    fridge_id: str
    readings: list = field(default_factory=list)   # list[Reading]
    synthetic: bool = True

    @property
    def latest(self):
        return self.readings[-1] if self.readings else None


@dataclass(frozen=True)
class Fridge:
    fridge_id: str
    name: str
    lat: float
    lon: float
    temp_c: float
    capacity_doses: int
    used_doses: int = 0

    @property
    def free_doses(self) -> int:
        return max(0, self.capacity_doses - self.used_doses)

    @property
    def is_safe(self) -> bool:
        return SAFE_LOW_C <= self.temp_c <= SAFE_HIGH_C


@dataclass
class Alert:
    box_id: str
    kind: str              # excursion|drift|door_open|sensor_fault|normal
    severity: float        # 0..1
    doses_at_risk: int
    risk_score: float      # 0..100
    remaining_safe_min: float | None
    action: str
    transfer_to: str | None = None
    abstain: bool = False
    detail: str = ""
