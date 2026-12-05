#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 ]]; then
    echo "Usage: bash data/pipeline/encrypt.sh <case_id>" >&2
    exit 1
fi

CASE_ID="$1"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
CASE_DIR="$REPO_ROOT/data/scenarios/$CASE_ID"

SEVEN_ZIP="${SEVEN_ZIP:-7z}"
PASSWORD="${EVIDENCE_ARCHIVE_PASSWORD:-infected}"

EVIDENCE_FILE="${CASE_ID}_evidence.json"
DETECTIONS_FILE="sigma_detections.json"
DETECTIONS_PATH="${PIPELINE_WORK_DIR:-$CASE_DIR}/$DETECTIONS_FILE"
ARCHIVE_PATH="$CASE_DIR/${CASE_ID}_data.7z"
CHECKSUM_PATH="$ARCHIVE_PATH.sha256"
TEMP_DIR="$(mktemp -d)"
TEMP_ARCHIVE="$TEMP_DIR/$(basename "$ARCHIVE_PATH")"

trap 'rm -rf "$TEMP_DIR"' EXIT

if ! command -v "$SEVEN_ZIP" >/dev/null 2>&1; then
    echo "[ERROR] 7-Zip command not found: $SEVEN_ZIP" >&2
    echo "Install 7-Zip, or set SEVEN_ZIP to its executable path." >&2
    exit 1
fi

EVIDENCE_PATH="$CASE_DIR/$EVIDENCE_FILE"
if [[ ! -f "$EVIDENCE_PATH" ]]; then
    echo "[ERROR] Expected pipeline output not found: $EVIDENCE_PATH" >&2
    exit 1
fi

PAYLOAD_DIR="$TEMP_DIR/payload"
mkdir "$PAYLOAD_DIR"
cp "$EVIDENCE_PATH" "$PAYLOAD_DIR/$EVIDENCE_FILE"

ARCHIVE_FILES=("$EVIDENCE_FILE")
if [[ -f "$DETECTIONS_PATH" ]]; then
    cp "$DETECTIONS_PATH" "$PAYLOAD_DIR/$DETECTIONS_FILE"
    ARCHIVE_FILES+=("$DETECTIONS_FILE")
elif [[ "$CASE_ID" != "case_03" ]]; then
    echo "[ERROR] Expected detections output not found: $DETECTIONS_PATH" >&2
    exit 1
fi

(
    cd "$PAYLOAD_DIR"
    # 7z uses AES-256 for 7z archives. -mhe=on encrypts archive headers.
    "$SEVEN_ZIP" a -t7z -mhe=on -mx=9 "-p$PASSWORD" \
        "$TEMP_ARCHIVE" "${ARCHIVE_FILES[@]}"
)

"$SEVEN_ZIP" t "-p$PASSWORD" "$TEMP_ARCHIVE"

mv "$TEMP_ARCHIVE" "$ARCHIVE_PATH"
sha256sum "$ARCHIVE_PATH" > "$TEMP_DIR/checksum"
mv "$TEMP_DIR/checksum" "$CHECKSUM_PATH"

echo "[package] Encrypted archive: $ARCHIVE_PATH"
echo "[package] SHA-256 checksum: $CHECKSUM_PATH"