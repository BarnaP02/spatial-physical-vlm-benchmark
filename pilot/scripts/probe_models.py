"""Model feasibility probe for PILOT_01 (spec v3, section 8).

Not a pilot run: checks only that a model accepts images, answers in the
expected format, how long an item takes and how much VRAM it uses.
Uses a synthetic PIL image (Blender is not installed yet).

Usage:
  python probe_models.py make-image
  python probe_models.py ollama MODEL [MODEL ...]
  python probe_models.py claude [--model M]
"""
import argparse
import base64
import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
PROBE = ROOT / "probe"
IMG = PROBE / "probe_stack.png"
OUT = PROBE / "probe_results_v1.jsonl"
OLLAMA = "http://localhost:11434/api/chat"

SYSTEM = ("You are taking a visual reasoning test. Answer with exactly one "
          "word or number, nothing else.")
# Ground truth follows from make_image(): 3 blocks, bottom blue, middle green,
# top red; the red block overhangs to the right (camera view).
QUESTIONS = [
    ("count", "How many blocks are in the image? Answer with a number.", "3"),
    ("color", "What color is the top block? Answer with one word.", "red"),
    ("side", "Does the top block stick out to the left or to the right? "
             "Answer 'left' or 'right'.", "right"),
]


def make_image():
    PROBE.mkdir(parents=True, exist_ok=True)
    im = Image.new("RGB", (512, 512), (235, 235, 235))
    d = ImageDraw.Draw(im)
    d.rectangle([40, 420, 472, 440], fill=(140, 110, 80))        # table
    d.rectangle([186, 340, 326, 420], fill=(40, 80, 200))        # blue
    d.rectangle([196, 260, 316, 340], fill=(40, 160, 70))        # green
    d.rectangle([256, 180, 386, 260], fill=(210, 40, 40))        # red, overhang right
    im.save(IMG)
    print(f"wrote {IMG}")


def vram_mib():
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=memory.used",
                            "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=10)
        return int(r.stdout.strip().splitlines()[0])
    except Exception:
        return None


def norm(ans):
    return ans.strip().strip(".").lower().split()[0] if ans.strip() else ""


def log(rec):
    with OUT.open("a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def run_ollama(models):
    img_b64 = base64.b64encode(IMG.read_bytes()).decode()
    for model in models:
        for qid, q, gold in QUESTIONS:
            body = {
                "model": model, "stream": False, "think": False,
                "options": {"temperature": 0, "seed": 1},
                "messages": [{"role": "system", "content": SYSTEM},
                             {"role": "user", "content": q, "images": [img_b64]}],
            }
            t0 = time.time()
            try:
                r = requests.post(OLLAMA, json=body, timeout=1800)
                # some models reject think=false; retry without it
                if r.status_code == 400 and "think" in r.text:
                    body.pop("think")
                    r = requests.post(OLLAMA, json=body, timeout=1800)
                r.raise_for_status()
                ans = r.json()["message"]["content"]
                err = None
            except Exception as e:
                ans, err = "", str(e)[:300]
            dt = time.time() - t0
            rec = {"ts": datetime.now(timezone.utc).isoformat(), "backend": "ollama",
                   "model": model, "q": qid, "gold": gold, "raw": ans[:500],
                   "correct": norm(ans) == gold, "sec": round(dt, 1),
                   "vram_mib": vram_mib(), "error": err}
            log(rec)
            print(f"{model:22} {qid:6} gold={gold:6} ans={ans.strip()[:40]!r:44} "
                  f"{dt:6.1f}s vram={rec['vram_mib']}")


def run_claude(model):
    img_b64 = base64.b64encode(IMG.read_bytes()).decode()
    for qid, q, gold in QUESTIONS:
        msg = {"type": "user", "message": {"role": "user", "content": [
            {"type": "image", "source": {"type": "base64",
                                         "media_type": "image/png", "data": img_b64}},
            {"type": "text", "text": q}]}}
        cmd = ["claude", "-p", "--input-format", "stream-json",
               "--output-format", "stream-json", "--verbose",
               "--system-prompt", SYSTEM, "--tools", "",
               "--no-session-persistence"]
        if model:
            cmd += ["--model", model]
        t0 = time.time()
        r = subprocess.run(cmd, input=json.dumps(msg) + "\n",
                           capture_output=True, text=True, timeout=600,
                           cwd=PROBE)
        dt = time.time() - t0
        ans, used_model, err = "", None, None
        for line in r.stdout.splitlines():
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            if ev.get("type") == "assistant":
                used_model = ev["message"].get("model", used_model)
            if ev.get("type") == "result":
                ans = ev.get("result") or ""
                if ev.get("is_error"):
                    err = ans[:300]
        if r.returncode != 0 and not err:
            err = (r.stderr or r.stdout)[-300:]
        rec = {"ts": datetime.now(timezone.utc).isoformat(), "backend": "claude-cli",
               "model": used_model or model, "q": qid, "gold": gold,
               "raw": ans[:500], "correct": norm(ans) == gold,
               "sec": round(dt, 1), "error": err}
        log(rec)
        print(f"{str(rec['model']):22} {qid:6} gold={gold:6} ans={ans.strip()[:40]!r:44} "
              f"{dt:6.1f}s err={err}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("make-image")
    o = sub.add_parser("ollama")
    o.add_argument("models", nargs="+")
    c = sub.add_parser("claude")
    c.add_argument("--model", default=None)
    a = ap.parse_args()
    if a.cmd == "make-image":
        make_image()
    elif a.cmd == "ollama":
        run_ollama(a.models)
    else:
        run_claude(a.model)


if __name__ == "__main__":
    main()
