#!/usr/bin/env python3
"""Run ColdChain AI on SYNTHETIC seeded data; write outputs/ + PNG charts.
Usage: python scripts/run_demo.py   (pure stdlib core; PIL only for charts)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from coldchain.synthetic import make_boxes, make_fridges
from coldchain.pipeline import run

COLORS = {"normal": (46, 204, 113), "excursion": (231, 76, 60), "drift": (243, 156, 18),
          "door_open": (52, 152, 219), "sensor_fault": (155, 89, 182)}


def font(size):
    from PIL import ImageFont
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()


def chart_traces(result, path):
    from PIL import Image, ImageDraw
    W, H = 1280, 720
    img = Image.new("RGB", (W, H), (13, 27, 42))
    d = ImageDraw.Draw(img)
    d.text((40, 28), "ColdChain AI - temperature traces (SYNTHETIC data)", font=font(30), fill=(255, 255, 255))
    x0, y0, x1, y1 = 90, 110, 980, 640
    tmin, tmax = 0.0, 22.0
    def Y(t): return y1 - (t - tmin) / (tmax - tmin) * (y1 - y0)
    def X(m): return x0 + m / 120 * (x1 - x0)
    d.rectangle([x0, Y(8), x1, Y(2)], fill=(22, 60, 48))          # safe band 2-8C
    d.text((x0 + 8, Y(8) + 6), "safe band 2-8 C", font=font(18), fill=(140, 255, 190))
    for t in (2, 8, 14, 20):
        d.line([x0, Y(t), x1, Y(t)], fill=(60, 80, 100))
        d.text((35, Y(t) - 10), f"{t}C", font=font(18), fill=(200, 215, 230))
    for b in result["boxes"]:
        pts = [(X(m), Y(t)) for m, t in zip(b["minutes"], b["temps"])]
        d.line(pts, fill=COLORS[b["kind"]], width=3)
    ly = 120
    for b in result["boxes"]:
        d.rectangle([1010, ly, 1034, ly + 16], fill=COLORS[b["kind"]])
        d.text((1044, ly - 2), f"{b['box_id']} {b['kind']}", font=font(19), fill=(255, 255, 255))
        ly += 34
    d.text((90, 665), "minutes 0 -> 120   |   seeded simulation, not real clinic data",
           font=font(18), fill=(170, 190, 210))
    img.save(path)


def chart_risk(result, path):
    from PIL import Image, ImageDraw
    W, H = 1280, 720
    img = Image.new("RGB", (W, H), (13, 27, 42))
    d = ImageDraw.Draw(img)
    d.text((40, 28), "Spoilage-risk score by box (SYNTHETIC)", font=font(30), fill=(255, 255, 255))
    rows = sorted(result["boxes"], key=lambda b: -b["risk_score"])
    y = 110
    for b in rows:
        label = f"{b['box_id']} {b['product']} ({b['doses']} doses)"
        d.text((40, y), label, font=font(20), fill=(255, 255, 255))
        d.rectangle([40, y + 30, 1040, y + 54], fill=(35, 55, 75))
        if b["abstain"]:
            d.text((50, y + 31), "ABSTAIN - sensor fault, inspect manually", font=font(19), fill=(220, 180, 255))
        else:
            d.rectangle([40, y + 30, 40 + int(1000 * b["risk_score"] / 100), y + 54],
                        fill=COLORS[b["kind"]])
            d.text((1055, y + 31), f"{b['risk_score']:.1f} {b['risk_band']}",
                   font=font(20), fill=(255, 255, 255))
        y += 72
    img.save(path)


def chart_triage(result, path):
    from PIL import Image, ImageDraw
    W, H = 1280, 720
    img = Image.new("RGB", (W, H), (250, 252, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 92], fill=(0, 105, 146))
    d.text((40, 24), "ColdChain AI - alert triage (SYNTHETIC demo)", font=font(30), fill=(255, 255, 255))
    s = result["summary"]
    d.text((40, 112), f"{s['boxes_monitored']} boxes | {s['total_doses']} doses | {s['alerts']} alerts | "
                      f"{s['doses_at_risk']} doses at risk | {s['transfers_recommended']} transfers",
           font=font(22), fill=(20, 40, 60))
    rows = [b for b in result["boxes"] if b["triage_rank"]]
    rows.sort(key=lambda b: b["triage_rank"])
    y = 165
    for b in rows:
        d.rounded_rectangle([40, y, 1240, y + 74], 12, fill=(238, 245, 250), outline=COLORS[b["kind"]], width=3)
        remain = "abstain" if b["remaining_safe_min"] is None else f"{b['remaining_safe_min']:.0f} min safe"
        d.text((60, y + 8), f"#{b['triage_rank']} {b['box_id']} {b['product']} - {b['kind']} - "
                            f"risk {b['risk_score']:.1f} - {remain}",
               font=font(21), fill=(15, 35, 55))
        d.text((60, y + 40), f"-> {b['transfer_to'] or b['action'][:78]}",
               font=font(18), fill=(70, 90, 110))
        y += 86
    img.save(path)


def main():
    result = run(make_boxes(), make_fridges())
    out = ROOT / "outputs"
    out.mkdir(exist_ok=True)
    slim = {"summary": result["summary"],
            "boxes": [{k: v for k, v in b.items() if k not in ("temps", "minutes")}
                      for b in result["boxes"]]}
    (out / "results.json").write_text(json.dumps(slim, indent=2), encoding="utf-8")
    try:
        chart_traces(result, out / "temperature_traces.png")
        chart_risk(result, out / "risk_scores.png")
        chart_triage(result, out / "triage_dashboard.png")
        charts = "3 PNG charts written"
    except ImportError:
        charts = "PIL not installed: charts skipped (core is stdlib-only)"
    s = result["summary"]
    print("ColdChain AI demo (SYNTHETIC seeded data)")
    print(f"boxes={s['boxes_monitored']} doses={s['total_doses']} alerts={s['alerts']} "
          f"doses_at_risk={s['doses_at_risk']} top={s['top_priority_box']} "
          f"transfers={s['transfers_recommended']}")
    for b in sorted(result["boxes"], key=lambda r: (r["triage_rank"] is None, r["triage_rank"] or 99)):
        print(f"{b['box_id']} {b['kind']:<13} risk={b['risk_score']:5.1f} {b['risk_band']:<8} "
              f"peak={b['peak_temp_c']:.1f}C degmin={b['degree_minutes']:.1f} "
              f"remain={b['remaining_safe_min']} -> {b['transfer_to']}")
    print(charts + "; outputs/results.json written")


if __name__ == "__main__":
    main()
