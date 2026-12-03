"""JSON CLI; verdicts are separate from process exit status."""

import argparse
import json
import subprocess
from pathlib import Path
import sys

from .canonical import loads
from .engine import check, default_registry, evaluate, inspect, replay
from .errors import ValidationError
from .ir import Bundle


def explain(assessment):
    overall = assessment["overall"]
    lines = [f"scope: {assessment.get('scope_ref')}", f"evidence_profile: {assessment.get('evidence_profile')}",
             f"overall: {overall['execution_state']} / {overall['verdict']}"]
    if "evaluation_mode" in assessment:
        lines.append("evaluation_mode: " + assessment["evaluation_mode"])
        if assessment.get("guarantee"):
            lines.append("guarantee: " + str(assessment["guarantee"]["verdict"]))
        lines.append("acceptance: not_requested" if assessment.get("acceptance") is None else
                     "acceptance: " + str(assessment["acceptance"]["verdict"]))
    for name, result in assessment["dimensions"].items():
        lines.append(f"{name}: {result['execution_state']} / {result['verdict']}")
    for step in assessment.get("steps", []):
        state = step["dimensions"].get("horizon_link", step["dimensions"].get("derivation", {}))
        lines.append(f"step {step['request_ref']['id']}: {state.get('execution_state')} / {state.get('verdict')}")
    if "evidence_closure" in assessment:
        lines.append(f"evidence: {len(assessment['evidence_closure']['certificate_refs'])} certificates in dependency closure")
    for contract in assessment["contracts"]:
        from .intervals import decimal_endpoint, rational
        qualifier = "" if assessment["dimensions"].get("horizon_link", {}).get("verdict") == "pass" else " (given dependency claims)"
        lines.append(f"{contract['observable']}: <= {decimal_endpoint(rational(contract['upper_bound']), 12, upper=True)} {contract['unit']}{qualifier}")
    for contract in assessment.get("probabilistic_contracts", []):
        qualifier = "" if assessment["dimensions"].get("horizon_link", {}).get("verdict") == "pass" else " (given dependency claims)"
        lines.append(f"error <= {contract['error_bound']} {contract['unit']} with failure_probability <= {contract['failure_probability_bound']}{qualifier}")
    lines.append(f"assessment: {assessment['assessment_digest']}")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("inspect", "check", "run"):
        command = commands.add_parser(name)
        command.add_argument("bundle")
        if name == "run":
            command.add_argument("--precision", type=int, default=60)
            command.add_argument("--output")
            command.add_argument("--bundle-output", help="Save the effective request, including explicit policy overrides, for replay")
            selection = command.add_mutually_exclusive_group()
            selection.add_argument("--guarantees", action="store_true", help="Generate guarantees without tolerance acceptance")
            selection.add_argument("--limit", action="append", metavar="OBSERVABLE=EXACT", help="Explicit limits for every observable")
    commands.add_parser("doctor", help="Report package and pinned Lean backend readiness; no downloads")
    command = commands.add_parser("setup-lean", help="Explicitly install and build the pinned verification backend")
    command.add_argument("--build-only", action="store_true")
    command.add_argument("--project", help="Explicit writable verification project")
    commands.add_parser("plugins")
    command = commands.add_parser("resources")
    command.add_argument("query", nargs="?", default="")
    command.add_argument("--kind")
    command.add_argument("--tag", action="append", default=[])
    command.add_argument("--limit", type=int, default=20)
    command.add_argument("--output")
    command = commands.add_parser("prepare")
    command.add_argument("resource_id")
    command.add_argument("arguments_file")
    command.add_argument("--output")
    command = commands.add_parser("describe")
    command.add_argument("resource_ids", nargs="+")
    command.add_argument("--output")
    command = commands.add_parser("ledger")
    command.add_argument("path")
    command.add_argument("statement_id")
    command = commands.add_parser("match-theorem", help="Explicit local developer Lean query; never bundle-supplied code")
    command.add_argument("resource_id")
    command.add_argument("goal_file")
    command.add_argument("--context-file")
    command.add_argument("--output")
    command = commands.add_parser("explain")
    command.add_argument("assessment")
    command = commands.add_parser("replay")
    command.add_argument("bundle")
    command.add_argument("assessment")
    args = parser.parse_args(argv)
    try:
        if args.command == "doctor":
            from .installation import doctor
            result = doctor()
        elif args.command == "setup-lean":
            from .installation import setup_lean
            result = setup_lean(args.project, args.build_only)
        elif args.command in ("resources", "prepare", "describe", "match-theorem"):
            from .discovery import installed_index, describe_theorems, match_theorem
            index = installed_index()
            if args.command == "resources":
                result = index.search(args.query, args.kind, args.tag, args.limit)
            elif args.command == "prepare":
                result = index.prepare(args.resource_id, loads(Path(args.arguments_file).read_text(encoding="utf-8"))).to_dict()
            elif args.command == "describe":
                result = describe_theorems(index, args.resource_ids)
            else:
                context = Path(args.context_file).read_text(encoding="utf-8") if args.context_file else ""
                result = match_theorem(index, args.resource_id, Path(args.goal_file).read_text(encoding="utf-8"), context)
        elif args.command == "ledger":
            from .provenance import StatementLedger
            result = StatementLedger.from_dict(loads(Path(args.path).read_text(encoding="utf-8"))).support(args.statement_id)
        elif args.command == "plugins":
            result = default_registry().capabilities()
        elif args.command == "explain":
            print(explain(loads(Path(args.assessment).read_text(encoding="utf-8"))))
            return 0
        else:
            bundle = Bundle.load(args.bundle)
            if args.command == "inspect":
                result = inspect(bundle)
            elif args.command == "check":
                result = check(bundle)
            elif args.command == "replay":
                result = replay(bundle, loads(Path(args.assessment).read_text(encoding="utf-8")))
            else:
                if args.guarantees or args.limit:
                    from .acceptance import policy
                    from .migration import with_acceptance
                    request = bundle.resolve(bundle.request_ref)
                    plugin = default_registry(lean=False).negotiate(request.payload["plugin_id"])
                    if plugin is None:
                        raise ValidationError("unsupported_policy_override", "No registered plugin for this request")
                    objects = plugin.validate(bundle)
                    observables = request.payload["observables"]
                    old = bundle.get(request.payload["acceptance_ref"]).payload
                    if old["evidence_profile"] == "formal_theorems":
                        if args.limit:
                            raise ValidationError("invalid_limit", "Universal theorem requests do not have numeric tolerances")
                        known = {}
                    else:
                        known = {name: value["unit"] for name, value in old["error_limits"].items()}
                    if "observable" in objects:
                        known["value"] = objects["observable"].payload["output_unit"]
                    if request.dialect in ("physhorizon.poisson1d/0.1", "physhorizon.poisson_residual/0.1", "physhorizon.interval_mesh/0.1", "physhorizon.relu_candidate/0.1"):
                        known.update(value="1", gradient="1")
                    if request.dialect == "physhorizon.finite_probability/0.1":
                        known["failure_probability"] = "1"
                    if request.dialect == "physhorizon.finite_moment_projection/0.1":
                        known.update(acceleration="m/s^2", kinetic_energy="J")
                    known.update({name: unit for name, unit in (("position", "m"), ("impact_time", "s"), ("acceleration", "m/s^2")) if name in observables})
                    if set(observables) - set(known):
                        raise ValidationError("unsupported_policy_override", "This plugin does not expose observable units")
                    limits = None
                    if args.limit:
                        limits = {}
                        for item in args.limit:
                            key, separator, value = item.partition("=")
                            if not separator or key in limits:
                                raise ValidationError("invalid_limit", "Use unique OBSERVABLE=EXACT limits")
                            limits[key] = value
                    if old["evidence_profile"] != "formal_theorems":
                        bundle = with_acceptance(bundle, policy(request.payload["context_ref"], {key: known[key] for key in observables}, limits))
                if args.bundle_output:
                    Path(args.bundle_output).write_text(json.dumps(bundle.to_dict(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                result = evaluate(bundle, precision=args.precision)
        output = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
        if getattr(args, "output", None):
            Path(args.output).write_text(output, encoding="utf-8")
        else:
            print(output, end="")
        return 0
    except (ValidationError, OSError, RuntimeError, subprocess.SubprocessError) as error:
        payload = error.to_dict() if isinstance(error, ValidationError) else {"code": "io_error" if isinstance(error, OSError) else "setup_error", "message": str(error)}
        print(json.dumps({"error": payload}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
