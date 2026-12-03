"""Portable package setup invariants and an independently registered theory."""
from contextlib import redirect_stderr, redirect_stdout
import importlib.util
from io import StringIO
import json
import os
from pathlib import Path
import random
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from physhorizon.installation import source_project, default_project, source_fingerprint, materialize_project, doctor
from physhorizon.lean_backend import LeanBackend


def community():
    spec=importlib.util.spec_from_file_location('test_community_extension',ROOT/'examples/community_package/extension.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


class InstallationTests(unittest.TestCase):
    def test_checkout_project_and_explicit_environment_override(self):
        with patch.dict(os.environ,{},clear=True):
            self.assertEqual(default_project(),ROOT/'lean')
        with tempfile.TemporaryDirectory() as temp,patch.dict(os.environ,{'PHYSHORIZON_LEAN_PROJECT':temp}):
            self.assertEqual(default_project(),Path(temp).resolve())
            self.assertEqual(LeanBackend().project,Path(temp).resolve())

    def test_wheel_cache_depends_on_exact_source_contents(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);source=root/'_assets/lean';materialize_project(ROOT/'lean',source)
            with patch('physhorizon.installation.source_project',return_value=source),patch.dict(os.environ,{'PHYSHORIZON_CACHE_DIR':str(root/'cache')},clear=True):
                a=default_project();self.assertEqual(a.parent,root/'cache')
                self.assertEqual(a,default_project())
                p=source/'PhysHorizon/Behavior.lean';p.write_text(p.read_text()+'\n-- changed package source\n')
                self.assertNotEqual(default_project(),a)

    def test_materialization_roundtrip_and_idempotence_generated(self):
        rng=random.Random(4521)
        for case in range(4):
            with self.subTest(case=case),tempfile.TemporaryDirectory() as temp:
                root=Path(temp);source=root/'source';destination=root/'target'
                materialize_project(ROOT/'lean',source)
                p=source/'PhysHorizon/Behavior.lean';p.write_text(p.read_text()+'\n-- '+str(rng.randrange(100000))+'\n')
                expected=source_fingerprint(source)
                materialize_project(source,destination)
                self.assertEqual(expected,source_fingerprint(destination))
                materialize_project(source,destination)
                self.assertEqual(expected,source_fingerprint(destination))
                self.assertFalse((destination/'.lake').exists())

    def test_mismatch_rejected_before_overwriting_existing_source(self):
        with tempfile.TemporaryDirectory() as temp:
            target=Path(temp)/'copy';materialize_project(ROOT/'lean',target)
            p=target/'PhysHorizon/Behavior.lean';p.write_text('local work')
            with self.assertRaises(RuntimeError):materialize_project(ROOT/'lean',target)
            self.assertEqual(p.read_text(),'local work')
            extra=target/'PhysHorizon/Extra.lean';extra.write_text('-- local')
            with self.assertRaises(RuntimeError):materialize_project(ROOT/'lean',target)
            self.assertTrue(extra.exists())

    def test_doctor_with_missing_backend_does_not_download_or_build(self):
        with tempfile.TemporaryDirectory() as temp,patch.dict(os.environ,{'PHYSHORIZON_LEAN_PROJECT':temp}),patch('urllib.request.urlretrieve',side_effect=AssertionError('download')):
            r=doctor();self.assertFalse(r['lean']['available']);self.assertFalse(r['implicit_downloads'])
            self.assertEqual(list(Path(temp).iterdir()),[])

    def test_cli_setup_error_is_structured(self):
        from physhorizon.cli import main
        out=StringIO()
        with patch('physhorizon.installation.setup_lean',side_effect=RuntimeError('explicit setup failure')),redirect_stderr(out):
            self.assertEqual(main(['setup-lean','--build-only']),2)
        self.assertEqual(json.loads(out.getvalue())['error']['code'],'setup_error')

    def test_community_extension_discovery_prepare_and_missing_checker(self):
        from physhorizon import evaluate,replay
        from physhorizon.engine import check
        c=community();index,registry=c.register(lean=False)
        bundle=index.prepare(c.RESOURCE_ID,{})
        self.assertEqual(check(bundle,registry)['verdict'],'pass')
        result=evaluate(bundle,registry)
        self.assertEqual(result['overall']['execution_state'],'pending')
        self.assertEqual(result['dimensions']['model_consistency']['verdict'],'pass')
        self.assertEqual(replay(bundle,result,registry)['verdict'],'pass')
        self.assertEqual(index.search('impulse')[0]['evidence'],'not_checked')


class ActualCommunityTests(unittest.TestCase):
    def test_external_theorem_actual_kernel_replay_and_missing_premise(self):
        from physhorizon import evaluate,replay
        from physhorizon.discovery import match_theorem
        backend=LeanBackend()
        if not backend.status()['available']:
            if os.environ.get('PHYSHORIZON_REQUIRE_LEAN')=='1':self.fail(backend.status())
            self.skipTest('Actual Lean unavailable')
        c=community();index,registry=c.register(backend=backend)
        bundle=index.prepare(c.RESOURCE_ID,{})
        result=evaluate(bundle,registry)
        self.assertEqual(result['overall']['verdict'],'pass',result['dimensions'])
        self.assertTrue(result['theorem_certificates'][0]['result']['details']['audit']['kernel_checked'])
        self.assertEqual(replay(bundle,result,registry)['verdict'],'pass')
        missing=c.STATEMENT.replace('mass * (v1-v0) = impulse → ','')
        self.assertNotEqual(missing,c.STATEMENT)
        m=match_theorem(index,c.RESOURCE_ID,missing,backend=backend)
        self.assertFalse(m['complete']);self.assertTrue(m['remaining_obligations'])


if __name__=='__main__':unittest.main()
