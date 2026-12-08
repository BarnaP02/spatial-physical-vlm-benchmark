"""PILOT_01 – 4. lépés: az itemek beadása EGY modellnek, egy szakaszban, itemenként R ismétléssel.

Futtatás (a pipeline/ mappából, a pilot/.venv Pythonjával, mert `requests` kell):
    python run.py --phase probe  --backend ollama --model qwen3.8:27b --repeats 1
    python run.py --phase pc     --backend ollama --model qwen3.8:27b --repeats 10
    python run.py --phase pc_alt --types A-PC-figure --backend ollama --model qwen3.8:27b --repeats 10
    python run.py --phase main   --backend ollama --model qwen3.8:27b --repeats 10
    python run.py ... --retry-errors          (csak a hibás hívások újra, a futás végén; FT8)
    python run.py ... --host http://<gép>:11434   (távoli Ollama; alapból a helyi)
    python run.py ... --until 07:30           (ST1: ekkor megáll; ha az időpont elmúlt, holnapként értendő)
    python run.py --phase think_probe --backend ollama --model qwen3.8:27b --repeats 3 \
                  --think low --num-predict 4096 --num-ctx 8192     (thinking-próba; csak Ollama)
Megállás (4.6): --until, két egymás utáni hibasor (ST2), Ctrl+C vagy kill (ST3), három egymás utáni
időtúllépés (TA4). Mindegyik után a lock törlődik,
az ok a konzolra és a meta "stops" listájába kerül; ugyanazzal a paranccsal folytatható.
Éjszakai blokk elalvás nélkül (ST4): systemd-inhibit --what=idle:sleep python run.py ...

Szakaszok (spec v5, 12.2; terv 4.3–4.5):
    probe  – run_order_probe.jsonl, a próba (EP2); kimenet pilot/probe/run_probe_v1/
    pc     – run_order_pc.jsonl, a 130 PC-item fő szöveggel
    pc     – (az első PC-futás, seed = ismétlés; a seedhatás miatt a kaput már nem ez dönti el, E1)
    pc_v2  – run_order_pc.jsonl, a 130 PC-item újra, hívásonkénti seeddel (E1); ez a PC-kapu
    pc_alt – run_order_pc.jsonl, csak a --types típusok, alt szöveggel (egy újrapróba)
    main   – run_order.jsonl, 240 nem-PC item + 20 alt változat
    think_probe – runs/order_think_probe_v1/run_order_think_probe.jsonl, 10 item, thinkinggel
                  (docs/PILOT_01_think_probe_plan_v1.md); sózott seed, a gondolkodás szövege a sorba kerül
    pc_v3, pc_alt_v3, main_v3, trap_v3 (items/v3), b_pc_v3, b_pc_alt_v3, b_main_v3 (items/v2, csak B) –
                  a nagy futtatás (V3); sorrend: runs/order_v3/ (build_order_v3.py), só: v3; az alt változatok
                  (variant = alt a sorrendben) ugyanannyi ismétlést kapnak, mint a szakasz többi egysége
    calib_r2, pc_r2, pc_alt_r2, main_r2 – második kör (docs/PILOT_02_round2_plan_v2.md, PILOT_02_calib_plan_v1.md);
                  só: calib, illetve r2; a calib_r2-höz kötelező a --config (kimenet: runs/calib_r2/<config>/);
                  a main_r2 alt változatai is R ismétlést kapnak (G2), nem ALT_REPEATS-et
Párhuzamos futás (S4, F6 b): N külön folyamat, mindegyik --shard K/N; a k-adik hívás (0-tól) a K = (k mod N) + 1
    szeleté. Minden szelet saját fájlba ír (<modell>…__shard-K-of-N.jsonl), saját metával és lockkal.
    Pl.: for k in 1 2 3 4; do python run.py --phase calib_r2 --config C3 ... --shard $k/4 & done
Kimenet: pilot/runs/<szakasz>/<modell>.jsonl (soronként egy hívás, azonnal kiírva) és <modell>.meta.json.
Ha a --think nem false, a fájlnév utótagot kap: <modell>__think-<szint>.jsonl (R8).
A --think / --num-predict / --num-ctx alapértékeivel a kérés byte-ra azonos a v1-ével.
A futás csak a nyers választ menti; a válasz kinyerése és a pontozás az 5. lépés (FT4).
Időtúllépés (T-a): újrapróba nélkül, válasz nélküli sor (timed_out: true, error: null); a pontozásban rossz válasz.
Folytatás: újraindítva a már kész (pozíció, ismétlés) párokat kihagyja; ha a meta nem egyezik, leáll (FT6).
Terv: docs/PILOT_01_impl_plan_v1.md, 4.1 (PR1–PR6), 4.4 (FT1–FT9); spec v5, 8. és 12. pont.
"""
import argparse
import base64
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
import urllib3                     # a requests függősége; TA1: a ReadTimeoutError felismeréséhez

HERE = Path(__file__).parent
PILOT = HERE.parent
ITEMS = PILOT / "items" / "v2"
IMAGES = PILOT / "images" / "v1"
QUESTIONS = HERE / "questions_v2.json"
ORDER_DIR = PILOT / "runs" / "order_v1"
ORDERS = {"probe": "run_order_probe.jsonl", "pc": "run_order_pc.jsonl", "pc_v2": "run_order_pc.jsonl",
          "pc_alt": "run_order_pc.jsonl", "main": "run_order.jsonl",
          "think_probe": "run_order_think_probe.jsonl",
          # S1: második kör (docs/PILOT_02_round2_plan_v2.md)
          "calib_r2": "run_order_think_probe.jsonl", "pc_r2": "run_order_pc.jsonl",
          "pc_alt_r2": "run_order_pc.jsonl", "main_r2": "run_order.jsonl"}
ORDER_DIRS = {"think_probe": PILOT / "runs" / "order_think_probe_v1",      # R1: a többi szakasz az ORDER_DIR-ből
              "calib_r2": PILOT / "runs" / "order_think_probe_v1"}
OUT_DIRS = {"probe": PILOT / "probe" / "run_probe_v1", "pc": PILOT / "runs" / "pc", "pc_v2": PILOT / "runs" / "pc_v2",
            "pc_alt": PILOT / "runs" / "pc_alt", "main": PILOT / "runs" / "main",
            "think_probe": PILOT / "runs" / "think_probe",
            "calib_r2": PILOT / "runs" / "calib_r2", "pc_r2": PILOT / "runs" / "pc_r2",
            "pc_alt_r2": PILOT / "runs" / "pc_alt_r2", "main_r2": PILOT / "runs" / "main_r2"}
SEED_SALTS = {"think_probe": "think",         # R6: ezekben a szakaszokban a seed lenyomata a sóval kezdődik
              "calib_r2": "calib", "pc_r2": "r2", "pc_alt_r2": "r2", "main_r2": "r2"}
PLANS = {"think_probe": "docs/PILOT_01_think_probe_plan_v1.md, 8. pont",
         "calib_r2": "docs/PILOT_02_calib_plan_v1.md", "pc_r2": "docs/PILOT_02_round2_plan_v2.md",
         "pc_alt_r2": "docs/PILOT_02_round2_plan_v2.md", "main_r2": "docs/PILOT_02_round2_plan_v2.md"}
# V3: a nagy futtatás szakaszai (run_log 2026-11-22): saját item bank, kép-, kérdés- és sorrendmappa
V3_PHASES = ("pc_v3", "pc_alt_v3", "main_v3", "trap_v3", "b_pc_v3", "b_pc_alt_v3", "b_main_v3")
ORDERS.update({p: f"run_order_{p}.jsonl" for p in V3_PHASES})
ORDER_DIRS.update({p: PILOT / "runs" / "order_v3" for p in V3_PHASES})
OUT_DIRS.update({p: PILOT / "runs" / p for p in V3_PHASES})
SEED_SALTS.update({p: "v3" for p in V3_PHASES})
PLANS.update({p: "docs/PILOT_02_generator_plan_v6.md; run_log 2026-11-22 (szakaszok, R, alt (a))" for p in V3_PHASES})
# item bank: (items mappa, képmappa, kérdésfájl, a képmappa manifestjei); a régi szakaszok a v2-t használják
BANKS = {"v2": (ITEMS, IMAGES, QUESTIONS, ("render_manifest.json", "compose_manifest.json")),
         "v3": (PILOT / "items" / "v3", PILOT / "images" / "v3", HERE / "questions_v3.json", ("render_manifest.json",))}
PHASE_BANK = {p: ("v2" if p.startswith("b_") else "v3") for p in V3_PHASES}   # a B a v2 itemjeivel fut


def bank_for(phase):
    """V3: a szakasz item bankja (items, képek, kérdések, képmanifestek); alapból a v2."""
    return BANKS[PHASE_BANK.get(phase, "v2")]


ALT_PHASES = ("pc_alt", "pc_alt_r2")          # S2: csak a --types típusok, alt szöveggel
CONFIG_PHASES = ("calib_r2",)                 # S3: itt kötelező a --config (kimenet: runs/<szakasz>/<config>/)

# ------------------------------------------------------------------ a prompt (4.1)
SYSTEM = ("You are taking a visual reasoning test. Each question refers to one image of a rendered 3D scene. "
          "Follow the answer format exactly.")                                       # PR1 (a v0 szövege)
FORMAT = ('Reply in exactly two lines.\n'
          'Line 1: "Answer: " followed by exactly one of: {options}.\n'
          'Line 2: "Explanation: " followed by 1-3 sentences explaining your answer.')  # PR2 (a v0 szövege)

# ------------------------------------------------------------------ Ollama-beállítások (FT2)
TEMPERATURE = 0.7
NUM_PREDICT = 300                  # a válasz felső korlátja tokenben; két sor kb. 100 token
MODEL_OPTIONS = {                  # modellspecifikus beállítások (run_log, 2026-10-12)
    "ornith-1.5:9b": {"num_gpu": 999},   # 100% GPU; a minicpm-nél ez képpel CUDA OOM-ot adott
}
TIMEOUT = 600                      # másodperc hívásonként, a --timeout alapértéke (T1; a v1 futásai ezzel mentek)
RETRY_WAITS = (10, 60, 300)        # FT8: 3 újrapróba ennyi várakozással
MAX_ERROR_RUN = 2                  # ST2: ennyi egymás utáni hibasor után a futás megáll
MAX_TIMEOUT_RUN = 3                # TA4: ennyi egymás utáni időtúllépés után is megáll (beragadt szerver)
TIMEOUT_RULE = "T-a: az időtúllépés újrapróba nélkül rossz válasz (docs/PILOT_02_cloud_plan_v1.md, 6. pont)"
SEED_SCHEME = "sha256(item_id|variant|rep), első 8 hex → int, & 0x7fffffff"   # E1
SALTED_SEED_SCHEME = "sha256({salt}|item_id|variant|rep), első 8 hex → int, & 0x7fffffff"   # R6
THINK_LEVELS = ("false", "true", "low", "medium", "high", "xhigh", "max")   # R2: a --think értékei
ALT_REPEATS = 10                   # a fő futás 20 alt változata minden modellnél R = 10 (spec v5, 8. pont; PS3)
# a meta fájl ezen mezőinek egyezniük kell a folytatáshoz (FT6)
META_KEYS = ("phase", "types", "backend", "model", "model_digest", "repeats", "alt_repeats", "seed_scheme", "temperature", "num_predict",
             "options", "order_sha256", "items_sha256", "questions_sha256", "images_sha256", "system", "format",
             "think", "num_ctx", "config", "shard")
# R7, S5: a régebbi meták ezeket a mezőket nem tartalmazzák; ott az akkori (alap) érték érvényes
META_DEFAULTS = {"think": False, "num_ctx": None, "config": None, "shard": None}


# ------------------------------------------------------------------ segédfüggvények
def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256(path):
    return sha256_bytes(Path(path).read_bytes())


def read_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()]


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def safe_name(model):
    """Fájlnév a modellnévből (pl. qwen3.8:27b → qwen3.8_27b)."""
    return model.replace(":", "_").replace("/", "_")


def build_prompt(item, variant, questions):
    """PR2: a felhasználói üzenet szövege: bevezető mondat, a kérdés (main vagy alt), formátumutasítás."""
    q = questions["questions"][item["question"]]
    text = q[variant]
    if text is None:
        raise ValueError(f"{item['item_id']}: nincs {variant} szöveg")
    options = " or ".join(f'"{o}"' for o in q["options"])                          # PR3: rögzített sorrend
    return f"{questions['intros'][q['intro']]}\n{text}\n\n{FORMAT.format(options=options)}"


def seed_for(item_id, variant, rep, salt=None):
    """E1: hívásonként saját seed. A seed = ismétlés sorszáma minden itemnek ugyanazt a véletlenszám-sorozatot adta,
    így a mintavétel zaja az itemek között közös volt (run_log, 2026-10-27). Reprodukálható, de független.
    R6: sóval (pl. "think") a seed független a só nélküli szakaszok ugyanazon (item, változat, ismétlés) seedjétől."""
    key = f"{item_id}|{variant}|{rep}" if salt is None else f"{salt}|{item_id}|{variant}|{rep}"
    digest = hashlib.sha256(key.encode()).hexdigest()
    return int(digest[:8], 16) & 0x7FFFFFFF


def deadline_from(hhmm):
    """ST1: a HH:MM helyi időpont ma, vagy ha már elmúlt, holnap."""
    h, m = (int(x) for x in hhmm.split(":"))
    current = datetime.now()
    d = current.replace(hour=h, minute=m, second=0, microsecond=0)
    return d if d > current else d + timedelta(days=1)


def raise_interrupt(_signum, _frame):
    """ST3: a kill (SIGTERM) ugyanúgy álljon le, mint a Ctrl+C, hogy a lock törlődjön."""
    raise KeyboardInterrupt


def add_to_meta(meta_path, key, entry):
    """Egy bejegyzés a meta egy listájához (pl. resumed_with, stops); az egyezési mezőket nem érinti."""
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    meta.setdefault(key, []).append(entry)
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def reps_for(phase, variant, repeats):
    """Egy egység ismétlésszáma: a fő futás alt változatainál legfeljebb ALT_REPEATS, különben R."""
    return min(repeats, ALT_REPEATS) if phase == "main" and variant == "alt" else repeats


def order_path(phase):
    """R1: a szakasz sorrendfájlja; a thinking-próbáé külön mappában van, a többi az order_v1-ben."""
    return ORDER_DIRS.get(phase, ORDER_DIR) / ORDERS[phase]


def parse_shard(text):
    """S4: a --shard "K/N" szövegéből (K, N); 1 ≤ K ≤ N. Hiányában (1, 1), azaz egy szelet = minden hívás."""
    if text is None:
        return 1, 1
    try:
        k, n = (int(x) for x in text.split("/"))
    except ValueError:
        sys.exit(f"--shard: K/N alakú legyen (pl. 2/4), nem {text!r}.")
    if not 1 <= k <= n:
        sys.exit(f"--shard: 1 ≤ K ≤ N kell, nem {text!r}.")
    return k, n


def think_value(text):
    """R2: a --think szövegéből az Ollamának küldött érték: false/true → bool, a többi szintnév szövegként."""
    return {"false": False, "true": True}.get(text, text)


def units(phase, types):
    """A szakasz egységei sorrendben: (pozíció, item_id, változat). pc_alt: a PC-sorrendből szűrve (RO1)."""
    order = read_jsonl(order_path(phase))
    if phase in ALT_PHASES:                                                     # S2
        return [(u["position"], u["item_id"], "alt") for u in order if u["type"] in types]
    return [(u["position"], u["item_id"], u["variant"]) for u in order]


# ------------------------------------------------------------------ backend: Ollama
def ollama_info(host, model):
    """Ollama-verzió és a modell digestje (FT5)."""
    version = requests.get(f"{host}/api/version", timeout=10).json().get("version")
    tags = requests.get(f"{host}/api/tags", timeout=10).json().get("models", [])
    digest = next((m.get("digest") for m in tags if m.get("name") == model), None)
    if digest is None:
        raise RuntimeError(f"a modell nincs telepítve az Ollamában: {model}")
    return {"backend_version": version, "model_digest": digest}


def call_ollama(host, model, prompt, image_b64, seed, think=False, num_predict=NUM_PREDICT, num_ctx=None,
                timeout=TIMEOUT):
    """Egy hívás: rendszerprompt + egy felhasználói üzenet a képpel, előzmény nélkül (F1). Kivételt dob hiba esetén.
    R3: think / num_predict / num_ctx a kapcsolókból; az alapértékekkel a törzs byte-ra a v1-é (a num_ctx ki sem kerül)."""
    body = {"model": model, "stream": False, "think": think, "keep_alive": "30m",
            "options": {"temperature": TEMPERATURE, "seed": seed, "num_predict": num_predict,
                        **MODEL_OPTIONS.get(model, {}), **({"num_ctx": num_ctx} if num_ctx is not None else {})},
            "messages": [{"role": "system", "content": SYSTEM},
                         {"role": "user", "content": prompt, "images": [image_b64]}]}
    r = requests.post(f"{host}/api/chat", json=body, timeout=timeout)
    think_param = True
    if r.status_code == 400 and "think" in r.text:
        if think is not False:                         # R4: kért gondolkodásnál nincs csendes visszaesés
            raise RuntimeError(f"az Ollama elutasította a think={think!r} értéket: {r.text[:300]}")
        body.pop("think")                              # a modellnek nincs thinking-kapcsolója (v0 tapasztalat)
        think_param = False
        r = requests.post(f"{host}/api/chat", json=body, timeout=timeout)
    r.raise_for_status()
    j = r.json()
    msg = j["message"]
    extra = {} if think is False else {"think": think, "thinking": msg.get("thinking")}   # R5: a teljes szöveg
    return {"response": msg["content"], **extra,
            "thinking_chars": len(msg.get("thinking") or ""),   # PR5: ha mégis gondolkodott, ez látszik
            "think_param": think_param,
            "done_reason": j.get("done_reason"),                 # "length" = a NUM_PREDICT vágott
            "eval_count": j.get("eval_count"), "prompt_eval_count": j.get("prompt_eval_count")}


# ------------------------------------------------------------------ backend: Claude Code CLI (FT3)
CLAUDE_CWD = PILOT / "runs" / "_claude_cwd"   # üres mappa: ne kerüljön be CLAUDE.md vagy projektkontextus
CLAUDE_FLAGS = [                              # a `claude --help` (2.1.310) szerint; a 4.5 próbán ellenőrizzük (EP4)
    "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
    "--system-prompt", SYSTEM,                # PR1: a saját rendszerpromptunk a Claude Code-é helyett
    "--tools", "",                            # minden beépített eszköz tiltva
    "--strict-mcp-config",                    # MCP-szerverek nélkül (a felhasználó saját szerverei se töltődjenek be)
    "--safe-mode",                            # CLAUDE.md, skillek, pluginek, hookok kikapcsolva
    "--disable-slash-commands",
    "--no-session-persistence",               # F1: nincs mentett munkamenet, nincs előzmény
]


def claude_info():
    """A CLI verziója (FT5). A Claude-nak nincs digestje; a modellt hívásonként a jelentett azonosító rögzíti."""
    r = subprocess.run(["claude", "--version"], capture_output=True, text=True, timeout=30)
    return {"backend_version": r.stdout.strip(), "model_digest": None}


def call_claude(model, prompt, image_b64, _seed, timeout=TIMEOUT):
    """Egy hívás a Claude Code CLI-n át: a kép base64-ként az üzenetben (a 2026-10-07-i próba szerint működik).
    A seed nem állítható (spec 8. pont, 3. kockázat). Kivételt dob hiba esetén."""
    msg = {"type": "user", "message": {"role": "user", "content": [
        {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": image_b64}},
        {"type": "text", "text": prompt}]}}
    CLAUDE_CWD.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["claude", *CLAUDE_FLAGS, "--model", model], input=json.dumps(msg) + "\n",
                       capture_output=True, text=True, timeout=timeout, cwd=CLAUDE_CWD)
    answer, reported, thinking, tool_uses, result = None, set(), 0, 0, None
    for line in r.stdout.splitlines():        # a kimenet soronként egy JSON-esemény
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "assistant":
            reported.add(ev["message"].get("model"))
            for block in ev["message"].get("content", []):
                if block.get("type") == "thinking":       # PR5: ha gondolkodott, ez látszik
                    thinking += len(block.get("thinking") or "")
                elif block.get("type") == "tool_use":     # eszköz nem lehetne; ha mégis, látszik
                    tool_uses += 1
        elif ev.get("type") == "result":
            result = ev
            answer = ev.get("result")
    if r.returncode != 0 or result is None or result.get("is_error"):
        raise RuntimeError(((result or {}).get("result") or r.stderr or r.stdout or "nincs kimenet")[-400:])
    usage = result.get("usage") or {}
    return {"response": answer, "thinking_chars": thinking, "tool_uses": tool_uses,
            "reported_model": sorted(m for m in reported if m),
            "done_reason": result.get("stop_reason") or result.get("subtype"),
            "eval_count": usage.get("output_tokens"), "prompt_eval_count": usage.get("input_tokens")}


# ------------------------------------------------------------------ fájlkezelés: lock, meta, folytatás
class Lock:
    """FT7: amíg a futás él, <modell>.lock jelzi; egy második indítás ezt látja, és leáll."""

    def __init__(self, path):
        self.path = path

    def __enter__(self):
        try:
            fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            sys.exit(f"Leállás: {self.path} létezik (fut egy másik folyamat: {self.path.read_text().strip()}). "
                     "Ha biztosan nem fut, a lock fájl kézzel törölhető.")
        os.write(fd, f"pid {os.getpid()}, {now()}".encode())
        os.close(fd)
        return self

    def __exit__(self, *_):
        self.path.unlink(missing_ok=True)


def check_meta(meta_path, meta):
    """FT6: új futásnál kiírja a metát; folytatásnál a META_KEYS mezőknek egyezniük kell."""
    if not meta_path.exists():
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return
    old = json.loads(meta_path.read_text(encoding="utf-8"))
    diff = [k for k in META_KEYS if old.get(k, META_DEFAULTS.get(k)) != meta.get(k)]   # R7
    if diff:
        sys.exit(f"Leállás: a meglévő futás beállításai eltérnek ({', '.join(diff)}); nem folytatom.")
    if old.get("backend_version") != meta.get("backend_version"):   # pl. a Claude Code CLI magától frissült
        print(f"Figyelem: a backend verziója változott ({old.get('backend_version')} → "
              f"{meta.get('backend_version')}); a folytatás a metába kerül.", flush=True)
        add_to_meta(meta_path, "resumed_with", {"at": now(), "backend_version": meta.get("backend_version")})
    old_timeout = old.get("timeout", TIMEOUT)                         # H1 (a): a régi meták 600 s-mal futottak
    if old_timeout != meta.get("timeout"):                            # csak azt dönti el, mikor hiba egy hívás
        print(f"Figyelem: a timeout változott ({old_timeout} → {meta.get('timeout')} s); "
              f"a folytatás a metába kerül.", flush=True)
        add_to_meta(meta_path, "resumed_with", {"at": now(), "timeout": meta.get("timeout")})


def load_done(out_path):
    """A már kiírt sorok. Egy félbemaradt (új sor nélküli) utolsó sort levág (FT6)."""
    if not out_path.exists():
        return []
    raw = out_path.read_bytes()
    if raw and not raw.endswith(b"\n"):
        cut = raw.rfind(b"\n") + 1
        print(f"Figyelem: félbemaradt utolsó sor levágva ({len(raw) - cut} bájt).", flush=True)
        with open(out_path, "r+b") as f:
            f.truncate(cut)
        raw = raw[:cut]
    return [json.loads(line) for line in raw.decode("utf-8").splitlines()]


# ------------------------------------------------------------------ egy hívás, újrapróbákkal
def is_timeout(e):
    """TA1, TA5: a kérés elment, de a válasz nem jött meg időben. A kapcsolódási időtúllépés (ConnectTimeout)
    nem ilyen: az hálózati hiba, újrapróbát kap. A requests a törzs olvasása közbeni időtúllépést
    ConnectionError-ba csomagolja; az eredeti urllib3-hiba az első argumentum."""
    if isinstance(e, (requests.exceptions.ReadTimeout, subprocess.TimeoutExpired)):
        return True
    return isinstance(e, requests.exceptions.ConnectionError) and bool(e.args) \
        and isinstance(e.args[0], urllib3.exceptions.ReadTimeoutError)


def attempt(call, *args):
    """FT8: hívás 3 újrapróbával; visszaadja az eredményt vagy a hibát, és a próbálkozások számát.
    T-a (TA2, TA3): időtúllépésnél nincs újrapróba; a sor nem hiba, hanem válasz nélküli, időtúllépett hívás."""
    error = None
    for n, wait in enumerate((0,) + RETRY_WAITS, start=1):
        if wait:
            print(f"   hiba: {error}; újrapróba {wait} s múlva", flush=True)
            time.sleep(wait)
        start = time.monotonic()
        try:
            result = call(*args)
            return {**result, "error": None, "timed_out": False, "attempts": n,
                    "duration_s": round(time.monotonic() - start, 3)}
        except Exception as e:                    # a hálózati és szerverhibák mind technikai hibák
            if is_timeout(e):
                return {"response": None, "error": None, "timed_out": True, "done_reason": "timeout",
                        "timeout_detail": f"{type(e).__name__}: {e}"[:300], "attempts": n,
                        "duration_s": round(time.monotonic() - start, 3)}
            error = f"{type(e).__name__}: {e}"
    return {"response": None, "error": error, "timed_out": False, "attempts": n, "duration_s": None}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--phase", required=True, choices=list(ORDERS))
    ap.add_argument("--backend", required=True, choices=["ollama", "claude"])
    ap.add_argument("--model", required=True)
    ap.add_argument("--repeats", required=True, type=int, help="R (FT1: a 4.5 próbán mérve)")
    ap.add_argument("--types", nargs="+", default=None, help="pc_alt: az újrapróbázandó PC-típusok")
    ap.add_argument("--host", default="http://localhost:11434")
    ap.add_argument("--retry-errors", action="store_true")
    ap.add_argument("--until", default=None, help="ST1: HH:MM helyi idő; utána új hívást nem indít")
    ap.add_argument("--think", default="false", choices=THINK_LEVELS, help="R2: Ollama think (alap: false, a v1)")
    ap.add_argument("--num-predict", type=int, default=NUM_PREDICT, help=f"R2: tokenkorlát (alap: {NUM_PREDICT})")
    ap.add_argument("--num-ctx", type=int, default=None, help="R2: kontextushossz (alap: nincs beállítva)")
    ap.add_argument("--shard", default=None, help="S4: K/N, pl. 2/4; ez a folyamat csak a hívások N-ed részét futtatja")
    ap.add_argument("--timeout", type=int, default=TIMEOUT, help=f"T1: másodperc hívásonként (alap: {TIMEOUT})")
    ap.add_argument("--config", default=None, help="S3: a kalibrációs konfiguráció neve (pl. C1); csak calib_r2")
    a = ap.parse_args()
    think = think_value(a.think)
    shard_k, shard_n = parse_shard(a.shard)                                       # S4
    if a.timeout < 1:                                                             # T4
        sys.exit(f"--timeout: legalább 1 s kell, nem {a.timeout}.")
    if (a.phase in CONFIG_PHASES) != bool(a.config):                              # S3
        sys.exit("A --config csak a calib_r2 szakaszhoz kell, és ott kötelező.")
    if a.config and not a.config.replace("_", "").replace("-", "").isalnum():
        sys.exit(f"--config: csak betű, szám, - és _ lehet (mappanév lesz), nem {a.config!r}.")
    if a.backend == "claude" and (think is not False or a.num_predict != NUM_PREDICT or a.num_ctx is not None):
        sys.exit("A --think, --num-predict és --num-ctx csak az Ollama backendnél állítható.")
    deadline = deadline_from(a.until) if a.until else None
    signal.signal(signal.SIGTERM, raise_interrupt)
    if (a.phase in ALT_PHASES) != bool(a.types):                                  # S2
        sys.exit("A --types csak a pc_alt és a pc_alt_r2 szakaszhoz kell, és ott kötelező.")
    if a.types and not set(a.types) <= {"A-PC-cube", "A-PC-figure", "B-PC-2"}:
        sys.exit("pc_alt: csak a kapuzó PC-típusok (A-PC-cube, A-PC-figure, B-PC-2) kaphatnak alt szöveget.")

    items_dir, images_dir, questions_path, image_manifests = bank_for(a.phase)   # V3
    items = {it["item_id"]: it for it in read_jsonl(items_dir / "items.jsonl")}
    questions = json.loads(questions_path.read_text(encoding="utf-8"))
    todo_units = units(a.phase, a.types)
    if a.backend == "ollama":
        info = ollama_info(a.host, a.model)
        call = lambda p, img, s: call_ollama(a.host, a.model, p, img, s, think, a.num_predict, a.num_ctx,
                                                 a.timeout)                         # T2
    else:
        info, call = claude_info(), lambda p, img, s: call_claude(a.model, p, img, s, a.timeout)   # T2

    out_dir = OUT_DIRS[a.phase] / a.config if a.config else OUT_DIRS[a.phase]           # S3
    out_dir.mkdir(parents=True, exist_ok=True)
    name = safe_name(a.model) + ("" if think is False else f"__think-{a.think}")          # R8
    name += f"__shard-{shard_k}-of-{shard_n}" if shard_n > 1 else ""                     # S6
    out_path, meta_path = out_dir / f"{name}.jsonl", out_dir / f"{name}.meta.json"
    salt = SEED_SALTS.get(a.phase)                                                          # R6
    meta = {"phase": a.phase, "types": a.types, "backend": a.backend, "model": a.model, **info,
            "host": a.host if a.backend == "ollama" else None, "repeats": a.repeats, "alt_repeats": ALT_REPEATS,
            "seed_scheme": (SEED_SCHEME if salt is None else SALTED_SEED_SCHEME.format(salt=salt))
                           if a.backend == "ollama" else None,
            # a Claude-nál ezek nem állíthatók (spec 8. pont), ezért ott None
            "temperature": TEMPERATURE if a.backend == "ollama" else None,
            "num_predict": a.num_predict if a.backend == "ollama" else None,
            "think": think, "num_ctx": a.num_ctx,                                           # R7
            "config": a.config, "shard": f"{shard_k}/{shard_n}" if shard_n > 1 else None,  # S5
            "timeout": a.timeout,                                       # T3, H1 (a): nem egyezési mező, lásd check_meta
            "timeout_rule": TIMEOUT_RULE,                               # TA6: nem egyezési mező
            "options": MODEL_OPTIONS.get(a.model, {}) if a.backend == "ollama" else CLAUDE_FLAGS,
            "order_file": ORDERS[a.phase], "order_sha256": sha256(order_path(a.phase)),
            "items_sha256": sha256(items_dir / "items.jsonl"), "questions_sha256": sha256(questions_path),
            "images_sha256": {m: sha256(images_dir / m) for m in image_manifests},
            "system": SYSTEM, "format": FORMAT, "created_at": now(),
            "plan": PLANS.get(a.phase, "docs/PILOT_01_impl_plan_v1.md, 4.4")}

    with Lock(out_dir / f"{name}.lock"):
        check_meta(meta_path, meta)
        done = load_done(out_path)
        latest = {}                                   # (pozíció, ismétlés) → az utolsó sor
        for row in done:
            latest[(row["position"], row["rep"])] = row
        # S4: a szakasz összes hívása a sorrendben (pozíció, azon belül ismétlés); ebből a k-adik
        # (0-tól számolva) akkor ezé a szeleté, ha k mod N = K − 1. A kiosztás a teljes listából megy,
        # nem a hátralévőkből, így folytatáskor minden hívás ugyanabban a szeletben marad.
        all_jobs = [(p, i, v, r) for p, i, v in todo_units for r in range(1, reps_for(a.phase, v, a.repeats) + 1)]
        my_jobs = [j for k, j in enumerate(all_jobs) if k % shard_n == shard_k - 1]
        if a.retry_errors:                            # FT8: csak azok, amelyeknek az utolsó sora hiba
            jobs = [(p, i, v, r) for p, i, v, r in my_jobs
                    if (p, r) in latest and latest[(p, r)]["error"] is not None]
            pass_name = "retry"
        else:
            jobs = [(p, i, v, r) for p, i, v, r in my_jobs if (p, r) not in latest]
            pass_name = "main"
        print(f"{a.model} / {a.phase}" + (f" / {a.config}" if a.config else "")
              + (f" / szelet {shard_k}/{shard_n}" if shard_n > 1 else "")
              + f": {len(jobs)} hívás hátra ({len(latest)} kész)"
              + (f", megállás {deadline:%m-%d %H:%M}-kor" if deadline else ""), flush=True)

        stop, written, error_run, timeout_run = "kész", 0, 0, 0
        try:
            with open(out_path, "a", encoding="utf-8") as f:
                image_cache = {}
                for k, (pos, item_id, variant, rep) in enumerate(jobs, start=1):
                    if deadline and datetime.now() >= deadline:                     # ST1
                        stop = f"időhatár ({a.until})"
                        break
                    it = items[item_id]
                    prompt = build_prompt(it, variant, questions)
                    image = f"{it['scene_id']}.png"
                    if image not in image_cache:
                        image_cache = {image: base64.b64encode((images_dir / image).read_bytes()).decode()}
                    started = now()
                    seed = seed_for(item_id, variant, rep, salt)           # E1, R6
                    res = attempt(call, prompt, image_cache[image], seed)
                    row = {"model": a.model, "phase": a.phase, "position": pos, "item_id": item_id,
                           "variant": variant, "rep": rep, "seed": seed if a.backend == "ollama" else None,
                           "pass": pass_name,
                           "image": image, "prompt_sha256": sha256_bytes((SYSTEM + "\n\n" + prompt).encode()),
                           "started_at": started, **res}
                    f.write(json.dumps(row, ensure_ascii=False) + "\n")
                    f.flush()
                    os.fsync(f.fileno())
                    written += 1
                    status = ("HIBA" if res["error"] else
                              f"IDŐTÚLLÉPÉS ({res['duration_s']} s)" if res["timed_out"] else f"{res['duration_s']} s")
                    print(f"[{k}/{len(jobs)}] {pos} {item_id} {variant} r{rep}: {status}", flush=True)
                    error_run = error_run + 1 if res["error"] else 0
                    timeout_run = timeout_run + 1 if res["timed_out"] else 0
                    if error_run >= MAX_ERROR_RUN:                                  # ST2
                        stop = (f"{MAX_ERROR_RUN} egymás utáni hibasor (valószínűleg kifogyott a keret, "
                                f"vagy nem fut a szerver): {res['error'][:200]}")
                        break
                    if timeout_run >= MAX_TIMEOUT_RUN:                              # TA4
                        stop = (f"{MAX_TIMEOUT_RUN} egymás utáni időtúllépés ({a.timeout} s): "
                                f"valószínűleg beragadt a szerver vagy a GPU")
                        break
        except KeyboardInterrupt:                                                 # ST3: Ctrl+C vagy kill
            stop = "megszakítva (Ctrl+C / kill)"
        add_to_meta(meta_path, "stops", {"at": now(), "pass": pass_name, "reason": stop, "written": written})
    print(f"Megállt: {stop}; {written} új sor.", flush=True)
    if stop != "kész":
        sys.exit(1)


if __name__ == "__main__":
    main()
