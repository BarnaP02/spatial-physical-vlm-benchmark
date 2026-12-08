#!/usr/bin/env bash
# PILOT_02 – felhő: beállítás a bérelt gépen (docs/PILOT_02_cloud_plan_v1.md, S1–S7).
#
# Használat a gépen, a felmásolt pilot/ mappában:
#   bash cloud/setup.sh cloud/out/manifest_<idő>.sha256 cloud/out/models_ref_<idő>.json
#
# Az első hibánál megáll. Újra futtatható (S5): a kész lépéseket átugorja,
# de a hash-ellenőrzést (1.) és a modellek összevetését (5.) mindig elvégzi.
set -euo pipefail

OLLAMA_VERSION=0.40.0     # a helyi verzió
UV_VERSION=0.13.1         # 2026-10-14; ismeri a Python 3.14.8-at (S6)
PY_VERSION=3.14.8         # L3: ugyanaz, mint helyben
REQUESTS_VERSION=2.34.2   # a helyi verzió
export OLLAMA_MODELS="$HOME/ollama_models"   # az indító szkript is ezt használja

MANIFEST=${1:?a hash-lista útja kell}
REF=${2:?a modellreferencia útja kell}
cd "$(dirname "$0")/.."   # a pilot/ mappa: a run.py innen keresi a fájlokat
log() { echo "[setup $(date -u +%H:%M:%S)] $*"; }

# 1. a csomag ép-e (P3)
log "1/6 hash-ellenőrzés"
sha256sum -c --quiet "$MANIFEST"

# 2. Python a uv-vel (L3, S6)
log "2/6 uv $UV_VERSION + Python $PY_VERSION"
export PATH="$HOME/.local/bin:$PATH"
if [[ "$(uv --version 2>/dev/null || true)" != "uv $UV_VERSION"* ]]; then
  curl -LsSf "https://astral.sh/uv/$UV_VERSION/install.sh" | sh
fi
uv python install "$PY_VERSION"
[[ -d .venv ]] || uv venv --python "$PY_VERSION" .venv
uv pip install --python .venv/bin/python "requests==$REQUESTS_VERSION"
.venv/bin/python -c "import sys; v = sys.version.split()[0]; assert v == '$PY_VERSION', v"

# 3. Ollama rögzített verzióval (S7); a telepítő SHA-ját megőrizzük az újrafuttatáshoz
log "3/6 Ollama $OLLAMA_VERSION"
SHA_FILE="$HOME/.ollama_install_sha256"
if [[ "$(ollama --version 2>&1 || true)" != *"$OLLAMA_VERSION"* ]]; then
  curl -fsSL https://ollama.com/install.sh -o /tmp/ollama_install.sh
  sha256sum /tmp/ollama_install.sh | cut -d' ' -f1 > "$SHA_FILE"
  OLLAMA_VERSION=$OLLAMA_VERSION sh /tmp/ollama_install.sh
fi
[[ "$(ollama --version 2>&1)" == *"$OLLAMA_VERSION"* ]] || { log "rossz Ollama-verzió"; exit 1; }
INSTALL_SH_SHA=$(cat "$SHA_FILE" 2>/dev/null || echo unknown)

# S1: a rendszerszolgáltatás ki; a szervert mi indítjuk, ismert beállításokkal
sudo systemctl disable --now ollama 2>/dev/null || true
mkdir -p runs/_env
ollama serve > "runs/_env/setup_ollama_$(date -u +%Y%m%dT%H%M%SZ).log" 2>&1 &
SERVE_PID=$!
trap 'kill $SERVE_PID 2>/dev/null || true' EXIT   # a setup végén a szerver leáll
for _ in $(seq 60); do curl -s localhost:11434/api/version > /dev/null && break; sleep 1; done
curl -s localhost:11434/api/version > /dev/null || { log "az Ollama nem indult el"; exit 1; }

# 4. a modellek letöltése (a referenciában szereplő nevek)
log "4/6 modellek letöltése"
for m in $(.venv/bin/python -c "import json, sys; print(' '.join(json.load(open(sys.argv[1]))['models']))" "$REF"); do
  ollama pull "$m"
done

# 5–6. összevetés a referenciával (L2, S2) és a környezet felírása (S4); eltérésnél kilépési kód 1
log "5/6 modellek összevetése, 6/6 környezet"
.venv/bin/python cloud/models.py check "$REF" --manifest "$MANIFEST" \
  --install-sh-sha "$INSTALL_SH_SHA" --uv-version "$UV_VERSION"

log "kész"
