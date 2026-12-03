#!/usr/bin/env python3
"""Check selected-page provenance without distributing local textbook assets.

A source digest binds a file. Semantic review records and mathematical proofs
remain independent; neither is inferred from the existence of this manifest.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from physhorizon.canonical import digest
from physhorizon.theory_catalog import CATALOGS

MANIFEST = ROOT / "docs/textbooks/local-mechanics.sources.json"
COVERAGE = ROOT / "docs/textbooks/mechanics.coverage.json"


def check_sources(root=ROOT, require_files=False):
    root = Path(root)
    manifest = json.loads((root / MANIFEST.relative_to(ROOT)).read_text())
    body = {k: v for k, v in manifest.items() if k != "manifest_digest"}
    if manifest["schema_version"] != "0.1" or digest(body) != manifest["manifest_digest"]:
        raise ValueError("Textbook manifest integrity/version mismatch")
    books, pages, checked = {}, {}, []
    for book in manifest["books"]:
        key = book["id"]
        if key in books or book["role"] not in ("primary", "crosscheck"):
            raise ValueError("Duplicate textbook or invalid source role")
        books[key] = book
        path = root / book["local_path"]
        if not path.resolve().is_relative_to((root / "books").resolve()):
            raise ValueError("Textbook location must stay under the local books directory")
        if not path.is_file():
            if require_files:
                raise ValueError("Missing local textbook: " + book["local_path"])
            checked.append(dict(id=key, file_status="not_present", digest_checked=False))
            continue
        h = sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                h.update(chunk)
        actual = "sha256:" + h.hexdigest()
        if actual != book["file_digest"] or path.stat().st_size != book["byte_count"]:
            raise ValueError("Local textbook differs from the reviewed edition: " + key)
        checked.append(dict(id=key, file_status="present", digest_checked=True, file_digest=actual))
    for page in manifest["reviewed_pages"]:
        key = page["id"]
        book = books.get(page["book_id"])
        if (key in pages or book is None or type(page["pdf_page"]) is not int or
                not 1 <= page["pdf_page"] <= book["pdf_page_count"] or
                page["review_status"] != "original_scan_visually_checked" or
                not page["selected_content"]):
            raise ValueError("Invalid source page/review record: " + key)
        pages[key] = page
    mapping_ids = set()
    for mapping in manifest["mappings"]:
        if mapping["id"] in mapping_ids:
            raise ValueError("Duplicate textbook mapping")
        mapping_ids.add(mapping["id"])
        catalog = mapping["catalog_id"]
        if catalog not in CATALOGS or not mapping["theorem_ids"] or any(
                name not in CATALOGS[catalog][0] for name in mapping["theorem_ids"]):
            raise ValueError("Source mapping references an uninstalled theorem")
        statements = {name: digest({"expected_type": CATALOGS[catalog][0][name][0]})
                      for name in mapping["theorem_ids"]}
        if mapping["theorem_statement_digests"] != statements:
            raise ValueError("Reviewed textbook mapping binds different theorem types")
        refs = mapping["primary_page_ids"] + mapping["crosscheck_page_ids"]
        if not refs or any(key not in pages for key in refs):
            raise ValueError("Source mapping must cite actually reviewed pages")
        for field, role in (("primary_page_ids", "primary"), ("crosscheck_page_ids", "crosscheck")):
            if any(books[pages[key]["book_id"]]["role"] != role for key in mapping[field]):
                raise ValueError("Textbook primary/crosscheck role mismatch")
        if mapping["semantic_review"] != "selected_content_and_formal_scope_compared":
            raise ValueError("Missing independent semantic review")
    seen_sources = set()
    for source in manifest["formalization_sources"]:
        if source["path"] in seen_sources:
            raise ValueError("Duplicate formalization source")
        seen_sources.add(source["path"])
        path = root / source["path"]
        if not path.resolve().is_relative_to((root / "lean" / "PhysHorizon").resolve()):
            raise ValueError("Formalization source must be a project declaration module")
        if "sha256:" + sha256(path.read_bytes()).hexdigest() != source["source_digest"]:
            raise ValueError("Formal definitions changed since the source review: " + source["path"])
    return dict(manifest_digest=manifest["manifest_digest"], books=checked,
                reviewed_page_count=len(pages), mapping_count=len(manifest["mappings"]),
                scope="Selected source pages and installed declaration references; file checks and human/visual semantic reviews are not Lean proofs")


def check_coverage(root=ROOT, ledger=None, manifest=None, registry=None):
    """Check the full TOC and actually replay every reviewed closed section.

    Source completeness remains an independent review assertion, while each
    mathematical obligation is rechecked by the current installed backend.
    """
    from build_mechanics_coverage import build_coverage
    from textbook_inventory import EVIDENCE, read_inventory, replay_evidence
    root = Path(root)
    if manifest is None:
        manifest = json.loads((root / MANIFEST.relative_to(ROOT)).read_text())
    if ledger is None:
        ledger = json.loads((root / COVERAGE.relative_to(ROOT)).read_text())
    body = {k:v for k,v in ledger.items() if k != "coverage_digest"}
    if ledger.get("schema_version") != "0.2" or digest(body) != ledger.get("coverage_digest"):
        raise ValueError("Textbook coverage integrity/version mismatch")
    if ledger.get("source_manifest_digest") != manifest["manifest_digest"]:
        raise ValueError("Coverage binds an outdated source review")
    inventory=read_inventory(root,manifest)
    evidence=json.loads((root/EVIDENCE).read_text())
    if (ledger.get("inventory_digest") != inventory["inventory_digest"] or
            ledger.get("evidence_digest") != evidence["evidence_digest"]):
        raise ValueError("Coverage binds a different section inventory/evidence")
    closed={s["entry_id"]:s for s in inventory["sections"]}
    sources = {b["id"]:b for b in manifest["books"]}
    if [b["book_id"] for b in ledger["books"]] != list(sources):
        raise ValueError("Textbook coverage must include every bound book exactly once")
    toc = {}
    counts = {"indexed":0,"partial":0,"formalized":0}
    for book in ledger["books"]:
        source = sources[book["book_id"]]
        if (book["source_file_digest"] != source["file_digest"] or
                book["toc_entry_count"] != source["toc_entry_count"] or
                len(book["entries"]) != source["toc_entry_count"] or
                book["toc_digest"] != source["toc_digest"]):
            raise ValueError("Book edition or complete TOC differs from source index")
        raw = []
        for entry in book["entries"]:
            if (type(entry["pdf_page"]) is not int or
                    not 1 <= entry["pdf_page"] <= source["pdf_page_count"] or
                    type(entry["level"]) is not int or entry["level"] < 1):
                raise ValueError("Invalid textbook bookmark location")
            status = entry["formalization_status"]
            if entry["id"] in closed:
                if (status != "formalized" or entry["obligation_inventory_status"] != "closed" or
                        entry["obligations"] != closed[entry["id"]]["obligations"]):
                    raise ValueError("Closed section differs from its independently reviewed obligation inventory")
            elif status not in ("indexed","partial") or entry["obligation_inventory_status"] != "open" or entry["obligations"]:
                raise ValueError("No reviewed closed whole-section inventory is installed; cannot promote coverage to formalized")
            counts[status] += 1
            raw.append({k:entry[k] for k in ("level","title","pdf_page")})
        if digest(raw) != source["toc_digest"]:
            raise ValueError("Textbook bookmarks omitted, reordered or changed")
        toc[book["book_id"]] = dict(filename=Path(source["local_path"]).name,
            page_count=source["pdf_page_count"],toc=raw)
    if build_coverage(toc,manifest,inventory,evidence) != ledger:
        raise ValueError("Coverage hierarchy, source reviews or installed topic mappings differ from the deterministic ledger")
    stored_toc = json.loads((root / "docs/textbooks/mechanics.toc.json").read_text())
    if build_coverage(stored_toc,manifest,inventory,evidence) != ledger:
        raise ValueError("Versioned full-book index differs from the bound coverage ledger")
    proof_replay=replay_evidence(inventory,evidence,registry)
    return dict(coverage_digest=ledger["coverage_digest"],source_manifest_digest=manifest["manifest_digest"],
        book_count=len(sources),toc_entry_count=sum(counts.values()),status_counts=counts,
        closed_section_evidence=proof_replay,
        full_textbook_formalization_complete=all(e["formalization_status"]=="formalized" for b in ledger["books"] for e in b["entries"]),
        scope="Full bound TOC; independently reviewed closed sections actually replayed, no upward or whole-book completion inferred")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-files", action="store_true")
    args = parser.parse_args()
    print(json.dumps(dict(sources=check_sources(require_files=args.require_files),
                         coverage=check_coverage()), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
