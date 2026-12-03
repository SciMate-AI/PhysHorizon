#!/usr/bin/env python3
"""Execute and save proofs for independently reviewed closed section inventories."""
import json
from pathlib import Path
from check_textbooks import check_sources
from textbook_inventory import ROOT, INVENTORY, EVIDENCE, make_evidence, read_inventory


def main():
    check_sources(require_files=True)
    manifest = json.loads((ROOT / "docs/textbooks/local-mechanics.sources.json").read_text())
    inventory = read_inventory(ROOT, manifest)
    evidence = make_evidence(inventory)
    (ROOT / EVIDENCE).write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+"\n")
    print("Certified",len(evidence["sections"]),"reviewed sections:",evidence["evidence_digest"])


if __name__ == "__main__":
    main()
