#!/usr/bin/env python3
"""Compatibility entry point using the reusable IR/plugin/evaluation API."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_bundle import build
from physhorizon.engine import evaluate
from physhorizon.intervals import Interval, decimal_endpoint, sqrt_interval


def sqrt_enclosure(value, digits):
    interval = sqrt_interval(value, digits)
    return interval.lower, interval.upper


def enclosure_payload(lower, upper, unit, digits):
    return Interval(lower, upper).to_dict(unit, digits)


def assess_interval(lower, upper, allowed_lower, allowed_upper):
    return Interval(lower, upper).assess(Interval(allowed_lower, allowed_upper))


def calculate(precision=60):
    return evaluate(build(), precision=precision)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--precision", type=int, default=60)
    args = parser.parse_args()
    if not 20 <= args.precision <= 500:
        parser.error("Use 20 to 500 digits")
    print(json.dumps(calculate(args.precision), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
