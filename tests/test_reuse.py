"""Reusable theory discovery, actual Lean application and provenance isolation."""
from copy import deepcopy
from fractions import Fraction
import itertools
import os
from pathlib import Path
import random
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from physhorizon.canonical import digest
from physhorizon.contracts import ErrorContract
from physhorizon.discovery import (installed_index,ResourceIndex,ResourceDescriptor,
    describe_theorems,match_theorem,replay_application,find_contract_paths)
from physhorizon.errors import ValidationError
from physhorizon.ir import ArtifactRef
from physhorizon.provenance import StatementLedger
from physhorizon.lean_backend import LeanBackend
from physhorizon.lean_scalar import HEADER,audit


def record(key,role,deps=(),sources=(),evidence=()):
    return dict(id=key,role=role,statement='statement '+key,dependencies=list(deps),
        source_ids=list(sources),evidence_ids=list(evidence))


def ledger(rows):
    return dict(schema_version='0.1',context_id='model.one',sources=['source'],statements=rows)


class ProvenanceTests(unittest.TestCase):
    def test_roles_do_not_turn_unknown_laws_into_defaults(self):
        p=ledger([record('input','given',sources=['source']),record('law','unknown'),
            record('result','derived',['input','law'],evidence=['claim'])])
        l=StatementLedger.from_dict(p)
        self.assertEqual(l.support('result')['unresolved'],['law'])
        with self.assertRaises(ValidationError):l.require_supported_inputs('result')
        p['statements'][1]=record('law','model_assumption',['input'])
        r=StatementLedger.from_dict(p).require_supported_inputs('result')
        self.assertEqual(r['conditional_on'],['law'])
        self.assertFalse(r['evidence_checked'])

    def test_candidate_and_derived_answers_cannot_be_input_facts(self):
        for source_role in ('candidate','unknown','model_assumption','derived'):
            parent=record('parent',source_role,evidence=['proof'] if source_role=='derived' else [])
            for input_role in ('given','observed'):
                with self.subTest(source=source_role,input=input_role),self.assertRaises(ValidationError):
                    StatementLedger.from_dict(ledger([parent,record('fact',input_role,['parent'],['source'])]))
        for role in ('candidate','unknown','derived'):
            parent=record('answer',role,evidence=['proof'] if role=='derived' else [])
            with self.assertRaises(ValidationError):
                StatementLedger.from_dict(ledger([parent,record('law','model_assumption',['answer'])]))

    def test_future_observation_is_legal_when_explicitly_sourced(self):
        row=record('final_boundary','observed',sources=['source']);row['phase']='future_boundary'
        l=StatementLedger.from_dict(ledger([row]))
        self.assertEqual(l.support('final_boundary')['unresolved'],[])

    def test_permutation_roundtrip_and_transitive_support_generated(self):
        rng=random.Random(1043)
        for count in range(1,20):
            rows=[record('given','given',sources=['source']),record('law','model_assumption',['given'])]
            for i in range(count):
                rows.append(record('r'+str(i),'derived',['law'] if i==0 else ['r'+str(i-1)],evidence=['c'+str(i)]))
            data=ledger(rows);a=StatementLedger.from_dict(data)
            for _ in range(3):
                shuffled=deepcopy(data);rng.shuffle(shuffled['statements'])
                b=StatementLedger.from_dict(shuffled)
                self.assertEqual(a.digest,b.digest)
                self.assertEqual(StatementLedger.from_dict(b.to_dict()).to_dict(),a.to_dict())
            report=a.support('r'+str(count-1))
            self.assertEqual(report['conditional_on'],['law'])
            self.assertEqual(len(report['dependencies_by_role']['derived']),count)

    def test_cycles_missing_sources_and_self_reported_evidence_rejected(self):
        for rows in ([record('x','model_assumption',['x'])],
                     [record('x','model_assumption',['missing'])],
                     [record('x','given')],
                     [record('x','unknown',evidence=['invented'])],
                     [record('x','derived')]):
            with self.subTest(rows=rows),self.assertRaises(ValidationError):StatementLedger.from_dict(ledger(rows))


class ResourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.index=installed_index()

    def test_installed_theorems_and_all_adapter_kinds_are_discoverable(self):
        rows=self.index.snapshot()['resources']
        from physhorizon.theory_catalog import CATALOGS
        from physhorizon.library import THEOREMS
        self.assertEqual(sum(r['kind']=='theorem' for r in rows),len(THEOREMS)+sum(len(t[0]) for t in CATALOGS.values()))
        self.assertEqual({r['kind'] for r in rows},{'concept','law','theorem','model_builder','horizon_link','computation'})
        r=self.index.search('quadratic closure',kind='theorem')
        self.assertEqual(r[0]['resource_id'],'mechanics.coarse_graining/quadratic_closure')
        self.assertTrue(all(row['evidence']=='not_checked' for row in r))
        self.assertTrue(self.index.search('微宏',kind='horizon_link'))

    def test_roundtrip_immutable_descriptor_and_template_changes_are_pinned(self):
        key='core.certified_theorems/scalar_triangle';r=self.index.get(key);d=r.to_dict()
        self.assertEqual(ResourceDescriptor.from_dict(d).digest,r.digest)
        d['title']='mutated';self.assertNotEqual(d,r.to_dict())
        i=ResourceIndex();i.register(r,self.index.template(key))
        with self.assertRaises(ValidationError):i.register(r)
        with self.assertRaises(ValidationError):ResourceIndex().register(r,('True','True.intro'))

    def test_registration_order_does_not_change_search_or_snapshot(self):
        selected=[self.index.get(r['resource_id']) for r in self.index.search('closure',limit=100)]
        a=ResourceIndex();b=ResourceIndex()
        for r in selected:a.register(r)
        for r in reversed(selected):b.register(r)
        self.assertEqual(a.snapshot(),b.snapshot());self.assertEqual(a.search('closure'),b.search('closure'))
        self.assertEqual(a.search('impossible_query'),[])

    def test_explicit_prepare_builds_only_requested_theorem_or_model(self):
        from physhorizon.engine import check
        for key in ('core.certified_theorems/scalar_triangle','mechanics.coarse_graining/quadratic_closure'):
            b=self.index.prepare(key,{})
            self.assertEqual(check(b)['verdict'],'pass')
            self.assertEqual(len([a for a in b.artifacts if a.kind=='claim']),1)
            with self.assertRaises(ValidationError):self.index.prepare(key,{'assume':'anything'})
        b=self.index.prepare('mechanics.finite_moment_projection/adapter',dict(masses=['1'],positions=['0'],velocities=['0'],field=['0','0','1']))
        self.assertEqual(check(b)['verdict'],'pass')
        with self.assertRaises(ValidationError):self.index.prepare('mechanics.finite_moment_projection/adapter',{})

    def test_query_validation(self):
        for kwargs in ({'limit':False},{'limit':0},{'kind':'agent'},{'tags':[1]}):
            with self.assertRaises(ValidationError):self.index.search(**kwargs)

    def test_route_compatibility_oracle_and_order_independence(self):
        refs={k:ArtifactRef(k,digest(k)) for k in 'ABCD'};context=ArtifactRef('context',digest('ctx'));domain=ArtifactRef('domain',digest('dom'))
        def edge(a,b,e,unit='m'):
            return ErrorContract(refs[a],refs[b],context,domain,'position',unit,'absolute_difference',Fraction(e),contribution_ids=(a+b,))
        edges=[edge('A','B',1),edge('B','D',2),edge('A','C',3),edge('C','D',4),edge('B','C',1,'s')]
        expected={('3',2),('7',2)}
        for permutation in itertools.permutations(edges[:3]):
            result=find_contract_paths(list(permutation)+edges[3:],refs['A'],refs['D'])
            got={(r['composed_contract']['upper_bound'],len(r['step_contract_digests'])) for r in result['paths']}
            self.assertEqual(got,expected)
            self.assertFalse(result['evidence_checked'])
            self.assertTrue(all(r['execution_state']=='pending' for r in result['paths']))
        self.assertEqual(find_contract_paths(edges,refs['D'],refs['A'])['paths'],[])


class ActualReuseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.backend=LeanBackend();cls.index=installed_index()
        if not cls.backend.status()['available']:
            if os.environ.get('PHYSHORIZON_REQUIRE_LEAN')=='1':raise AssertionError(cls.backend.status())
            raise unittest.SkipTest('Actual Lean unavailable')

    def test_elaborated_type_export_has_actual_binders_and_premises(self):
        r=describe_theorems(self.index,['mechanics.coarse_graining/center_flow_bound'],self.backend)
        self.assertEqual(r['reason'],'checked',r)
        row=r['rows'][0]
        self.assertTrue(row['kernel_checked'])
        self.assertTrue(any(b['is_proposition'] and 'variance' in b['type'] and 'budget' in b['type'] for b in row['binders']))
        self.assertIn('gronwallBound',row['conclusion'])

    def test_complete_application_replay_missing_premise_and_wrong_goal(self):
        key='core.certified_theorems/scalar_triangle'
        goal='∀ a b c x y : ℝ, |a-b|≤x → |b-c|≤y → |a-c|≤x+y'
        r=match_theorem(self.index,key,goal,backend=self.backend)
        self.assertTrue(r['complete'],r);self.assertEqual(r['certificate']['verdict'],'pass')
        self.assertEqual(replay_application(self.index,key,goal,r,backend=self.backend)['verdict'],'pass')
        missing='∀ a b c x y : ℝ, |a-b|≤x → |a-c|≤x+y'
        r2=match_theorem(self.index,key,missing,backend=self.backend)
        self.assertTrue(r2['matched'],r2);self.assertFalse(r2['complete'])
        self.assertIn('|b - c| ≤ y',[x['type'] for x in r2['remaining_obligations']])
        self.assertNotIn('certificate',r2)
        self.assertEqual(replay_application(self.index,key,missing,r,backend=self.backend)['execution_state'],'stale')
        wrong=match_theorem(self.index,key,'∀ x : ℝ, x=x',backend=self.backend)
        self.assertFalse(wrong['matched']);self.assertNotIn('certificate',wrong)

    def test_missing_backend_preserves_discovery_without_applicability_claim(self):
        absent=LeanBackend(project=ROOT/'does-not-exist')
        r=match_theorem(self.index,'core.certified_theorems/scalar_triangle','True',backend=absent)
        self.assertEqual(r['execution_state'],'pending');self.assertIsNone(r['matched'])
        self.assertFalse(r['complete']);self.assertNotIn('certificate',r)

    def test_a_caller_axiom_is_not_promoted_to_a_valid_application(self):
        key='core.certified_theorems/scalar_triangle'
        goal='∀ a b c x y : ℝ, |a-b|≤x → |a-c|≤x+y'
        context='axiom inventedPremise : ∀ b c y : ℝ, |b-c|≤y\n'
        result=match_theorem(self.index,key,goal,context_source=context,backend=self.backend)
        self.assertFalse(result['complete'])
        self.assertFalse(result['kernel_checked'])

    def test_physical_law_and_zero_force_are_separate_required_premises(self):
        key='mechanics.newton_particle/inertial_motion'
        goal,_=self.index.template(key)
        complete=match_theorem(self.index,key,goal,backend=self.backend)
        self.assertTrue(complete['complete'],complete)
        missing=goal.replace('(∀ t i, force t i=0) → ','')
        self.assertNotEqual(goal,missing)
        result=match_theorem(self.index,key,missing,backend=self.backend)
        self.assertTrue(result['matched'],result)
        self.assertFalse(result['complete'])
        self.assertTrue(any('force' in row['type'] and '= 0' in row['type'] for row in result['remaining_obligations']))

    def test_behavior_catalog_and_nonunique_hidden_state(self):
        from physhorizon.theory_catalog import build_catalog
        from physhorizon.engine import evaluate,replay,default_registry
        registry=default_registry();b=build_catalog('semantics.admissible_observations')
        a=evaluate(b,registry);self.assertEqual(a['overall']['verdict'],'pass',a)
        self.assertEqual(replay(b,a,registry)['verdict'],'pass')
        source=HEADER+'open PhysHorizon.Behavior\n'
        binding=digest({'test':'no_vacuous_empty_solution'})
        r=self.backend.check_source(audit(source,'¬ Identifies (fun _ : ℝ => False) id 0',
            'by intro h; obtain ⟨s,hs⟩ := h.nonempty; exact hs',binding),binding)
        self.assertEqual(r.verdict,'pass',r.to_dict())
        r=self.backend.check_source(audit(source,'Identifies (fun _ : ℝ => False) id 0','by constructor <;> simp',binding),binding)
        self.assertEqual(r.details.get('reason'),'lean_rejected_candidate')
