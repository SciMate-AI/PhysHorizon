#!/usr/bin/env python3
"""Rebuild the hash-bound input and locally authored submission envelope."""
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("contest_local_plugin", HERE / "local_plugin.py")
local_plugin = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(local_plugin)
build = local_plugin.build_bundle


if __name__ == "__main__":
    bundle = build()
    (HERE / "bundle.json").write_text(json.dumps(bundle.to_dict(), ensure_ascii=False, indent=2) + "\n")
    print(bundle.semantic_digest)
