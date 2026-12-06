#!/usr/bin/env python3
"""Cross-platform development runner for the COS40005 backend and frontend."""

# Run: python run_dev.py

from __future__ import annotations

import argparse
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ROOT_DIR / "src" / "backend"
FRONTEND_DIR = ROOT_DIR / "src" / "frontend"


def find_backend_python() -> str:
    """Return the preferred Python executable for the FastAPI backend."""
    candidates = [
        BACKEND_DIR / ".venv" / "Scripts" / "python.exe",
        BACKEND_DIR / ".venv" / "bin" / "python",
        ROOT_DIR / ".venv" / "Scripts" / "python.exe",
        ROOT_DIR / ".venv" / "bin" / "python",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    return sys.executable


def find_npm() -> str:
    """Return the npm executable path or raise FileNotFoundError."""
    npm_path = shutil.which("npm")
    if npm_path:
        return npm_path
    raise FileNotFoundError(
        "Could not find 'npm' on PATH. Install Node.js (>=22.12.0) and try again."
    )


def terminate_process(proc: subprocess.Popen[bytes] | subprocess.Popen[str]) -> None:
    """Gracefully terminate a child process, falling back to kill."""
    if proc.poll() is not None:
        return
    try:
        if os.name == "nt":
            proc.terminate()
        else:
            proc.send_signal(signal.SIGTERM)
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=5)
    except OSError:
        pass


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the COS40005 FastAPI backend and React frontend together."
    )
    parser.add_argument(
        "--backend-port",
        type=int,
        default=8000,
        help="Port for the FastAPI backend (default: 8000).",
    )
    parser.add_argument(
        "--no-reload",
        action="store_true",
        help="Disable uvicorn auto-reload for the backend.",
    )
    parser.add_argument(
        "--install",
        action="store_true",
        help="Run 'npm ci --ignore-scripts' if src/frontend/node_modules is missing.",
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--backend-only",
        action="store_true",
        help="Start only the FastAPI backend.",
    )
    group.add_argument(
        "--frontend-only",
        action="store_true",
        help="Start only the React frontend.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    processes: list[tuple[str, subprocess.Popen[bytes]]] = []

    try:
        if not args.frontend_only:
            backend_python = find_backend_python()
            backend_cmd = [
                backend_python,
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(args.backend_port),
            ]
            if not args.no_reload:
                backend_cmd.append("--reload")

            print(f"[backend] Starting with {backend_python} on http://127.0.0.1:{args.backend_port}")
            backend_proc = subprocess.Popen(backend_cmd, cwd=BACKEND_DIR)
            processes.append(("backend", backend_proc))

        if not args.backend_only:
            npm_cmd = find_npm()
            node_modules = FRONTEND_DIR / "node_modules"
            if not node_modules.exists():
                if args.install:
                    print("[frontend] node_modules missing; running 'npm ci --ignore-scripts'...")
                    subprocess.run(
                        [npm_cmd, "ci", "--ignore-scripts"],
                        cwd=FRONTEND_DIR,
                        check=True,
                    )
                else:
                    print(
                        "[frontend] Warning: src/frontend/node_modules not found. "
                        "Run with --install or run 'npm ci --ignore-scripts' in src/frontend.",
                        file=sys.stderr,
                    )

            frontend_env = os.environ.copy()
            if args.backend_port != 8000 and "VITE_API_BASE_URL" not in frontend_env:
                frontend_env["VITE_API_BASE_URL"] = f"http://127.0.0.1:{args.backend_port}"

            print("[frontend] Starting Vite dev server on http://127.0.0.1:5173")
            frontend_proc = subprocess.Popen(
                [npm_cmd, "run", "dev"],
                cwd=FRONTEND_DIR,
                env=frontend_env,
            )
            processes.append(("frontend", frontend_proc))

        while processes:
            for name, proc in processes:
                code = proc.poll()
                if code is not None:
                    print(f"[{name}] Exited with code {code}. Shutting down...")
                    return code
            time.sleep(0.5)

    except KeyboardInterrupt:
        print("\nStopping servers...")
        return 0
    except (FileNotFoundError, subprocess.CalledProcessError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    finally:
        for _, proc in reversed(processes):
            terminate_process(proc)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
