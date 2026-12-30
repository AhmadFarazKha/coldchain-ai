# ColdChain AI — vaccine & medicine cold-chain guardian

**Author: Ahmad Faraz Khan** · Senior Full-Stack AI Engineer, Islamabad, Pakistan
· Demo video: `media/coldchain-ai_demo.mp4` · Dashboard: `index.html`

> **Honesty note:** all bundled data is **SYNTHETIC** (seeded simulation,
> seed `20261230`), clearly labelled in code, outputs, charts and dashboard.
> This is an engineering demonstration, not a medical device and not a
> regulatory potency-decision tool.

## The problem

Many vaccines and medicines must stay inside a **2–8 °C** band from factory to
patient. One failed fridge, one door left ajar, or one dying sensor can silently
spoil thousands of doses — and a naive "temperature too high!" threshold alarm
cannot tell staff *which* failure happened, *how long* the product stays safe,
or *which box to rescue first*. ColdChain AI answers those three questions.

## What it does

1. **Anomaly discrimination** — classifies each box's temperature/humidity
   stream as `excursion` (compressor failure), `drift` (slow creep),
   `door_open` (spike + humidity jump + recovery), `sensor_fault` (stuck value
   or impossible spike), or `normal`, with a confidence score.
2. **Remaining safe-time estimate** — fits a Newtonian thermal model
   `T(t) = T_amb − (T_amb − T₀)·e^(−kt)` to the observed rise and solves for
   the minutes left before the box crosses 8 °C. It **abstains** (returns
   "unknown") on sensor faults or sparse data instead of inventing an ETA.
3. **Spoilage-risk score (0–100)** — logistic in cumulative *degree-minutes*
   outside the safe band, with an uncertainty band that widens when readings
   are missing, an estimated potency-loss figure, and abstention on faults.
4. **Doses-ranked alert triage** — alerts are ordered by doses at risk ×
   urgency, so the 1,500-dose excursion outranks the 260-dose drift.
5. **Transfer recommendation** — nearest fridge (haversine) that is *both*
   inside the safe band *and* has capacity for the box's doses; full or warm
   fridges are skipped automatically.

Pure **Python 3.10+ standard library** core — no pip dependencies, fully
offline. Pillow + ffmpeg are used only to regenerate the demo charts/video.

## Architecture

```mermaid
flowchart LR
    A[Sensor streams<br/>temp / humidity / door] --> B[detector.py<br/>excursion · drift · door-open<br/>sensor-fault · normal]
    B --> C[thermal.py<br/>Newtonian fit<br/>remaining safe minutes / abstain]
    B --> D[risk.py<br/>degree-minutes risk 0-100<br/>uncertainty + abstain]
    C --> E[triage.py<br/>rank by doses at risk]
    D --> E
    E --> F[Nearest safe fridge<br/>with capacity]
    E --> G[outputs/results.json<br/>charts + dashboard]
```

## Measured demo results (real run, synthetic data)

`python scripts/run_demo.py` on 8 seeded boxes / 120 minutes:

| Box | Product | Doses | Finding | Risk | Peak | Degree-min | Safe time left | Transfer |
|---|---|---:|---|---:|---:|---:|---|---|
| BOX-02 | Polio vaccine | 1,500 | excursion | 59.4 high | 15.1 °C | 367.5 | 0 min | FR-F (4.82 km) |
| BOX-08 | Pentavalent vaccine | 950 | excursion | 21.4 watch | 10.6 °C | 65.3 | 0 min | FR-C (7.97 km) |
| BOX-05 | Tetanus vaccine | 640 | sensor_fault | abstain | 4.9 °C | 0.0 | abstain | — |
| BOX-06 | Hepatitis B vaccine | 380 | sensor_fault | abstain | 21.0 °C | 26.0 | abstain | — |
| BOX-03 | Insulin | 260 | drift | 28.0 watch | 7.6 °C | 0.0 | ~16.9 min | FR-D (3.16 km) |
| BOX-04 | Measles vaccine | 800 | door_open | 17.2 low | 10.0 °C | 16.5 | 720 min cap | — |
| BOX-01 | BCG vaccine | 420 | normal | 5.0 low | 5.1 °C | 0.0 | 720 min cap | — |
| BOX-07 | Rabies vaccine | 120 | normal | 5.0 low | 4.3 °C | 0.0 | 720 min cap | — |

**Totals:** 8 boxes · 5,070 doses · 6 alerts · 4,530 doses at risk ·
3 transfers recommended · top priority BOX-02 · **40 automated tests passing**.

## Screenshots (generated from the real demo run)

![Temperature traces](outputs/temperature_traces.png)
![Risk scores](outputs/risk_scores.png)
![Triage dashboard](outputs/triage_dashboard.png)

## Setup

### Windows (PowerShell)

```powershell
git clone https://github.com/AhmadFarazKha/coldchain-ai.git
cd coldchain-ai
py -3 scripts\run_demo.py
py -3 -m unittest discover -s tests -v
```

### Linux / macOS

```bash
git clone https://github.com/AhmadFarazKha/coldchain-ai.git
cd coldchain-ai
python3 scripts/run_demo.py
python3 -m unittest discover -s tests -v
```

No `pip install` is needed for the core. To rebuild charts/video:
`pip install Pillow` plus a system `ffmpeg`, then
`python3 scripts/build_demo_video.py`.

## Usage

```python
from coldchain.synthetic import make_boxes, make_fridges   # synthetic demo data
from coldchain.pipeline import run

result = run(make_boxes(), make_fridges())
print(result["summary"])
for box in result["boxes"]:
    print(box["box_id"], box["kind"], box["risk_score"], box["transfer_to"])
```

Or open `index.html` in a browser for the 4-language dashboard
(English | اردو | العربية | 中文, RTL for Urdu/Arabic, choice persisted).

## Project layout

```
coldchain/   models · detector · thermal · risk · triage · synthetic · pipeline
tests/       40 unittest tests (detector, thermal, risk, triage, pipeline)
scripts/     run_demo.py (results + charts) · build_demo_video.py (MP4)
outputs/     results.json + 3 PNG charts from the real run
media/       coldchain-ai_demo.mp4 (~31 s, 1280×720)
index.html   4-language dashboard with real demo numbers
```

## Credits & licenses

- Built by **Ahmad Faraz Khan**. Code: **MIT** (see `LICENSE`).
- Safe-band framing follows the widely used 2–8 °C vaccine storage range;
  product-specific stability decisions always belong to manufacturers and
  health authorities. Charts/video rendered with Pillow and ffmpeg.

## Limitations

- Synthetic data only; thresholds and the risk curve are illustrative and
  must be calibrated per product before any real deployment.
- Thermal model assumes a single ambient temperature and well-mixed box air;
  it does not model vial-level thermal mass or phase-change packs.
- No live sensor ingestion, networking, or alerting transport in this
  release — the pipeline consumes in-memory readings by design (offline-first).
- Potency-loss estimate is a degree-minutes heuristic, never a substitute
  for manufacturer stability data.

## Roadmap

- MQTT/LoRa sensor ingestion adapter with store-and-forward for low-connectivity clinics
- Per-product stability budgets (mean kinetic temperature) and freeze-sensitive rules
- Route optimisation for multi-box rescue runs under vehicle cold-box capacity
- SMS/WhatsApp alert gateway with acknowledgement tracking
- Calibration harness against recorded fridge-failure datasets

## Author

**Ahmad Faraz Khan** — Senior Full-Stack AI Engineer (RAG/agentic AI,
computer vision, IoT anomaly detection, FastAPI/Laravel/React).
Open to roles in Islamabad/Rawalpindi/Pakistan and remote worldwide.
GitHub: https://github.com/AhmadFarazKha
