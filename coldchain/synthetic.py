"""Seeded SYNTHETIC sensor streams. NOT real clinic data.

Six labelled scenarios over 120 minutes (1 reading / 2 min):
normal, excursion (compressor failure), drift, door_open,
sensor_fault (stuck), sensor_fault (spike) + extra normal boxes.
"""
from __future__ import annotations
import math
import random
from .models import Box, Fridge, Reading

SEED = 20261230
MINUTES = list(range(0, 121, 2))


def _stream(rng, fn):
    out = []
    for m in MINUTES:
        temp, hum, door = fn(m)
        out.append(Reading(m, round(temp + rng.gauss(0, 0.12), 2),
                           round(hum + rng.gauss(0, 1.5), 1), door))
    return out


def make_boxes():
    rng = random.Random(SEED)
    boxes = []

    def add(bid, product, doses, fridge, fn, noise=True):
        readings = _stream(rng, fn) if noise else [
            Reading(m, round(fn(m)[0], 2), round(fn(m)[1], 1), fn(m)[2]) for m in MINUTES]
        boxes.append(Box(bid, product, doses, fridge, readings, synthetic=True))

    add("BOX-01", "BCG vaccine", 420, "FR-A",
        lambda m: (4.6 + 0.3 * math.sin(m / 25), 55, False))                       # normal
    add("BOX-02", "Polio vaccine", 1500, "FR-A",
        lambda m: (4.8 + 11.5 * (1 - math.exp(-max(0, m - 30) / 38)), 58, False))  # excursion
    add("BOX-03", "Insulin", 260, "FR-B",
        lambda m: (5.0 + m * 0.021, 52, False))                                    # drift
    add("BOX-04", "Measles vaccine", 800, "FR-B",
        lambda m: ((4.7 + (5.2 if 50 <= m <= 74 else 0) * math.sin((m - 50) / 24 * math.pi)
                    if 50 <= m <= 74 else 4.7),
                   82 if 50 <= m <= 74 else 54, 50 <= m <= 74))                    # door open
    add("BOX-05", "Tetanus vaccine", 640, "FR-C",
        lambda m: (4.90, 55, False), noise=False)                                  # stuck sensor
    def spike(m):
        return (21.0 if m == 80 else 4.7, 55, False)
    add("BOX-06", "Hepatitis B vaccine", 380, "FR-C", spike, noise=False)           # spike fault
    add("BOX-07", "Rabies vaccine", 120, "FR-D",
        lambda m: (3.9 + 0.25 * math.sin(m / 20), 50, False))                      # normal cold
    add("BOX-08", "Pentavalent vaccine", 950, "FR-D",
        lambda m: (5.4 + 6.8 * (1 - math.exp(-max(0, m - 55) / 45)), 60, False))   # late excursion
    return boxes


def make_fridges():
    # Synthetic facility coordinates around Islamabad, Pakistan (illustrative).
    return [
        Fridge("FR-A", "Central Store Fridge A", 33.7294, 73.0931, 13.9, 4000, 3200),
        Fridge("FR-B", "Clinic Fridge B", 33.7210, 73.0650, 6.1, 2500, 1900),
        Fridge("FR-C", "Clinic Fridge C", 33.7450, 73.1100, 4.9, 2000, 900),
        Fridge("FR-D", "District Fridge D", 33.6980, 73.0450, 4.2, 6000, 2100),
        Fridge("FR-E", "Backup Fridge E (full)", 33.7300, 73.0950, 4.5, 1000, 990),
        Fridge("FR-F", "Backup Fridge F", 33.7600, 73.1300, 5.0, 5000, 800),
    ]
