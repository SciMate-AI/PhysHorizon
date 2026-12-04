#!/usr/bin/env python3
"""Execute public tutorial Python blocks from a temporary working directory."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--require-lean',action='store_true')
    args=parser.parse_args()
    env=dict(os.environ,PYTHONPATH=str(ROOT/'src'))
    count=0
    marker=chr(96)*3
    tutorials=('getting-started/quickstart.md','tutorials/first-theorem.md',
               'tutorials/model-and-horizon.md','tutorials/reuse.md',
               'tutorials/free-fall.md','tutorials/micro-macro.md',
               'tutorials/dynamic-horizon.md','tutorials/mechanical-models.md',
               'tutorials/composable-mechanics.md','tutorials/mechanics-library.md',
               'tutorials/electromagnetism.md')
    for relative, localized in ((relative, relative.replace('.md', suffix))
                                for suffix in ('.md', '.zh.md') for relative in tutorials):
        path=ROOT/'site_docs'/localized
        blocks=re.findall(marker+r'python\n(.*?)'+marker,path.read_text(),re.S)
        source_name={'tutorials/free-fall.md':'free_fall.py',
                     'tutorials/micro-macro.md':'micro_macro.py',
                     'tutorials/dynamic-horizon.md':'dynamic_horizon.py',
                     'tutorials/mechanical-models.md':'mechanical_models.py',
                     'tutorials/composable-mechanics.md':'composable_mechanics.py',
                     'tutorials/mechanics-library.md':'mechanics_library.py',
                     'tutorials/electromagnetism.md':'electromagnetism.py'}.get(relative)
        if source_name:
            source=(ROOT/'examples/tutorials'/source_name).read_text()
            source='\n'.join(line for line in source.splitlines() if not re.match(r'# \[(?:start|end):',line))
            assert len(blocks)==1 and blocks[0].strip()==source.strip(), localized+' differs from runnable source'
        for block in blocks:
            checks=''
            if args.require_lean:
                checks='\nfrom physhorizon.lean_backend import LeanBackend\nassert LeanBackend().status()["available"]\n'
                if not relative.endswith('reuse.md'):
                    checks += 'assert assessment["overall"]["verdict"] == "pass"\n'
                if relative.endswith('first-theorem.md'):
                    checks += 'assert description["reason"] == "checked"\nassert description["rows"]\nassert all(row["kernel_checked"] for row in description["rows"])\n'
                if relative.endswith('quickstart.md'):
                    checks += 'assert replay(bundle, assessment)["verdict"] == "pass"\n'
                if relative.endswith('reuse.md'):
                    checks += 'assert application["complete"]\nassert application_replay["verdict"] == "pass"\nassert result["complete"] is False\nassert result["remaining_obligations"]\nassert "certificate" not in result\n'
                if source_name:
                    checks += 'assert assessment["guarantee"]["verdict"] == "pass"\nassert assessment["acceptance"] is None\nassert assessment["theorem_certificates"]\nassert replayed["verdict"] == "pass"\n'
                if relative.endswith('micro-macro.md'):
                    checks += 'assert strict_assessment["guarantee"]["verdict"] == "pass"\nassert strict_assessment["acceptance"]["verdict"] == "fail"\n'
                if relative.endswith('dynamic-horizon.md'):
                    checks += 'assert concrete.verdict == "pass"\nassert concrete.details["audit"]["kernel_checked"]\nassert concrete_replay.verdict == "pass"\n'
                    checks += 'assert memory_assessment["guarantee"]["verdict"] == "pass"\nassert memory_assessment["acceptance"] is None\nassert len(memory_assessment["theorem_certificates"]) == 4\nassert memory_replayed["verdict"] == "pass"\n'
                if relative.endswith(('mechanics-library.md','electromagnetism.md')):
                    checks += 'assert description["reason"] == "checked"\nassert all(row["kernel_checked"] for row in description["rows"])\nassert len(assessment["theorem_certificates"]) == 3\nassert concrete.verdict == "pass"\nassert concrete.details["audit"]["kernel_checked"]\nassert concrete_replay.verdict == "pass"\n'
            if relative.endswith('micro-macro.md'):
                checks += '\nassert assessment["moment_projection"]["moments"]["closure"] == "9/4"\nassert assessment["moment_projection"]["moments"]["internal_energy"] == "6"\n'
            with tempfile.TemporaryDirectory(prefix='physhorizon-tutorial-') as temp:
                if relative.endswith('free-fall.md'):
                    fixture=Path(temp)/'examples/free_fall/guarantees.bundle.json'
                    fixture.parent.mkdir(parents=True)
                    shutil.copyfile(ROOT/'examples/free_fall/guarantees.bundle.json',fixture)
                script=Path(temp)/'tutorial.py';script.write_text(block+checks)
                p=subprocess.run([sys.executable,str(script)],cwd=temp,env=env,capture_output=True,text=True)
                if p.returncode:raise RuntimeError(localized+'\n'+p.stdout+'\n'+p.stderr)
            count+=1;print(localized+': passed',flush=True)
    print('Executed',count,'public tutorial blocks outside the repository working directory')


if __name__=='__main__':main()
