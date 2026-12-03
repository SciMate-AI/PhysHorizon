#!/usr/bin/env python3
"""Build and inspect the nine-page Chinese project brief with Tectonic."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]


def inspect_pdf(path, preview_dir):
    try:
        import fitz
    except ImportError as exc:
        raise SystemExit("Install docs/brief/zh/requirements.txt in your documentation environment") from exc
    document=fitz.open(path)
    assert document.page_count==9, f"Expected exactly 9 pages, got {document.page_count}"
    preview_dir.mkdir(parents=True,exist_ok=True)
    fonts={}
    text_counts=[]
    for index,page in enumerate(document):
        text=page.get_text()
        assert "\ufffd" not in text, f"Replacement glyph on page {index+1}"
        assert len(text.strip())>180, f"Unexpectedly empty page {index+1}"
        text_counts.append(len(text.strip()))
        for font in page.get_fonts(full=True):
            xref,_,kind,name,*_=font
            if xref in fonts:continue
            _,_,_,data=document.extract_font(xref)
            assert kind=="Type3" or data, "Unembedded font: "+name
            fonts[xref]=name
        for block in page.get_text("dict")["blocks"]:
            if "lines" not in block:continue
            x0,y0,x1,y1=block["bbox"]
            assert 12<=x0 and x1<=page.rect.width-12 and 6<=y0 and y1<=page.rect.height-6, (index+1,block["bbox"])
        page.get_pixmap(matrix=fitz.Matrix(1.25,1.25)).save(preview_dir/f"page-{index+1:02d}.png")
    overview=fitz.open()
    sheet=overview.new_page(width=595*3,height=842*3)
    for index in range(9):
        column,row=index%3,index//3
        sheet.show_pdf_page(fitz.Rect(column*595,row*842,(column+1)*595,(row+1)*842),document,index)
    sheet.get_pixmap(matrix=fitz.Matrix(.5,.5)).save(preview_dir/"overview.png")
    return dict(pages=document.page_count,embedded_fonts=len(fonts),text_characters_per_page=text_counts)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument("--require-lean",action="store_true",help="Require actual backend checks in a fresh example run")
    mode.add_argument("--reuse-results",action="store_true",help="Typeset archived checked data; does not re-run formal checks")
    args=parser.parse_args()
    tectonic=shutil.which("tectonic")
    if not tectonic:raise SystemExit("Tectonic is required; install it before building")
    if not shutil.which("pygmentize"):raise SystemExit("Pygments is required; install docs/brief/zh/requirements.txt")
    cache=ROOT/".physhorizon/project-brief"
    cache.mkdir(parents=True,exist_ok=True)
    if args.reuse_results:
        results=HERE/"generated/data.json"
    else:
        results=cache/"results.json"
        command=[sys.executable,str(ROOT/"tools/run_showcases.py"),"--closure-counterexample","--output",str(results)]
        if args.require_lean:command.append("--require-lean")
        subprocess.run(command,cwd=ROOT,check=True)
    generator=[sys.executable,str(HERE/"generate.py"),"--results",str(results)]
    subprocess.run(generator,cwd=ROOT,check=True)
    subprocess.run(generator+["--check","--self-test"],cwd=ROOT,check=True)
    for source in (HERE/"parts").glob("*.tex"):
        assert not re.search(r"(?<![\w])\d+\.\d+",source.read_text()), "Use generated macros for decimals: "+str(source)
    work=Path(tempfile.mkdtemp(prefix="typeset-",dir=cache))
    shutil.copyfile(HERE/"main.tex",work/"main.tex")
    for folder in ("parts","generated"):
        shutil.copytree(HERE/folder,work/folder)
    log_path=cache/"tectonic.log"
    with log_path.open("w") as log:
        result=subprocess.run([tectonic,"-X","compile","main.tex","--keep-logs","-Z","shell-escape-cwd="+str(work)],
                              cwd=work,stdout=log,stderr=subprocess.STDOUT)
    if result.returncode:
        print(log_path.read_text()[-9000:])
        raise SystemExit(result.returncode)
    log=(work/"main.log").read_text(errors="replace")
    bad=re.findall(r"(?:Overfull \\[hv]box|Missing character:|LaTeX Warning: (?:Reference|There were undefined)).*",log)
    if bad:
        print("\n".join(bad))
        raise SystemExit("Typesetting quality checks failed; inspect "+str(work/"main.log"))
    pdf=work/"main.pdf"
    checks=inspect_pdf(pdf,cache/"previews")
    destination=ROOT/"site_docs/assets/PhysHorizon-zh.pdf"
    destination.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(pdf,destination)
    checks.update(pdf_sha256=hashlib.sha256(destination.read_bytes()).hexdigest(),
                  size_bytes=destination.stat().st_size,
                  execution_scope="archived data typesetting only" if args.reuse_results else "fresh example checks and typesetting")
    (cache/"validation.json").write_text(json.dumps(checks,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(checks,ensure_ascii=False,indent=2))
    print("Built",destination)
    print("Render previews:",cache/"previews")


if __name__=="__main__":main()
