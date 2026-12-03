#!/usr/bin/env python3
"""Actual object/view proofs, moving observers, scope and invalid certificates."""
from fractions import Fraction as F
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from physhorizon.bodies import build_bodies,MechanicalObjectsLink,objects_source
from physhorizon.canonical import digest
from physhorizon.engine import default_registry,evaluate,implementation_digest,replay
from physhorizon.errors import ValidationError
from physhorizon.lean_scalar import HEADER,audit
from physhorizon.migration import revise_bundle
from physhorizon.theory_catalog import CATALOGS,build_catalog


def main():
    registry=default_registry();backend=registry.checkers['lean4.mechanical_objects'].backend
    if not backend.status()['available']:raise SystemExit(backend.status())
    rows=[];rejections=[]
    def run(name,bundle,unknown=False):
        a=evaluate(bundle,registry);certs=a['theorem_certificates']
        if not certs or not all(c['result']['details'].get('audit',{}).get('kernel_checked') for c in certs):
            raise AssertionError((name,a))
        if unknown:
            if (a['overall']['execution_state']!='pending' or a['dimensions']['derivation']['verdict']!='pass'
                or a['dimensions']['law_instantiation']['execution_state']!='pending'
                or a['mechanical_objects']['free_particle'] is not None
                or bundle.get('particle').payload['net_force']!={'kind':'Unknown'}):
                raise AssertionError((name,a))
        elif a['overall']['verdict']!='pass' or a['guarantee']['verdict']!='pass':
            raise AssertionError((name,a['overall']))
        if replay(bundle,a,registry)['verdict']!='pass':raise AssertionError('Replay failed: '+name)
        row=dict(name=name,request_ref=a['request_ref'],bundle_digest=bundle.semantic_digest,
            overall=a['overall'],guarantee=a['guarantee'],acceptance=a['acceptance'],kernel_checked=True,replay='pass',
            assessment_digest=a['assessment_digest'],theorem_certificate_digests=[c['certificate_digest']for c in certs])
        if 'mechanical_objects'in a:row['mechanical_objects']=a['mechanical_objects']
        rows.append(row);print(name+': '+a['overall']['execution_state'],flush=True)
        return a
    for key in ('frames','bodies','analytical_nd','variational_quadratic'):
        run('universal_'+key,build_catalog('mechanics.'+key))
    run('same_entity_rigid_point_free',build_bodies())
    run('accelerated_observer',build_bodies(observer_acceleration=('1/3','0','-2')))
    run('rotating_observer_and_body',build_bodies(observer_spin='2',body_spin='3'))
    run('translated_and_boosted_observer',build_bodies(observer_origin=('2/3','-1','2'),observer_velocity=('1/5','2','0')))
    rotation=(('3/5','-4/5','0'),('4/5','3/5','0'),('0','0','1'))
    run('rational_rotated_accelerated_forced',build_bodies(observer_rotation=rotation,observer_acceleration=('0','2/3','0'),forces=(('earth',('2','-1','0')),)))
    balanced=run('balanced_external_forces_not_free',build_bodies(forces=(('support',('0','0','2')),('earth',('0','0','-2')))))
    assert balanced['mechanical_objects']['free_particle'] is False and balanced['mechanical_objects']['zero_net_external_force'] is True
    run('internal_force_not_external',build_bodies(forces=(('body:A',('3','1','-2')),)))
    run('unknown_inventory_partial_geometry_only',build_bodies(interaction_status='unknown'),True)
    unknown=build_bodies(interaction_status='unknown');cp=unknown.get('context').payload
    cp['candidate_acceleration'][0]['value']='3/7'
    run('unknown_inventory_nonzero_candidate_acceleration',revise_bundle(unknown,{'context':cp})[0],True)
    run('unequal_tetrahedron_exact_inertia',build_bodies(masses=('1','2','3','4'),points=(('0','0','0'),('1','0','0'),('0','1','0'),('0','0','1')),body_spin='1/3'))
    run('single_material_point',build_bodies(masses=('3/2',),points=(('2','1','-1'),)))
    run('singleton_time_domain',build_bodies(observer_spin='1',duration='0'))
    b=build_bodies()
    changes=[
        ('nonorthogonal_observer','observer',lambda p:p['orientation'][0].__setitem__(0,'2')),
        ('missing_orientation','observer',lambda p:p.pop('orientation')),
        ('reflection_not_SO3','observer',lambda p:p['orientation'][0].__setitem__(0,'-1')),
        ('wrong_angular_unit','observer',lambda p:p['angular_rate'].update(unit='Hz')),
        ('wrong_rigid_entity','rigid',lambda p:p.update(entity_id='another')),
        ('wrong_particle_entity','particle',lambda p:p.update(entity_id='another')),
        ('changed_original_sort','scenario',lambda p:p['entities'][0].update(sort='point_particle')),
        ('wrong_system_boundary','system',lambda p:p.update(member_ids=[])),
        ('negative_mass','rigid',lambda p:p['material_points'][0]['mass'].update(value='-1')),
        ('wrong_inertia','rigid',lambda p:p['inertia']['components'][1].__setitem__(1,'0')),
        ('noninjective_configuration','rigid',lambda p:p['material_points'][0].update(reference=p['material_points'][1]['reference'])),
        ('wrong_total_mass','particle',lambda p:p['mass'].update(value='3')),
        ('wrong_net_force','particle',lambda p:p['net_force'][0].update(value='1')),
        ('wrong_candidate_acceleration','context',lambda p:p['candidate_acceleration'][0].update(value='1')),
        ('unbound_source','context',lambda p:p.update(source_refs=[])),
        ('all_observables_projection','projection',lambda p:p.update(observable='all_observables')),
        ('negative_time_domain','domain',lambda p:p['time'].update(upper='-1')),
        ('unknown_as_zero_inventory','interactions',lambda p:p.update(knowledge='assumed_zero')),
    ]
    for name,key,fn in changes:
        p=b.get(key).payload;fn(p)
        try:evaluate(revise_bundle(b,{key:p})[0],registry)
        except ValidationError as error:rejections.append(dict(name=name,error_code=error.code))
        else:raise AssertionError('Accepted invalid semantic input: '+name)
    p=unknown.get('particle').payload;p['net_force']=b.get('particle').payload['net_force']
    try:evaluate(revise_bundle(unknown,{'particle':p})[0],registry)
    except ValidationError as error:rejections.append(dict(name='unknown_force_overwritten_with_zero',error_code=error.code))
    else:raise AssertionError('Unknown force was overwritten')
    def reject(name,source,binding):
        r=backend.check_source(source,binding)
        if r.execution_state!='completed' or r.verdict!='inconclusive' or r.details.get('reason')!='lean_rejected_candidate':
            raise AssertionError((name,r.to_dict()))
        rejections.append(dict(name=name,error_code='lean_rejected_candidate'));print(name+': rejected',flush=True)
    o=MechanicalObjectsLink('experiment').validate(b);o['inertia']=((F(0),)*3,)*3
    reject('kernel_false_inertia',objects_source(o,o['claim'].digest),o['claim'].digest)
    for catalog,key,premise in (
        ('mechanics.frames','local_inertia_position','(∀ t ∈ Set.Icc a b, ∀ i, force t i=0) → '),
        ('mechanics.frames','local_inertia_position','0<m → '),
        ('mechanics.analytical_nd','conservative_energy','PhysHorizon.Analytical.PotentialGradient U g → '),
        ('mechanics.variational_quadratic','hamilton_stationary','(η a=0 ∧ η b=0) → ')):
        statement,proof=CATALOGS[catalog][0][key]
        assert premise in statement
        binding=build_catalog(catalog,[key]).get('claim:'+key).digest
        reject('kernel_missing_'+key+'_'+str(len(premise)),audit(HEADER+'open Matrix\n',statement.replace(premise,''),proof,binding),binding)
    # Rebinding provenance must make the original proof record stale.
    a=evaluate(b,registry);sp=b.get('source').payload;sp['text']+='（来源修订）'
    if replay(revise_bundle(b,{'source':sp})[0],a,registry)['execution_state']!='stale':
        raise AssertionError('Provenance edit reused stale proof')
    body=dict(schema_version='0.1',runtime=dict(implementation_digest=implementation_digest(),capabilities=registry.capabilities()),
        lean=backend.status(),experiments=rows,rejections=rejections,stale_source_replay='stale',
        scope='Actual physical object constructors and exact observable bridges; prescribed spin has no arbitrary torque claim')
    report=dict(body,experiment_digest=digest(body))
    (ROOT/'docs/experiments/objects.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    md=['# 领域对象与主教材实际实验','','由 `python3 tools/experiment_objects.py` 执行真实 Lean 内核检查及重放。', '',
        '| 实验 | 执行状态 | 判定 | 重放 |','|---|---|---|---|']
    for row in rows:
        md.append('| '+row['name']+' | '+row['overall']['execution_state']+' | '+str(row['overall']['verdict'])+' | pass |')
    md+=['',f'{len(rows)} 项实验、{len(rejections)} 项拒绝用例；来源版本变更后旧证据为 stale。未知相互作用的两例保留几何／构造证明通过和动力学 pending；候选加速度可非零，合外力仍为 Unknown。', '',
        '拒绝用例包含错误旋转、实体／系统边界／质量／惯量／单位／投影，以及绕过 Python 的错误惯量和删除动力学、梯度或固定端点前提的候选证明。Lean 拒绝证明记为 completed/inconclusive。', '',
        '梁昆淼与阿诺尔德为主，朗道检查补充；教材仅作可选参考；实验验收不要求 PDF 或出处台账。有限材料刚体、自转运动学、多维 Cartesian 自然系统与二次作用量驻值的范围见 [章节记录](../textbooks/objects-mechanics.md)。', '',
        '[完整记录](objects.json)', '', '实验摘要：`'+report['experiment_digest']+'`','']
    (ROOT/'docs/experiments/objects.md').write_text('\n'.join(md))
    print(f'Completed {len(rows)} experiments and {len(rejections)} rejections.',flush=True)


if __name__=='__main__':main()
