#!/usr/bin/env python3
"""Rebuild physical-object views and independently admitted textbook packages."""
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"src"))
from physhorizon.bodies import build_bodies
from physhorizon.theory_catalog import build_catalog


def examples():
    return {
        "body.bundle.json":build_bodies(),
        "accelerated.bundle.json":build_bodies(observer_acceleration=("1","0","0")),
        "rotating.bundle.json":build_bodies(observer_spin="2",body_spin="3"),
        "balanced.bundle.json":build_bodies(forces=(("support",("0","0","2")),("earth",("0","0","-2")))),
        "unknown.bundle.json":build_bodies(interaction_status="unknown"),
        "tetrahedron.bundle.json":build_bodies(masses=("1","2","3","4"),points=(("0","0","0"),("1","0","0"),("0","1","0"),("0","0","1")),body_spin="1/3"),
        "frames.theorems.bundle.json":build_catalog("mechanics.frames"),
        "bodies.theorems.bundle.json":build_catalog("mechanics.bodies"),
        "analytical.theorems.bundle.json":build_catalog("mechanics.analytical_nd"),
        "variational.theorems.bundle.json":build_catalog("mechanics.variational_quadratic"),
    }


if __name__=="__main__":
    for name,b in examples().items():
        Path(__file__).with_name(name).write_text(json.dumps(b.to_dict(),ensure_ascii=False,indent=2)+"\n")
        print(name,b.semantic_digest)
