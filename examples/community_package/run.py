"""Run this example from a checkout, or after pip installation."""
import argparse
import json
from physhorizon import evaluate, replay
from extension import RESOURCE_ID, register


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--without-lean", action="store_true", help="Show pending proof status with independent structure checks")
    args = parser.parse_args()
    index, registry = register(lean=not args.without_lean)
    bundle = index.prepare(RESOURCE_ID,{})
    assessment = evaluate(bundle,registry)
    print(json.dumps(dict(resources=index.search("impulse"),overall=assessment["overall"],
        replay=replay(bundle,assessment,registry)),indent=2))
    if not args.without_lean and assessment["overall"]["verdict"] != "pass":
        raise SystemExit("Formal verification did not pass; run physhorizon doctor")


if __name__ == "__main__":
    main()
