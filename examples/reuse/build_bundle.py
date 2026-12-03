"""Rebuild explicit reusable-theory and source-role examples."""
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from physhorizon.theory_catalog import build_catalog


def build():
    return build_catalog("semantics.admissible_observations")


def ledger_payload():
    spec = importlib.util.spec_from_file_location("reuse_contest_ledger",
        ROOT / "examples/contest_collision/local_plugin.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.statement_ledger().to_dict()


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    bundle = build()
    (here / "behavior.bundle.json").write_text(
        json.dumps(bundle.to_dict(), ensure_ascii=False, indent=2) + chr(10))
    (here / "statement-ledger.json").write_text(
        json.dumps(ledger_payload(), ensure_ascii=False, indent=2) + chr(10))
    print(bundle.semantic_digest)
