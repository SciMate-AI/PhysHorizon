#!/usr/bin/env python3
"""Rebuild the first admitted textbook chapter and its model instance."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"src"))
from physhorizon.newton import build_newton
from physhorizon.theory_catalog import build_catalog

if __name__=="__main__":
    for name,b in (("bundle.json",build_newton()),("theorems.bundle.json",build_catalog("mechanics.newton_particle"))):
        Path(__file__).with_name(name).write_text(json.dumps(b.to_dict(),ensure_ascii=False,indent=2)+"\n")
        print(name,b.semantic_digest)
