#!/usr/bin/env python3
"""Create the versioned full-book ledger from a locally extracted PDF TOC.

Bookmarks index topics only. Closed sections require independent reviewed
inventories and evidence; this builder alone does not certify those proofs.
"""
import argparse
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from physhorizon.canonical import digest

# These selections name precisely the textbook topics for which the reviewed
# mappings supply some declarations. They never imply full topic coverage.
TOPICS = {
    "liang": {
        "1.2":["inertia_and_moving_frames"], "1.3":["inertia_and_moving_frames"],
        "1.5.1":["body_identity_and_rigidity"], "1.5.2":["body_identity_and_rigidity"],
        "2.3":["linear_constraints"], "2.3.2":["linear_constraints"],
        "3.1":["natural_analytical_mechanics"], "3.2":["natural_analytical_mechanics","noether_general"],
        "3.2.1":["cyclic_coordinate"], "3.2.2":["natural_analytical_mechanics"],
        "3.2.3":["noether_general"],
        "4.2":["kepler_collision_free"], "4.2.2":["kepler_collision_free"],
        "5.1":["coupled_oscillations"], "5.3":["coupled_oscillations"],
        "5.3.1":["coupled_oscillations"], "5.3.2":["normal_coordinates"], "5.3.3":["coupled_oscillations"],
        "5.3.4":["coupled_oscillations"], "5.3.5":["coupled_oscillations"],
        "6.1":["inertia_tensor"], "6.2":["inertia_tensor","euler_rigid_dynamics"],
        "6.2.4":["euler_rigid_dynamics"], "6.4":["euler_rigid_dynamics"],
        "7.1":["natural_analytical_mechanics"], "7.4":["canonical_poisson"],
        "8.1.3":["general_variation"], "8.2":["quadratic_action","general_variation"],
        "9.1":["canonical_poisson","nonlinear_generating_transform"],
        "9.1.2":["nonlinear_generating_transform"], "9.1.3":["nonlinear_generating_transform"],
        "9.2":["hamilton_jacobi_characteristics"], "9.2.1":["hamilton_jacobi_characteristics"],
        "10.1":["nonlinear_certificates"], "10.8":["logistic_map"],
        "11.5":["continuum_kinematics"], "11.5.1":["continuum_kinematics"],
        "11.6.3":["isotropic_elasticity"], "12.1.3":["continuum_kinematics"],
        "12.2.1":["continuum_kinematics"], "12.2.3":["continuity_equation"],
        "13.3.2":["bernoulli_and_sections"], "13.4.2":["bernoulli_and_sections"],
        "13.4.1":["fluid_momentum"], "13.7":["fluid_momentum"],
        "13.7.1":["fluid_momentum"],
    },
    "arnold": {
        "2":["inertia_and_moving_frames"], "10":["body_identity_and_rigidity"],
        "12":["quadratic_action","general_variation"], "13":["natural_analytical_mechanics"],
        "14":["natural_analytical_mechanics"], "15":["natural_analytical_mechanics"],
        "17":["nonlinear_constraints"], "20":["noether_general"],
        "21":["linear_constraints"], "23":["coupled_oscillations"],
        "26":["inertia_and_moving_frames"], "27":["inertia_and_moving_frames"],
        "28":["inertia_tensor"], "29":["euler_rigid_dynamics"],
        "37":["canonical_poisson"], "40":["canonical_poisson"],
        "47":["hamilton_jacobi_characteristics"], "48":["nonlinear_generating_transform"],
    },
    "landau": {
        "2":["quadratic_action","general_variation"], "3":["inertia_and_moving_frames"],
        "5":["natural_analytical_mechanics"], "6":["natural_analytical_mechanics","noether_general"],
        "8":["body_identity_and_rigidity"], "15":["kepler_collision_free"], "23":["coupled_oscillations"],
        "32":["inertia_tensor"], "36":["euler_rigid_dynamics"],
        "39":["inertia_and_moving_frames"], "40":["natural_analytical_mechanics"],
        "42":["canonical_poisson"], "45":["nonlinear_generating_transform"], "47":["hamilton_jacobi_characteristics"],
    },
}


def build_coverage(toc, sources, inventory=None, evidence=None):
    """Pure deterministic construction; no proof or page review is inferred."""
    mappings={x["id"] for x in sources["mappings"]}
    books=[]
    closed = {} if inventory is None else {s["entry_id"]:s for s in inventory["sections"]}
    if bool(inventory) != bool(evidence):
        raise ValueError("Closed section inventories require matching proof evidence")
    if inventory is not None and evidence.get("inventory_digest") != inventory["inventory_digest"]:
        raise ValueError("Section evidence binds a different inventory")
    for source in sources["books"]:
        key=source["id"]; raw=toc[key]
        if raw["page_count"]!=source["pdf_page_count"] or raw["filename"]!=Path(source["local_path"]).name:
            raise ValueError("Source edition and TOC differ")
        if len(raw["toc"]) != source["toc_entry_count"] or digest(raw["toc"]) != source["toc_digest"]:
            raise ValueError("Extracted bookmarks differ from the bound source index")
        entries=[]; stack=[]
        for index, item in enumerate(raw["toc"],1):
            level=item["level"]
            while stack and stack[-1][0]>=level:stack.pop()
            title=item["title"]; identifier=f"{key}:toc:{index:03d}"
            # Preserve raw bookmark text, including its typos, rather than
            # silently asserting it was corrected by inspecting the scan.
            if key=="liang":
                match=re.search(r"(\d{1,2}\.\d+(?:\.\d+)?)",title)
                section=match.group(1) if match else None
            elif key=="arnold":
                match=re.match(r"§(\d+)",title); section=match.group(1) if match else None
            else:
                match=re.match(r"(\d+) ",title); section=match.group(1) if match else None
            selected=TOPICS[key].get(section,[])
            if any(s not in mappings for s in selected):raise ValueError("Mapping not installed: "+str(selected))
            kind="section" if section else "chapter" if "章"in title else "appendix" if title.startswith("附录") else "exercise" if title in ("习题","答案") else "collection" if "部分"in title else "front_or_back_matter"
            entry=dict(id=identifier,parent_id=stack[-1][1] if stack else None,level=level,title=title,
                pdf_page=item["pdf_page"],kind=kind,section_label=section,
                indexing_evidence="pdf_bookmark_extracted",source_review="selected_pages_only" if selected else "not_reviewed_as_complete_topic",
                formalization_status="partial" if selected else "indexed",mapping_ids=selected,
                obligation_inventory_status="open",obligations=[],
                remaining="逐页核对本节定义、定律、推导和例题，建立完整命题清单后逐项形式化；现有映射只覆盖选定范围。")
            if identifier in closed:
                section_inventory=closed[identifier]
                if section_inventory["book_id"] != key or section_inventory["title"] != title:
                    raise ValueError("Closed inventory has a different section identity")
                entry.update(source_review="complete_section_compared", formalization_status="formalized",
                    obligation_inventory_status="closed", obligations=section_inventory["obligations"],
                    inventory_digest=inventory["inventory_digest"], evidence_digest=evidence["evidence_digest"],
                    remaining="本节源范围及全部内容项已复核，逐项真实 Lean 证书须经 check_coverage 重放；不向上推定整章完成。")
            entries.append(entry);stack.append((level,identifier))
        # Parents summarize selected descendants. They do not inherit proof
        # completion, a page-review assertion, or the child's mappings.
        by_id={x["id"]:x for x in entries}
        for entry in reversed(entries):
            if entry["formalization_status"] in ("partial","formalized") and entry["parent_id"]:
                parent=by_id[entry["parent_id"]]
                if parent["formalization_status"] != "formalized":parent["formalization_status"]="partial"
        books.append(dict(book_id=key,role=source["role"],source_file_digest=source["file_digest"],
            pdf_page_count=source["pdf_page_count"],toc_entry_count=len(entries),toc_digest=source["toc_digest"],entries=entries))
    if set(closed) != {e["id"] for b in books for e in b["entries"] if e["formalization_status"]=="formalized"}:
        raise ValueError("Closed inventory targets an entry absent from the full TOC")
    body=dict(schema_version="0.2",revision="0.13.0",source_manifest_digest=sources["manifest_digest"],
        inventory_digest=None if inventory is None else inventory["inventory_digest"],
        evidence_digest=None if evidence is None else evidence["evidence_digest"],
        status_semantics=dict(indexed="仅有书签目录索引",partial="有选定定理映射或子项已有映射，整项仍未完成",
            formalized="完整命题清单已关闭，全部义务绑定精确命题与实际 Lean 检查且原文范围已复核"),
        completion_rule="all content entries must have a closed obligation inventory and individually discharged obligations; counts and hashes cannot discharge them",
        scope="目录索引完整；封闭清单需实际重放；开放条目不算整节完成，整套教材仍未完成",books=books)
    return dict(body,coverage_digest=digest(body))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--toc",default="docs/textbooks/mechanics.toc.json")
    args=parser.parse_args()
    toc=json.loads((ROOT/args.toc).read_text())
    sources=json.loads((ROOT/"docs/textbooks/local-mechanics.sources.json").read_text())
    from textbook_inventory import EVIDENCE, read_inventory, replay_evidence
    inventory=read_inventory(ROOT,sources)
    evidence=json.loads((ROOT/EVIDENCE).read_text())
    replay_evidence(inventory,evidence)
    ledger=build_coverage(toc,sources,inventory,evidence)
    out=ROOT/"docs/textbooks/mechanics.coverage.json"
    out.write_text(json.dumps(ledger,ensure_ascii=False,indent=2)+"\n")
    print(out.relative_to(ROOT),ledger["coverage_digest"],sum(len(b["entries"])for b in ledger["books"]))


if __name__=="__main__":main()
