#!/usr/bin/env bash                                                                
# Runs the full pipeline for a given case.                                         
# Usage: bash data/pipeline/run_pipeline.sh case_01                                
#                                                                                  
# Requires:                                                                        
#   - data/pipeline/zircolite  (download separately)                                                        
#   - pip install duckdb  

# Run the script from repo root with:
# bash data/pipeline/run_pipeline.sh case_01/case2     
                                                                                    
set -euo pipefail                                                                  
                                                                                    
CASE_ID="${1:-}"                                                                   
if [ -z "$CASE_ID" ]; then
    echo "Usage: bash run_pipeline.sh <case_id>  (e.g. case_01)" >&2
    exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
CASE_DIR="$REPO_ROOT/data/scenarios/$CASE_ID"

if [ "$CASE_ID" = "case_03" ]; then
    python3 "$SCRIPT_DIR/case_03_workflow.py" \
        --input "$CASE_DIR/dataset.zip" \
        --member "host1_bestpractice/winlogbeat_01.jsonl" \
        --config "$SCRIPT_DIR/case_03_config.json" \
        --output "$CASE_DIR/case_03_evidence.json"

    EVIDENCE_ARCHIVE_PASSWORD="${EVIDENCE_ARCHIVE_PASSWORD:-infected}" \
        bash "$SCRIPT_DIR/encrypt.sh" "$CASE_ID"

    rm -f "$CASE_DIR/case_03_evidence.json"
    exit 0
fi

# Find the raw zip
ZIP_PATH="$(find "$CASE_DIR" -maxdepth 1 -name "*.zip" | head -1)"
if [ -z "$ZIP_PATH" ]; then
    echo "[ERROR] No .zip file found in $CASE_DIR" >&2
    exit 1
fi
echo "[pipeline] Found zip: $ZIP_PATH"

# Extract to a temp directory
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT   # always clean up on exit
export PIPELINE_WORK_DIR="$TMP_DIR"

echo "[pipeline] Extracting to $TMP_DIR..."
unzip -q "$ZIP_PATH" -d "$TMP_DIR"

# Find the NDJSON file inside
NDJSON_PATH="$(find "$TMP_DIR" -name "*.json" -o -name "*.ndjson" | head -1)"      
if [ -z "$NDJSON_PATH" ]; then
    echo "[ERROR] No JSON/NDJSON file found after extraction" >&2
    exit 1
fi
echo "[pipeline] NDJSON: $NDJSON_PATH"

# Step 1: Zircolite detection
echo "[pipeline] --- Step 1: Zircolite ---"
python3 "$SCRIPT_DIR/1_detect.py" "$CASE_ID" "$NDJSON_PATH"

# Step 2: DuckDB extraction
echo "[pipeline] --- Step 2: DuckDB ---"
python3 "$SCRIPT_DIR/2_extract.py" "$CASE_ID" "$NDJSON_PATH"

echo "[pipeline] Done. Output: $CASE_DIR/${CASE_ID}_evidence.json" 

# Step 3: Package the generated outputs
echo "[pipeline] --- Step 3: Encrypted package ---"
bash "$SCRIPT_DIR/encrypt.sh" "$CASE_ID"

echo "[pipeline] Done. Archive: $CASE_DIR/${CASE_ID}_data.7z"

rm -f "$CASE_DIR/${CASE_ID}_evidence.json" "$CASE_DIR/sigma_detections.json"