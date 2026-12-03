#!/usr/bin/env python3
"""Audit reusable resources and explicit modeling roles; no agent or auto-install."""
import importlib.util
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from physhorizon.canonical import digest
from physhorizon.discovery import installed_index,describe_theorems,match_theorem,replay_application
from physhorizon.engine import implementation_digest,evaluate,replay,default_registry
from physhorizon.errors import ValidationError
from physhorizon.lean_backend import LeanBackend
from physhorizon.lean_scalar import HEADER,audit
from physhorizon.provenance import StatementLedger
from physhorizon.theory_catalog import build_catalog


def main():
    backend=LeanBackend()
    if not backend.status()['available']:raise SystemExit(backend.status())
    index=installed_index();snapshot=index.snapshot()
    keys=[r['resource_id'] for r in snapshot['resources'] if r['kind']=='theorem']
    exports=[]
    for start in range(0,len(keys),32):
        export=describe_theorems(index,keys[start:start+32],backend)
        if export['reason']!='checked' or not all(r['kernel_checked'] for r in export['rows']):raise AssertionError(export)
        exports.append(export);print('actual type/kernel export',start+len(export['rows']),'/',len(keys),flush=True)
    complete=(ROOT/'examples/reuse/complete.goal.lean').read_text()
    missing=(ROOT/'examples/reuse/missing-premise.goal.lean').read_text()
    key='core.certified_theorems/scalar_triangle'
    good=match_theorem(index,key,complete,backend=backend)
    fresh=replay_application(index,key,complete,good,backend=LeanBackend())
    incomplete=match_theorem(index,key,missing,backend=backend)
    wrong=match_theorem(index,key,'∀ x : ℝ, x=x',backend=backend)
    if not good.get('complete') or fresh['verdict']!='pass' or incomplete.get('complete') or not incomplete['remaining_obligations'] or wrong['matched']:raise AssertionError((good,fresh,incomplete,wrong))
    physical_key='mechanics.newton_particle/inertial_motion'
    physical_goal,_=index.template(physical_key)
    physical_complete=match_theorem(index,physical_key,physical_goal,backend=backend)
    physical_missing=match_theorem(index,physical_key,physical_goal.replace('(∀ t i, force t i=0) → ',''),backend=backend)
    if not physical_complete['complete'] or physical_missing['complete'] or not physical_missing['remaining_obligations']:raise AssertionError((physical_complete,physical_missing))
    registry=default_registry();bundle=build_catalog('semantics.admissible_observations')
    assessment=evaluate(bundle,registry)
    if assessment['overall']['verdict']!='pass' or replay(bundle,assessment,registry)['verdict']!='pass':raise AssertionError(assessment)
    probes=[]
    for name,statement,proof in [
        ('empty_solution_cannot_certify','¬ PhysHorizon.Behavior.Identifies (fun _ : ℝ => False) id 0','by intro h; obtain ⟨s,hs⟩ := h.nonempty; exact hs'),
        ('two_distinct_outputs_prevent_identification','¬∃ answer : ℝ, PhysHorizon.Behavior.Identifies (fun _ : ℝ => True) id answer','by exact PhysHorizon.Behavior.distinguishable_not_identified 0 1 trivial trivial (by norm_num)'),
        ('two_laws_same_observation',
         'PhysHorizon.Behavior.Identifies (fun s : ℝ × ℝ => ∃ law : Bool, (if law then s.2=1 else s.2=0) ∧ s.1=5) Prod.fst 5',
         'by constructor; exact ⟨(5,0),false,by norm_num,rfl⟩; rintro s ⟨l,_,h⟩; exact h'),
        ('two_laws_different_prediction',
         '¬ ∃ answer : ℝ, PhysHorizon.Behavior.Identifies (fun s : ℝ => ∃ law : Bool, s = if law then 1 else 0) id answer',
         'by apply PhysHorizon.Behavior.distinguishable_not_identified 0 1; exact ⟨false,rfl⟩; exact ⟨true,rfl⟩; norm_num'),
    ]:
        binding=digest(dict(experiment=name));r=backend.check_source(audit(HEADER,statement,proof,binding),binding)
        if r.verdict!='pass':raise AssertionError(r.to_dict())
        probes.append(dict(name=name,result=r.to_dict()))
    spec=importlib.util.spec_from_file_location('reuse_contest',ROOT/'examples/contest_collision/local_plugin.py')
    contest=importlib.util.module_from_spec(spec);spec.loader.exec_module(contest)
    role_ledger=contest.statement_ledger();support=role_ledger.require_supported_inputs('answer')
    rejections=[]
    for role in ('given','observed','model_assumption'):
        payload=role_ledger.to_dict()
        payload['statements'].append(dict(id='leaked',role=role,statement='Solved outgoing state is now declared an input',
            dependencies=['impact_result'],source_ids=['user_problem'] if role!='model_assumption' else [],evidence_ids=[]))
        try:StatementLedger.from_dict(payload)
        except ValidationError as e:rejections.append(dict(role=role,error=e.to_dict()))
        else:raise AssertionError('Accepted leaked solution as '+role)
    body=dict(schema_version='0.1',runtime_digest=implementation_digest(),lean=backend.status(),
        resource_index=snapshot,type_exports=exports,complete_application=good,fresh_application_replay=fresh,
        incomplete_application=incomplete,wrong_goal=wrong,physical_complete_application=physical_complete,physical_missing_premise=physical_missing,behavior_bundle=bundle.to_dict(),behavior_assessment=assessment,
        mathematical_probes=probes,statement_ledger=role_ledger.to_dict(),modeling_support=support,rejections=rejections,
        scope='Explicit library discovery, one-step Lean application, caller-bounded contract routing, and role bookkeeping; no agent')
    report=dict(body,experiment_digest=digest(body))
    (ROOT/'docs/experiments/reuse.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    md='# 理论发现、复用与建模角色实验\n\n实际运行 python3 tools/experiment_reuse.py。\n\n'
    md+=f'- {len(snapshot["resources"])} 项可发现资源，其中 {len(keys)} 个定理逐一完成完整类型、隐式参数、命题前提、结论和公理的实际 Lean 导出与内核检查。\n'
    md+='- 完整前提的单次定理应用及新后端重放通过；缺前提保留明确义务，不生成完成证书；错误目标无法匹配。\n'
    md+='- 六项行为集合通用定理完成实际验收及重放；四项独立Lean实例证明空解不可认证、不同观测不可唯一确定、两种定律可共享观测及两种定律的不同预测阻止唯一确定。\n'
    md+='- 四球来源角色账本保留未知量及三项显式建模条件；三种把解写回题设／观测／建模前提的依赖均被拒绝。账本自身不认证证据。\n\n'
    md+='[完整输入、实际类型及证书](reuse.json)。资源索引和路径候选不等于适用性证明。\n\n实验摘要：'+chr(96)+report['experiment_digest']+chr(96)+'\n'
    (ROOT/'docs/experiments/reuse.md').write_text(md)
    print('Completed reusable-resource audit:',len(keys),'theorems,',len(snapshot['resources']),'resources',flush=True)


if __name__=='__main__':main()
