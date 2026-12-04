#!/usr/bin/env python3

# Run the script in repo root directory:
# python data/pipeline/run_case_docker.py case_01

import os
import subprocess
import sys
from pathlib import Path

def main():
    if len(sys.argv) != 2:
        print("Usage: python data/pipeline/run_case_docker.py <case_id>", file=sys.stderr)
        return 2

    pipeline_dir = Path(__file__).resolve().parent
    repo_root = pipeline_dir.parents[1]
    scenarios_dir = (repo_root / "data" / "scenarios").resolve()
    case_id = sys.argv[1]
    case_dir = (scenarios_dir / case_id).resolve()

    try:
        case_dir.relative_to(scenarios_dir)
    except ValueError:
        print("[ERROR] Case path must be inside data/scenarios.", file=sys.stderr)
        return 2

    if not case_dir.is_dir():
        print(f"[ERROR] Case directory not found: {case_dir}", file=sys.stderr)
        return 2

    dockerfile = pipeline_dir / "Dockerfile"
    image_name = "cos40005-pipeline:local"

    if not dockerfile.is_file():
        print(f"[ERROR] Dockerfile not found: {dockerfile}", file=sys.stderr)
        return 2

    if subprocess.run(["docker", "info"], stdout=subprocess.DEVNULL,
                      stderr=subprocess.DEVNULL).returncode != 0:
        print("[ERROR] Docker is unavailable or its daemon is not running.", file=sys.stderr)
        return 1

    build_cmd = [
        "docker", "build",
        "--file", str(dockerfile),
        "--tag", image_name,
        str(repo_root),
    ]
    result = subprocess.run(build_cmd)
    if result.returncode:
        return result.returncode

    scenarios_mount = f"type=bind,source={scenarios_dir},target=/app/data/scenarios"
    run_cmd = [
        "docker", "run", "--rm",
        "--workdir", "/tmp",
        "--mount", scenarios_mount,
    ]

    # On Linux and macOS, make generated files belong to the invoking user.
    if os.name == "posix" and hasattr(os, "getuid"):
        run_cmd.extend(["--user", f"{os.getuid()}:{os.getgid()}"])
        run_cmd.extend(["--env", "HOME=/tmp"])

    run_cmd.extend([
        "--env",
        f"EVIDENCE_ARCHIVE_PASSWORD={os.environ.get('EVIDENCE_ARCHIVE_PASSWORD', 'infected')}",
        image_name,
        case_id,
    ])

    return subprocess.run(run_cmd).returncode


if __name__ == "__main__":
    raise SystemExit(main())