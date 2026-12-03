#!/usr/bin/env python3
"""Index curated research-table entries and their public-source retrieval records."""

import json
import re
import urllib.parse
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RESEARCH = ROOT / "docs/research"


def canonical(url):
    parsed = urllib.parse.urlsplit(url)
    host = parsed.netloc.lower().removeprefix("www.")
    path = urllib.parse.unquote(parsed.path).rstrip("/")
    if host in {"arxiv.org", "export.arxiv.org"} and path.startswith(("/abs/", "/html/", "/pdf/")):
        path = "/abs/" + re.sub(r"v\d+$", "", path.split("/", 2)[2].removesuffix(".pdf"))
        host = "arxiv.org"
    if host == "doi.org":
        path = path.lower()
    if host in {"github.com", "raw.githubusercontent.com"}:
        path = path.lower()
        if host == "raw.githubusercontent.com":
            parts = path.strip("/").split("/")
            if len(parts) >= 4:
                path = "/" + "/".join(parts[:2]) + "/blob/" + "/".join(parts[2:])
                host = "github.com"
    return host + path


def collect_records():
    index = {}
    records = []
    for file in sorted((RESEARCH / "data").glob("*.jsonl")):
        for line_number, line in enumerate(file.read_text().splitlines(), 1):
            data = json.loads(line)
            record = {
                "ref": f"data/{file.name}:{line_number}",
                "url": data["url"],
                "final_url": data.get("final_url"),
                "http_status": data.get("http_status"),
                "error": data.get("error"),
                "retrieved_at_utc": data.get("retrieved_at_utc"),
                "body_sha256": data.get("body_sha256"),
            }
            records.append(record)
            keys = [data["url"], data.get("final_url")]
            if isinstance(data.get("excerpt"), list):
                for item in data["excerpt"]:
                    if isinstance(item, dict):
                        keys.extend([item.get("id"), item.get("URL")])
                        if item.get("DOI"):
                            keys.append("https://doi.org/" + item["DOI"])
            for url in keys:
                if url:
                    index.setdefault(canonical(url), []).append(record["ref"])
    return index, records


def main():
    index, records = collect_records()
    entries = []
    category = None
    for line in (RESEARCH / "related-work.md").read_text().splitlines():
        if line.startswith("## "):
            category = line[3:]
        match = re.match(r"\| ([A-Z]\d{2}) — (.*?) \|", line)
        if not match:
            continue
        entry_id, title_cell = match.groups()
        links = re.findall(r"\[([^\]]+)\]\((https?://(?:[^()\s]|\([^()\s]*\))+)\)", line)
        flags = re.search(r"（([PHRCL](?:/[PHRCL])*)）", title_cell)
        entries.append({
            "id": entry_id,
            "category": category,
            "label_markdown": title_cell,
            "review_flags": flags.group(1).split("/") if flags else [],
            "links": [{"label": label, "url": url,
                       "retrieval_refs": sorted(set(index.get(canonical(url), [])))} for label, url in links],
        })
    if len({entry["id"] for entry in entries}) != len(entries):
        raise ValueError("Duplicate curated source IDs")
    payload = {
        "schema_version": "0.1",
        "review_cutoff": "2026-12-02",
        "scope": "Curated research map, not an exhaustive systematic review or independent reproduction",
        "review_flag_legend": {
            "P": "paper abstract or bibliographic metadata checked",
            "H": "relevant sections of paper HTML read",
            "R": "official documentation or repository README checked",
            "C": "selected code or schema inspected; not a code audit",
            "L": "license file checked; not a transitive legal review",
        },
        "curated_entry_count": len(entries),
        "entries": entries,
        "retrieval_records": records,
        "repository_snapshot_file": "data/repository_heads.json",
        "notes": [
            "Retrieval refs establish access to sources or metadata, not the truth of their scientific claims.",
            "Some retrieved URLs were irrelevant, failed, or redirected to unrelated content; exclusion notes are in related-work.md.",
            "A retrieval ref may be an API metadata response rather than access to a full paper; review flags state the actual reading depth.",
        ],
    }
    (RESEARCH / "catalog.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    summary = {
        "curated_entries": len(entries),
        "curated_unique_urls": len({url["url"] for entry in entries for url in entry["links"]}),
        "retrieval_attempts": len(records),
        "http_200": sum(record.get("http_status") == 200 for record in records),
        "without_retained_retrieval_ref": [link["url"] for entry in entries for link in entry["links"] if not link["retrieval_refs"]],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
