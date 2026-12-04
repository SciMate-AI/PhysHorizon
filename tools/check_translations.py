#!/usr/bin/env python3
"""Check bilingual source parity and generated page-specific language links."""
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import unquote, urljoin, urlsplit

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "site_docs"
SITE = ROOT / "site"
SITE_PATH = "/PhysHorizon/"
REPOSITORY = "https://github.com/SciMate-AI/PhysHorizon"


def code_blocks(path):
    return re.findall(r"^```([^\n]*)\n(.*?)^```[ \t]*$", path.read_text(), re.M | re.S)


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.links = []
        self.lang = None
        self.alternates = {}
        self.text = []
        self.feed(path.read_text())

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "html":
            self.lang = attrs.get("lang")
        if tag == "a" and "href" in attrs:
            self.links.append(attrs)
        if tag == "link" and attrs.get("rel") == "alternate":
            self.alternates[attrs.get("hreflang")] = attrs.get("href")

    def handle_data(self, data):
        self.text.append(data)


def page_url(relative):
    return "" if relative.as_posix() == "index.md" else relative.with_suffix("").as_posix() + "/"


def check():
    english = sorted(path for path in DOCS.rglob("*.md") if not path.name.endswith(".zh.md"))
    chinese = {path.relative_to(DOCS).as_posix() for path in DOCS.rglob("*.zh.md")}
    expected = {path.relative_to(DOCS).with_suffix(".zh.md").as_posix() for path in english}
    if chinese != expected:
        raise AssertionError(dict(missing=sorted(expected - chinese), extra=sorted(chinese - expected)))
    config = (ROOT / "mkdocs.yml").read_text()
    assert "repo_name: SciMate-AI/PhysHorizon" in config
    assert "repo_url: " + REPOSITORY in config
    pages = 0
    for source in english:
        translation = source.with_suffix(".zh.md")
        assert re.search(r"[\u3400-\u9fff]", translation.read_text()), translation
        assert code_blocks(source) == code_blocks(translation), "Code blocks differ: " + str(source)
        relative = source.relative_to(DOCS)
        route = page_url(relative)
        routes = {"en": SITE_PATH + route, "zh": SITE_PATH + "zh/" + route}
        for language, prefix in (("en", ""), ("zh", "zh/")):
            output = SITE / prefix / route / "index.html"
            page = Page(output)
            page_address = "https://scimate-ai.github.io" + routes[language]
            assert page.lang == language, output
            assert "SciMate-AI/PhysHorizon" in "".join(page.text), output
            assert "scimate-ai/PhysHorizon" not in "".join(page.text), output
            if language == "zh":
                assert "开始使用" in "".join(page.text) and "贡献方向" in "".join(page.text), output
            assert any(link.get("href") == REPOSITORY for link in page.links), output
            if relative.as_posix() in ("tutorials/micro-macro.md", "tutorials/free-fall.md"):
                html=output.read_text()
                assert 'class="arithmatex"' in html, (output, "Missing math markup")
                assert "mathjax@3.2.2/es5/tex-mml-chtml.js" in html, (output, "Missing formula renderer")
            for locale, target in routes.items():
                assert any(link.get("hreflang") == locale and
                           urlsplit(urljoin(page_address, link["href"])).path == target
                           for link in page.links), (output, locale, target)
                assert urlsplit(urljoin(page_address, page.alternates[locale])).path == target, (output, locale)
            for link in page.links:
                href = urlsplit(link["href"])
                if href.scheme or href.netloc or not href.path:
                    continue
                if href.path.startswith(SITE_PATH):
                    target = SITE / unquote(href.path[len(SITE_PATH):])
                elif href.path.startswith("/"):
                    raise AssertionError((output, "Link leaves project path", href.path))
                else:
                    target = output.parent / unquote(href.path)
                assert target.exists(), (output, link["href"])
            pages += 1
    for original, translated in (("README.md", "README.zh-CN.md"),
                                 ("CONTRIBUTING.md", "CONTRIBUTING.zh-CN.md")):
        assert translated in (ROOT / original).read_text(), original
        assert original in (ROOT / translated).read_text(), translated
        assert code_blocks(ROOT / original) == code_blocks(ROOT / translated), original
    actual_motion=re.search(r"^structure Motion .*?^  velocity_derivative : [^\n]*\n",
                            (ROOT/"lean/PhysHorizon/Kinematics.lean").read_text(), re.M|re.S)
    actual_law=re.search(r"^def SecondLaw .*?^  ∀ t i, m\*q.acceleration t i = force t i\n",
                         (ROOT/"lean/PhysHorizon/Newton.lean").read_text(), re.M|re.S)
    assert actual_motion is not None and actual_law is not None
    actual_excerpt=actual_motion.group(0)+"\n"+actual_law.group(0)
    for suffix in (".md", ".zh.md"):
        law_blocks=[body for language,body in code_blocks(DOCS/("tutorials/reading-the-code"+suffix)) if language=="lean"]
        assert law_blocks==[actual_excerpt], "Law excerpt differs from actual source"
    search = json.loads((SITE / "search/search_index.json").read_text())
    assert {"en", "zh"}.issubset(search["config"]["lang"]), search["config"]
    assert any(doc["title"].replace("\u200b", "") == "复用与缺失前提" for doc in search["docs"])
    assert any(doc["title"] == "Reuse and missing premises" for doc in search["docs"])
    assert any("\u200b" in doc.get("text", "") for doc in search["docs"] if doc["location"].startswith("zh/"))
    print(json.dumps(dict(result="bilingual_documentation_passed", source_pairs=len(english),
                         generated_pages=pages, readme_pairs=2, languages=["en", "zh"],
                         repository_label="SciMate-AI/PhysHorizon"), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    check()
