#!/usr/bin/env python3
"""Rebuild admitted mechanics catalogues and exact oscillator instances."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from physhorizon.oscillator import build_oscillator
from physhorizon.theory_catalog import build_catalog


def examples():
    return {
        "central.theorems.bundle.json": build_catalog("mechanics.central_force"),
        "harmonic.theorems.bundle.json": build_catalog("mechanics.harmonic_oscillator"),
        "analytical.theorems.bundle.json": build_catalog("mechanics.analytical_1d"),
        "oscillator.bundle.json": build_oscillator(),
        "planar.bundle.json": build_oscillator(position=("1", "0"), velocity=("0", "2")),
        "fractional.bundle.json": build_oscillator(mass="3/2", stiffness="2/3", frequency="2/3",
            position=("-1/3",), velocity=("5/7",), duration="7/3"),
    }


if __name__ == "__main__":
    for name, bundle in examples().items():
        Path(__file__).with_name(name).write_text(json.dumps(bundle.to_dict(), ensure_ascii=False, indent=2) + "\n")
        print(name, bundle.semantic_digest)
