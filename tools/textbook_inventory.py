"""Reviewed section inventories and actual installed-theorem evidence replay.

Source completeness is an explicit review assertion. Mathematical discharge
requires reconstructing the installed bundles and reexecuting every proof;
an assessment, status or digest supplied by a JSON file is never trusted.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from physhorizon.canonical import digest, loads, require_fields
from physhorizon.engine import default_registry, evaluate, replay
from physhorizon.theory_catalog import CATALOGS, build_catalog

INVENTORY = "docs/textbooks/mechanics.inventory.json"
EVIDENCE = "docs/textbooks/mechanics.evidence.json"


def _sealed(value, field, label):
    if not isinstance(value, dict) or value.get("schema_version") != "0.1":
        raise ValueError(label + " version/shape mismatch")
    if digest({k:v for k,v in value.items() if k != field}) != value.get(field):
        raise ValueError(label + " integrity mismatch")


def read_inventory(root, manifest):
    inventory = loads((Path(root) / INVENTORY).read_text())
    validate_inventory(inventory, manifest)
    return inventory


def validate_inventory(inventory, manifest):
    _sealed(inventory, "inventory_digest", "Textbook inventory")
    require_fields(inventory, ("schema_version", "source_manifest_digest", "review_policy", "sections", "inventory_digest"))
    if inventory["source_manifest_digest"] != manifest["manifest_digest"]:
        raise ValueError("Inventory binds an outdated source review")
    if not inventory["review_policy"] or type(inventory["sections"]) is not list:
        raise ValueError("Missing source completeness review policy")
    books = {b["id"]:b for b in manifest["books"]}
    pages = {p["id"]:p for p in manifest["reviewed_pages"]}
    mappings = {m["id"]:m for m in manifest["mappings"]}
    entries = set()
    for section in inventory["sections"]:
        require_fields(section, ("entry_id", "book_id", "title", "source_file_digest", "source_bounds",
            "inventory_status", "review", "content_items", "obligations"))
        book = books.get(section["book_id"])
        if (section["entry_id"] in entries or book is None or
                section["source_file_digest"] != book["file_digest"] or
                section["inventory_status"] != "closed"):
            raise ValueError("Invalid or duplicate closed section inventory")
        entries.add(section["entry_id"])
        bounds = section["source_bounds"]
        require_fields(bounds, ("start_page_id", "start_locator", "end_page_id", "end_locator"))
        if (any(p not in pages or pages[p]["book_id"] != book["id"]
                for p in (bounds["start_page_id"],bounds["end_page_id"])) or
                not bounds["start_locator"] or not bounds["end_locator"]):
            raise ValueError("Section bounds must cite independently reviewed pages")
        lo, hi = (pages[bounds[k]]["pdf_page"] for k in ("start_page_id", "end_page_id"))
        reviewed = {p for p,x in pages.items() if x["book_id"] == book["id"] and lo <= x["pdf_page"] <= hi}
        if lo > hi or {pages[p]["pdf_page"] for p in reviewed} != set(range(lo,hi+1)):
            raise ValueError("Every page inside closed section bounds must be reviewed")
        review = section["review"]
        require_fields(review, ("status", "method", "completeness_assertion", "formalization_conventions"))
        if review["status"] != "complete_section_compared" or any(not review[k] for k in review if k != "status"):
            raise ValueError("Missing independent complete-section semantic review")
        obligations = {}
        targets = set()
        for ob in section["obligations"]:
            require_fields(ob, ("id", "catalog_id", "theorem_id", "statement_id", "expected_type_digest", "mapping_id"))
            catalog, name = ob["catalog_id"], ob["theorem_id"]
            if (ob["id"] in obligations or (catalog,name) in targets or catalog not in CATALOGS or
                    name not in CATALOGS[catalog][0]):
                raise ValueError("Duplicate or uninstalled section obligation")
            if (ob["statement_id"] != name + ".universal.v1" or
                    ob["expected_type_digest"] != digest({"expected_type": CATALOGS[catalog][0][name][0]})):
                raise ValueError("Closed inventory binds different quantified theorem types")
            mapping = mappings.get(ob["mapping_id"])
            if mapping is None or mapping["catalog_id"] != catalog or name not in mapping["theorem_ids"]:
                raise ValueError("Section obligation is not backed by a reviewed statement mapping")
            obligations[ob["id"]] = ob
            targets.add((catalog,name))
        items = set(); used = set()
        for item in section["content_items"]:
            require_fields(item, ("id", "kind", "source_page_ids", "source_locator", "formal_scope", "obligation_ids"))
            if (item["id"] in items or item["kind"] not in ("definition", "law", "derivation", "explanatory_claim") or
                    not item["source_page_ids"] or not set(item["source_page_ids"]) <= reviewed or
                    not item["source_locator"] or not item["formal_scope"] or not item["obligation_ids"] or
                    len(set(item["obligation_ids"])) != len(item["obligation_ids"]) or
                    not set(item["obligation_ids"]) <= obligations.keys()):
                raise ValueError("Each reviewed content item needs located, discharged semantic obligations")
            items.add(item["id"]); used.update(item["obligation_ids"])
        if not items or not obligations or used != obligations.keys():
            raise ValueError("Closed section inventory has missing or unused content/obligations")
    return inventory


def obligation_groups(section):
    groups = {}
    for ob in section["obligations"]:
        groups.setdefault(ob["catalog_id"], []).append(ob["theorem_id"])
    return {k: sorted(v) for k,v in sorted(groups.items())}


def make_evidence(inventory, registry=None):
    registry = default_registry() if registry is None else registry
    records = []
    for section in inventory["sections"]:
        groups = []
        for catalog, names in obligation_groups(section).items():
            bundle = build_catalog(catalog, names)
            assessment = evaluate(bundle, registry)
            _require_actual_pass(assessment, names)
            if replay(bundle, assessment, registry)["verdict"] != "pass":
                raise ValueError("Fresh section proof replay failed")
            groups.append(dict(catalog_id=catalog, theorem_ids=names, bundle_digest=bundle.semantic_digest,
                               assessment=assessment))
        records.append(dict(entry_id=section["entry_id"], groups=groups))
    body = dict(schema_version="0.1", inventory_digest=inventory["inventory_digest"], sections=records)
    return dict(body, evidence_digest=digest(body))


def _require_actual_pass(assessment, names):
    certs = assessment["theorem_certificates"]
    if (assessment["overall"]["verdict"] != "pass" or assessment["guarantee"]["verdict"] != "pass" or
            assessment["acceptance"] is not None or len(certs) != len(names) or
            {c["claim"]["id"] for c in certs} != {"claim:"+n for n in names} or
            any(c["result"]["verdict"] != "pass" or
                c["result"]["details"].get("audit",{}).get("kernel_checked") is not True for c in certs)):
        raise ValueError("A section can close only with actual audited Lean proofs for every obligation")


def replay_evidence(inventory, evidence, registry=None):
    _sealed(evidence, "evidence_digest", "Section evidence")
    require_fields(evidence, ("schema_version", "inventory_digest", "sections", "evidence_digest"))
    if evidence["inventory_digest"] != inventory["inventory_digest"]:
        raise ValueError("Section evidence binds another source/statement inventory")
    expected = {s["entry_id"]:s for s in inventory["sections"]}
    records = evidence["sections"]
    if (len(records) != len(expected) or len({r["entry_id"] for r in records}) != len(records) or
            {r["entry_id"] for r in records} != expected.keys()):
        raise ValueError("Section evidence must cover each closed inventory exactly once")
    registry = default_registry() if registry is None else registry
    discharged = 0
    for record in records:
        require_fields(record, ("entry_id", "groups"))
        groups = obligation_groups(expected[record["entry_id"]])
        if (len(record["groups"]) != len(groups) or
                {g["catalog_id"] for g in record["groups"]} != groups.keys()):
            raise ValueError("Missing or duplicate proof group")
        for group in record["groups"]:
            require_fields(group, ("catalog_id", "theorem_ids", "bundle_digest", "assessment"))
            catalog = group["catalog_id"]; names = groups[catalog]
            bundle = build_catalog(catalog,names)
            if group["theorem_ids"] != names or group["bundle_digest"] != bundle.semantic_digest:
                raise ValueError("Section evidence targets different installed claims")
            _require_actual_pass(group["assessment"], names)
            result = replay(bundle, group["assessment"], registry)
            if result["verdict"] != "pass":
                raise ValueError("Section proof evidence is stale or cannot replay: " + str(result))
            discharged += len(names)
    return dict(section_count=len(records), obligation_count=discharged,
                evidence_digest=evidence["evidence_digest"], replay="pass")
