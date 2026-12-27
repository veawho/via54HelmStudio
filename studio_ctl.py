#!/usr/bin/env python3
"""Standalone launcher for via54HelmStudio (Composer :8101 + Dispatch :8102)."""
import argparse, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser(description="via54HelmStudio standalone launcher")
    ap.add_argument("--only", default="composer,dispatch", help="Comma list: composer,dispatch")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--data-dir", default=str(ROOT / "data"))
    ap.add_argument("--hub-url", default="")
    args = ap.parse_args()
    data = Path(args.data_dir)
    data.mkdir(parents=True, exist_ok=True)
    want = {x.strip() for x in args.only.split(",") if x.strip()}
    procs = []
    if "composer" in want:
        procs.append(subprocess.Popen([sys.executable, str(ROOT / "composer" / "server.py"), "--host", args.host, "--port", "8101", "--db", str(data / "composer.db"), "--hub-url", args.hub_url]))
    if "dispatch" in want:
        procs.append(subprocess.Popen([sys.executable, str(ROOT / "dispatch" / "server.py"), "--host", args.host, "--port", "8102", "--db", str(data / "dispatch.db"), "--hub-url", args.hub_url]))
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        for p in procs:
            p.terminate()


if __name__ == "__main__":
    main()
