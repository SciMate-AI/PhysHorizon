"""Build data-only requests for installed electromagnetic theorem catalogs."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from physhorizon.electromagnetism_catalog import CATALOGS
from physhorizon.theory_catalog import build_catalog


def examples():
    return {key.split(".", 1)[1] + ".bundle.json": build_catalog(key) for key in CATALOGS}


if __name__ == "__main__":
    for name, bundle in examples().items():
        Path(__file__).with_name(name).write_text(
            json.dumps(bundle.to_dict(), ensure_ascii=False, indent=2) + "\n")
        print(name, bundle.semantic_digest)
