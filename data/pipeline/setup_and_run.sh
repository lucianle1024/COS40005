#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 1 || $# -gt 2 ]]; then
    echo "Usage: bash data/pipeline/setup_and_run.sh <case_id> [zircolite_path]" >&2
    exit 1
fi

CASE_ID="$1"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
VENV_DIR="$REPO_ROOT/.venv"

ZIRCOLITE_BIN="${2:-${ZIRCOLITE_BIN:-$SCRIPT_DIR/Zircolite-4.9.0-linux-x64/Zircolite}}"

if [[ ! -f "$ZIRCOLITE_BIN" ]]; then
    echo "[ERROR] Zircolite executable not found: $ZIRCOLITE_BIN" >&2
    exit 1
fi

chmod u+x "$ZIRCOLITE_BIN"

echo "[setup] Creating virtual environment..."
python3 -m venv "$VENV_DIR"

echo "[setup] Installing Python requirements..."
"$VENV_DIR/bin/python" -m pip install -r "$SCRIPT_DIR/requirements.txt"

export ZIRCOLITE_BIN
export PATH="$VENV_DIR/bin:$PATH"

echo "[setup] Using Zircolite: $ZIRCOLITE_BIN"
bash "$SCRIPT_DIR/run_pipeline.sh" "$CASE_ID"