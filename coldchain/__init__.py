"""ColdChain AI — vaccine/medicine cold-chain guardian.

Offline, pure Python standard library. All bundled data is SYNTHETIC
(seeded simulation) and clearly labelled as such.
"""
from .models import Box, Fridge, Reading, Alert
from .detector import classify_stream, AnomalyResult
from .thermal import remaining_safe_minutes, ThermalEstimate
from .risk import spoilage_risk, RiskScore
from .triage import rank_alerts, recommend_transfer

__version__ = "1.0.0"
__all__ = ["Box", "Fridge", "Reading", "Alert", "classify_stream",
           "AnomalyResult", "remaining_safe_minutes", "ThermalEstimate",
           "spoilage_risk", "RiskScore", "rank_alerts", "recommend_transfer"]
