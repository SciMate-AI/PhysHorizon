#!/usr/bin/env python3
"""Collect public primary-source metadata for the architecture literature review.

No third-party dependencies. HTTP success means retrieved, never independently
validated scientific claims. Raw bodies are kept outside the repository.
"""

import argparse
import concurrent.futures
import hashlib
import html
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/research/data"
RAW = Path("/tmp/physhorizon-research")


def fetch(url):
    started = time.time()
    req = urllib.request.Request(url, headers={"User-Agent": "PhysHorizon literature review (public metadata; research)"})
    try:
        with urllib.request.urlopen(req, timeout=35) as response:
            body = response.read(3_000_000)
            final = response.url
            status = response.status
            content_type = response.headers.get("Content-Type", "")
        RAW.mkdir(parents=True, exist_ok=True)
        digest = hashlib.sha256(url.encode()).hexdigest()
        (RAW / digest).write_bytes(body)
        text = body.decode("utf-8", errors="replace")
        title = re.search(r"<title[^>]*>(.*?)</title>", text, flags=re.S | re.I)
        if "json" in content_type:
            try:
                data = json.loads(text)
                if data.get("message-type") == "work-list":
                    excerpt = [{k: x.get(k) for k in ("title", "DOI", "author", "published", "URL", "abstract")}
                               for x in data["message"]["items"]]
                else:
                    excerpt = data
            except (ValueError, AttributeError):
                excerpt = text[:12000]
        elif "arxiv.org/api" in url:
            ns = {"a": "http://www.w3.org/2005/Atom"}
            root = ET.fromstring(text)
            excerpt = []
            for entry in root.findall("a:entry", ns):
                item = {k: " ".join(entry.findtext("a:" + k, default="", namespaces=ns).split())
                        for k in ("id", "title", "published", "updated", "summary")}
                item["authors"] = [e.findtext("a:name", namespaces=ns) for e in entry.findall("a:author", ns)]
                excerpt.append(item)
        else:
            clean = re.sub(r"<script\b.*?</script>|<style\b.*?</style>", " ", text, flags=re.S | re.I)
            clean = re.sub(r"<[^>]+>", " ", clean)
            excerpt = re.sub(r"\s+", " ", html.unescape(clean)).strip()[:22000]
        return {"url": url, "final_url": final, "http_status": status,
                "title": html.unescape(title.group(1)).strip() if title else None,
                "retrieved_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "content_type": content_type, "body_sha256": hashlib.sha256(body).hexdigest(),
                "excerpt": excerpt, "elapsed_seconds": round(time.time() - started, 2)}
    except Exception as error:
        return {"url": url, "error": str(error),
                "retrieved_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["urls", "arxiv", "crossref"])
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", required=True)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--delay", type=float, default=0,
                        help="Seconds before each request; use one worker for API pacing")
    args = parser.parse_args()
    entries = [line.strip() for line in args.input.read_text().splitlines()
               if line.strip() and not line.startswith("#")]
    if args.mode == "arxiv":
        urls = ["https://export.arxiv.org/api/query?" + urllib.parse.urlencode(
            {"search_query": q, "max_results": 7, "sortBy": "relevance"}) for q in entries]
    elif args.mode == "crossref":
        urls = ["https://api.crossref.org/works?" + urllib.parse.urlencode(
            {"query.bibliographic": q, "rows": 3}) for q in entries]
    else:
        urls = entries
    OUT.mkdir(parents=True, exist_ok=True)
    def paced_fetch(url):
        if args.delay:
            time.sleep(args.delay)
        return fetch(url)
    with (OUT / args.output).open("w") as output:
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
            for query, result in zip(entries, pool.map(paced_fetch, urls)):
                result["query"] = query
                output.write(json.dumps(result, ensure_ascii=False) + "\n")
                output.flush()
                excerpt = result.get("excerpt", "")
                if isinstance(excerpt, list):
                    summary = [{k: x.get(k) for k in ("id", "title", "DOI", "published")} for x in excerpt]
                elif isinstance(excerpt, dict):
                    summary = {k: excerpt.get(k) for k in ("full_name", "description", "archived", "pushed_at", "license", "message")}
                else:
                    summary = str(excerpt)[:200]
                print(json.dumps({"query": query, "status": result.get("http_status", result.get("error")),
                                  "final_url": result.get("final_url"), "summary": summary}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
