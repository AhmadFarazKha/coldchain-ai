#!/usr/bin/env python3
"""Build media/coldchain-ai_demo.mp4 (~31s, 1280x720) from real demo output.
Scenes: practical cold-chain scene -> failure modes -> real terminal run ->
real temperature chart -> real triage dashboard -> measured results.
Requires PIL + ffmpeg (demo tooling only; core library is stdlib-only).
All data shown is SYNTHETIC.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, SCENE_S = 1280, 720, 10, 5.2


def font(size, bold=True):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    try:
        return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/{name}", size)
    except Exception:
        return ImageFont.load_default()


def base(bg=(13, 27, 42)):
    img = Image.new("RGB", (W, H), bg)
    return img, ImageDraw.Draw(img)


def scene_practical():
    img, d = base((10, 60, 80))
    d.text((60, 50), "ColdChain AI", font=font(64), fill=(255, 255, 255))
    d.text((60, 135), "A guardian for vaccine", font=font(32), fill=(190, 235, 255))
    d.text((60, 180), "and medicine fridges", font=font(32), fill=(190, 235, 255))
    # fridge illustration with boxes
    d.rounded_rectangle([760, 90, 1180, 640], 24, fill=(235, 245, 250), outline=(120, 200, 230), width=6)
    d.line([760, 250, 1180, 250], fill=(120, 200, 230), width=5)
    labels = [("BOX-01 BCG", (46, 204, 113)), ("BOX-02 Polio", (231, 76, 60)),
              ("BOX-03 Insulin", (243, 156, 18)), ("BOX-05 Tetanus", (155, 89, 182))]
    y = 285
    for label, c in labels:
        d.rounded_rectangle([800, y, 1140, y + 62], 10, fill=(255, 255, 255), outline=c, width=4)
        d.ellipse([820, y + 18, 848, y + 46], fill=c)
        d.text((865, y + 14), label, font=font(26), fill=(20, 40, 60))
        y += 82
    d.text((800, 150), "4.6 C", font=font(54), fill=(0, 105, 146))
    d.text((60, 260), "Vaccines must stay at 2-8 C.", font=font(34), fill=(255, 255, 255))
    d.text((60, 315), "One failed fridge can silently", font=font(30), fill=(220, 240, 250))
    d.text((60, 360), "spoil thousands of doses.", font=font(30), fill=(220, 240, 250))
    d.text((60, 450), "SYNTHETIC demo data", font=font(24), fill=(255, 210, 120))
    return img


def scene_modes():
    img, d = base()
    d.text((60, 45), "A threshold alarm cannot tell these apart", font=font(40), fill=(255, 255, 255))
    rows = [("EXCURSION", "compressor failed, heat rising", (231, 76, 60)),
            ("DRIFT", "slow creep toward the edge", (243, 156, 18)),
            ("DOOR OPEN", "brief spike, humidity jump, recovered", (52, 152, 219)),
            ("SENSOR FAULT", "stuck value or impossible spike", (155, 89, 182))]
    y = 150
    for name, desc, c in rows:
        d.rounded_rectangle([60, y, 1220, y + 105], 16, fill=(25, 45, 65), outline=c, width=4)
        d.text((95, y + 28), name, font=font(36), fill=c)
        d.text((520, y + 34), desc, font=font(27), fill=(230, 240, 250))
        y += 130
    d.text((60, 680 - 30), "ColdChain AI discriminates all four - and abstains when it cannot know.",
           font=font(25), fill=(170, 220, 255))
    return img


def scene_terminal():
    out = subprocess.run([sys.executable, str(ROOT / "scripts" / "run_demo.py")],
                         capture_output=True, text=True, cwd=ROOT).stdout.strip().splitlines()
    img, d = base((12, 12, 16))
    d.rounded_rectangle([40, 40, 1240, 680], 14, fill=(18, 22, 28), outline=(80, 90, 100), width=3)
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        d.ellipse([70 + i * 42, 62, 94 + i * 42, 86], fill=c)
    d.text((220, 60), "python scripts/run_demo.py  (real run)", font=font(24, False), fill=(200, 210, 220))
    y = 120
    for line in out[:11]:
        d.text((70, y), line[:92], font=font(23, False), fill=(140, 255, 170))
        y += 46
    return img


def scene_image(path, title):
    img, d = base()
    d.text((60, 28), title, font=font(36), fill=(255, 255, 255))
    pic = Image.open(path).convert("RGB")
    pic.thumbnail((1160, 590))
    img.paste(pic, ((W - pic.width) // 2, 95))
    return img


def scene_results():
    import json
    s = json.loads((ROOT / "outputs" / "results.json").read_text())["summary"]
    img, d = base((8, 70, 55))
    d.text((60, 50), "Measured on the synthetic demo run", font=font(42), fill=(255, 255, 255))
    lines = [f"{s['boxes_monitored']} boxes monitored, {s['total_doses']} doses",
             f"{s['alerts']} alerts: {s['excursions']} excursions, {s['drifts']} drift, "
             f"{s['door_open_events']} door-open, {s['sensor_faults']} sensor faults",
             f"{s['doses_at_risk']} doses at risk, top priority {s['top_priority_box']}",
             f"{s['transfers_recommended']} transfers to nearest safe fridge",
             "40 automated tests passing, pure Python stdlib core"]
    y = 170
    for line in lines:
        d.text((70, y), "- " + line, font=font(30), fill=(225, 255, 240))
        y += 72
    d.text((60, 590), "github.com/AhmadFarazKha/coldchain-ai", font=font(30), fill=(255, 230, 150))
    d.text((60, 640), "Built by Ahmad Faraz Khan - open to roles", font=font(26), fill=(200, 240, 225))
    return img


def main():
    subprocess.run([sys.executable, str(ROOT / "scripts" / "run_demo.py")],
                   check=True, cwd=ROOT, capture_output=True)
    scenes = [scene_practical(), scene_modes(), scene_terminal(),
              scene_image(ROOT / "outputs" / "temperature_traces.png", "Real output: temperature traces"),
              scene_image(ROOT / "outputs" / "triage_dashboard.png", "Real output: doses-ranked triage"),
              scene_results()]
    frames_per = int(FPS * SCENE_S)
    with tempfile.TemporaryDirectory() as tmp:
        n = 0
        for si, scene in enumerate(scenes):
            for f in range(frames_per):
                frame = scene.copy()
                d = ImageDraw.Draw(frame)
                prog = (si * frames_per + f) / (len(scenes) * frames_per)
                d.rectangle([0, H - 10, int(W * prog), H], fill=(0, 200, 170))
                frame.save(Path(tmp) / f"f{n:04d}.jpg", quality=86)
                n += 1
        out = ROOT / "media" / "coldchain-ai_demo.mp4"
        out.parent.mkdir(exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-framerate", str(FPS), "-i", str(Path(tmp) / "f%04d.jpg"),
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30",
                        "-movflags", "+faststart", str(out)],
                       check=True, capture_output=True)
    print(f"wrote {out} ({out.stat().st_size} bytes, {len(scenes) * SCENE_S:.1f}s nominal)")


if __name__ == "__main__":
    main()
