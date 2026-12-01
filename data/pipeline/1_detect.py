"""
Step 1: Run Zircolite with Sigma rules against the extracted NDJSON events.
Writes Sigma detections to sigma_detections.json in the case directory.

Usage: python 1_detect.py <case_id> <ndjson_path>
    case_id    : scenario directory name, e.g. case_01
    ndjson_path: path to the extracted JSON Lines event file
"""
import os                                                                             
import argparse                                                                    
import json                                                                        
import subprocess                                                                  
import sys                                                                         
from pathlib import Path                                                           
                                                                                    
                                                                                    
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("case_id", help="e.g. case_01")
    parser.add_argument("ndjson_path", help="path to the extracted NDJSON file")
    args = parser.parse_args()

    pipeline_dir = Path(__file__).resolve().parent
    repo_root = pipeline_dir.parents[1]
    case_dir = repo_root / "data" / "scenarios" / args.case_id
    zircolite_bin = Path(
        os.environ.get("ZIRCOLITE_BIN", str(pipeline_dir / "Zircolite"))
    ).expanduser()
    work_dir = Path(os.environ.get("PIPELINE_WORK_DIR", str(case_dir)))
    work_dir.mkdir(parents=True, exist_ok=True)
    detections_path = work_dir / "sigma_detections.json"
    ndjson_path = Path(args.ndjson_path)

    if not zircolite_bin.is_file():
        sys.exit(
            f"[ERROR] Zircolite executable not found: {zircolite_bin}\n"
            "Set ZIRCOLITE_BIN to its location."
        )
    if not ndjson_path.is_file():
        sys.exit(f"[ERROR] NDJSON file not found: {ndjson_path}")

    print(f"[1_detect] case={args.case_id}, input={ndjson_path.name}")

    cmd = [
        str(zircolite_bin),
        "--events", str(ndjson_path),
        "--json-input",
        "--outfile", str(detections_path),
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.stdout:
        print(result.stdout)
    if result.returncode != 0:
        if result.stderr:
            print(result.stderr, file=sys.stderr)
        sys.exit(f"[ERROR] Zircolite exited with code {result.returncode}")

    if not detections_path.is_file():
        sys.exit(f"[ERROR] Zircolite did not create detections file: {detections_path}")

    detections = json.loads(detections_path.read_text())
    print(f"[1_detect] Done — {len(detections)} detection(s) → {detections_path}")


if __name__ == "__main__":
    main() 