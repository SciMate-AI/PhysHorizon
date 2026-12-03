#!/usr/bin/env python3
"""Replay local Lean declaration modules in separate checker processes.

Lean 4.36.0's prefix-wide checker can crash while importing sibling modules in
parallel on this macOS installation. Each declaration module succeeds separately.
The umbrella PhysHorizon.lean contains only imports; lake builds it normally.
"""

from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from physhorizon.lean_backend import LeanBackend


def main():
    backend = LeanBackend()
    status = backend.status()
    if not status["available"]:
        raise SystemExit("Lean backend unavailable: " + status["reason"])
    modules = sorted((backend.project / "PhysHorizon").glob("*.lean"))
    if not modules:
        raise SystemExit("No declaration modules found")
    for path in modules:
        module = "PhysHorizon." + path.stem
        print("Rechecking " + module, flush=True)
        subprocess.run([str(backend.lake), "env", "leanchecker", "-v", module],
                       cwd=backend.project, check=True)
    print(f"Replayed {len(modules)} local declaration modules successfully.", flush=True)


if __name__ == "__main__":
    main()
