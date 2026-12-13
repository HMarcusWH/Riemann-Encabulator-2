"""Rebuild all Rule 14 proof objects in a fresh temporary directory."""
import os, shutil, subprocess, tempfile, sys, re
from pathlib import Path
root=Path(__file__).resolve().parent
os.chdir(root)
lean=os.environ.get('LEAN') or shutil.which('lean')
if not lean:raise RuntimeError('Lean 4.35.0 required')
names=['CA','Relax','Comparison','Segments','Counts','Reduction','Bounds','Improved','Obstruction','Optimize','Variants']
expected={'relax','compare8','critical','padded_bound','stability128','stability100','original','width_lower','local_global','budget_bound','stability58','stability_opt','one_length'}
allow={'propext','Classical.choice','Quot.sound'}
print(subprocess.check_output([lean,'--version'],text=True).strip(),flush=True)
with tempfile.TemporaryDirectory() as t:
    env=dict(os.environ,LEAN_PATH=t)
    got=set()
    for name in names:
        path=Path(name+'.lean')
        if re.search(r'\b(axiom|sorry|admit|unsafe|native_decide|sorryAx)\b',path.read_text()):
            raise ValueError(name+' forbidden proof syntax')
        for retry in range(8):
            result=subprocess.run([lean,'-j1','-o',str(Path(t)/(name+'.olean')),str(path)],env=env,capture_output=True,text=True,timeout=120)
            if result.returncode!=-9:break
            print(name,'SIGKILL',retry+1,flush=True)
        print(name,result.returncode,flush=True)
        log=result.stdout+result.stderr
        if log:print(log.strip(),flush=True)
        result.check_returncode()
        if 'sorryAx' in log or 'warning:' in log:raise ValueError(name)
        for theorem,axioms in re.findall(r"'Stability\.(\w+)' depends on axioms: \[([^\]]*)\]",log):
            if not set(axioms.split(', '))<=allow:raise ValueError(axioms)
            got.add(theorem)
    if got!=expected:raise ValueError(got^expected)
    print('PASS',len(names),'Lean files and',len(got),'axiom audits')

