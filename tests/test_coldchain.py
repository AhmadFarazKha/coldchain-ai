"""ColdChain AI tests - pure stdlib unittest. SYNTHETIC data only."""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from coldchain.models import Box, Fridge, Reading, Alert
from coldchain.detector import classify_stream, degree_minutes, ewma
from coldchain.thermal import remaining_safe_minutes, fit_k
from coldchain.risk import spoilage_risk
from coldchain.triage import haversine_km, recommend_transfer, rank_alerts, priority
from coldchain.synthetic import make_boxes, make_fridges
from coldchain.pipeline import run, analyse_box


def stream(temps, hum=55, door=False):
    return [Reading(i * 2, t, hum, door) for i, t in enumerate(temps)]


class TestDetector(unittest.TestCase):
    def test_normal(self):
        self.assertEqual(classify_stream(stream([4.5 + 0.1 * math.sin(i) for i in range(61)])).kind, "normal")
    def test_excursion(self):
        temps = [4.8] * 15 + [4.8 + i * 0.35 for i in range(46)]
        self.assertEqual(classify_stream(stream(temps)).kind, "excursion")
    def test_drift(self):
        temps = [5.0 + i * 0.042 for i in range(61)]
        self.assertEqual(classify_stream(stream(temps)).kind, "drift")
    def test_stuck_sensor(self):
        self.assertEqual(classify_stream(stream([4.9] * 61)).kind, "sensor_fault")
    def test_spike_sensor(self):
        temps = [4.7] * 61; temps[40] = 21.0
        self.assertEqual(classify_stream(stream(temps)).kind, "sensor_fault")
    def test_door_open(self):
        readings = []
        for i in range(61):
            m = i * 2
            door = 50 <= m <= 74
            temp = 4.7 + 0.04 * math.sin(i) + (5.0 * math.sin((m - 50) / 24 * math.pi) if door else 0)
            readings.append(Reading(m, round(temp, 2), 82 if door else 54, door))
        self.assertEqual(classify_stream(readings).kind, "door_open")
    def test_empty_is_fault(self):
        self.assertEqual(classify_stream([]).kind, "sensor_fault")
    def test_degree_minutes_zero_in_band(self):
        self.assertEqual(degree_minutes(stream([5.0] * 10)), 0.0)
    def test_degree_minutes_positive_above(self):
        self.assertGreater(degree_minutes(stream([10.0] * 11)), 0)
    def test_degree_minutes_freeze_counts(self):
        self.assertGreater(degree_minutes(stream([0.0] * 11)), 0)
    def test_ewma_length_and_smoothing(self):
        out = ewma([0.0, 10.0, 10.0])
        self.assertEqual(len(out), 3); self.assertLess(out[1], 10.0)
    def test_confidence_range(self):
        r = classify_stream(stream([4.5 + 0.1 * math.sin(i) for i in range(61)]))
        self.assertTrue(0 <= r.confidence <= 1)


class TestThermal(unittest.TestCase):
    def test_already_above_band_zero(self):
        self.assertEqual(remaining_safe_minutes(stream([5, 6, 7, 9, 10, 11])).remaining_min, 0.0)
    def test_sensor_fault_abstains(self):
        est = remaining_safe_minutes(stream([4.9] * 20), kind="sensor_fault")
        self.assertIsNone(est.remaining_min); self.assertIn("abstain", est.abstain_reason)
    def test_too_few_abstains(self):
        self.assertIsNone(remaining_safe_minutes(stream([5, 5.1])).remaining_min)
    def test_stable_long_horizon(self):
        est = remaining_safe_minutes(stream([4.6 + 0.05 * math.sin(i) for i in range(61)]))
        self.assertEqual(est.remaining_min, 720.0)
    def test_rising_finite_eta(self):
        est = remaining_safe_minutes(stream([5.0 + i * 0.042 for i in range(61)]), kind="drift")
        self.assertIsNotNone(est.remaining_min); self.assertLess(est.remaining_min, 720)
    def test_fit_k_positive_on_rise(self):
        readings = [Reading(m, 32 - 27 * math.exp(-0.01 * m), 55) for m in range(0, 121, 2)]
        k = fit_k(readings)
        self.assertIsNotNone(k); self.assertAlmostEqual(k, 0.01, delta=0.003)


class TestRisk(unittest.TestCase):
    def test_sensor_fault_abstains(self):
        r = spoilage_risk(0, 4.9, 0, "sensor_fault")
        self.assertTrue(r.abstain); self.assertEqual(r.band, "abstain")
    def test_normal_low(self):
        self.assertLess(spoilage_risk(0, 5.0, 0, "normal").score, 20)
    def test_heavy_exposure_critical(self):
        self.assertEqual(spoilage_risk(900, 18, 90, "excursion").band, "critical")
    def test_risk_monotonic_in_degree_minutes(self):
        scores = [spoilage_risk(d, 10, 30, "excursion").score for d in (0, 150, 300, 600)]
        self.assertEqual(scores, sorted(scores))
    def test_sparse_data_widens_uncertainty(self):
        full = spoilage_risk(200, 10, 30, "excursion", 61, 61)
        sparse = spoilage_risk(200, 10, 30, "excursion", 20, 61)
        self.assertGreater(sparse.uncertainty, full.uncertainty)
    def test_door_open_capped(self):
        self.assertLessEqual(spoilage_risk(400, 11, 20, "door_open").score, 45)
    def test_score_bounds(self):
        for d in (0, 500, 5000):
            self.assertTrue(0 <= spoilage_risk(d, 25, 100, "excursion").score <= 100)


class TestTriage(unittest.TestCase):
    def test_haversine_zero(self):
        self.assertEqual(haversine_km(33.7, 73.0, 33.7, 73.0), 0.0)
    def test_haversine_positive(self):
        self.assertGreater(haversine_km(33.7, 73.0, 33.8, 73.1), 5)
    def test_transfer_skips_unsafe_and_full(self):
        box = Box("B1", "vaccine", 500, "FR-A", [])
        fridges = make_fridges()
        origin = fridges[0]
        best, dist = recommend_transfer(box, fridges, origin)
        self.assertIsNotNone(best); self.assertTrue(best.is_safe)
        self.assertGreaterEqual(best.free_doses, 500); self.assertNotEqual(best.fridge_id, "FR-E")
    def test_transfer_none_when_no_room(self):
        box = Box("B1", "vaccine", 999999, "FR-A", [])
        best, _ = recommend_transfer(box, make_fridges(), make_fridges()[0])
        self.assertIsNone(best)
    def test_rank_by_doses_at_risk(self):
        a = Alert("A", "excursion", 0.9, 100, 90, 0, "x")
        b = Alert("B", "excursion", 0.9, 2000, 90, 0, "x")
        self.assertEqual(rank_alerts([a, b])[0].box_id, "B")
    def test_abstain_still_ranked(self):
        a = Alert("A", "sensor_fault", 0.55, 640, 0, None, "x", abstain=True)
        self.assertGreater(priority(a), 0)
    def test_fridge_free_doses(self):
        self.assertEqual(Fridge("F", "f", 0, 0, 5, 1000, 250).free_doses, 750)
    def test_reading_safe_band(self):
        self.assertTrue(Reading(0, 5, 50).in_safe_band())
        self.assertFalse(Reading(0, 9, 50).in_safe_band())


class TestPipelineSynthetic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = run(make_boxes(), make_fridges())
        cls.by_id = {b["box_id"]: b for b in cls.result["boxes"]}
    def test_eight_boxes(self):
        self.assertEqual(self.result["summary"]["boxes_monitored"], 8)
    def test_synthetic_labelled(self):
        self.assertTrue(self.result["summary"]["synthetic_data"])
        self.assertTrue(all(b["synthetic"] for b in self.result["boxes"]))
    def test_scenario_kinds(self):
        expected = {"BOX-01": "normal", "BOX-02": "excursion", "BOX-03": "drift",
                    "BOX-04": "door_open", "BOX-05": "sensor_fault",
                    "BOX-06": "sensor_fault", "BOX-07": "normal", "BOX-08": "excursion"}
        for bid, kind in expected.items():
            self.assertEqual(self.by_id[bid]["kind"], kind, bid)
    def test_top_priority_is_big_excursion(self):
        self.assertEqual(self.result["summary"]["top_priority_box"], "BOX-02")
    def test_transfers_recommended(self):
        self.assertGreaterEqual(self.result["summary"]["transfers_recommended"], 2)
    def test_seeded_reproducible(self):
        again = run(make_boxes(), make_fridges())
        self.assertEqual(again["summary"], self.result["summary"])
    def test_analyse_box_fields(self):
        row, alert = analyse_box(make_boxes()[1], make_fridges())
        for key in ("risk_score", "remaining_safe_min", "action", "transfer_to"):
            self.assertIn(key, row)


if __name__ == "__main__":
    unittest.main()
