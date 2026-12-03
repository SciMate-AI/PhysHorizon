#!/usr/bin/env python3
"""Rebuild exact microscopic/macroscopic horizon comparisons."""
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"src"))
from physhorizon.coarse_graining import build_projection


def examples():
    return {
        "quadratic.bundle.json":build_projection(["1","3"],["-1","1"],["2","-2"],["1","2","3"]),
        "affine.bundle.json":build_projection(["1","3"],["-1","1"],["2","-2"],["1","2","0"]),
        "cold.bundle.json":build_projection(["1","1"],["0","0"],["2","2"],["0","0","3"]),
    }


if __name__=="__main__":
    for name,bundle in examples().items():
        Path(__file__).with_name(name).write_text(json.dumps(bundle.to_dict(),ensure_ascii=False,indent=2)+"\n")
        print(name,bundle.semantic_digest)
