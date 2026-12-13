from pathlib import Path
import sys, tempfile,subprocess,os
def run(src):
 with tempfile.TemporaryDirectory() as d:
  head,*blocks=Path(src).read_text().split('theorem orbit_')
  assert len(blocks)>0
  for i,b in enumerate(blocks):
   f=Path(d)/('Orbit'+str(i)+'.lean')
   f.write_text(head+'theorem orbit_'+b)
   for retry in range(6):
    r=subprocess.run([os.getenv('LEAN','lean'),'-j1',str(f)],capture_output=True,text=True)
    if r.returncode!=-9:break
    print(i,"retry due to SIGKILL",retry+1,flush=True)
   print(i,r.returncode,r.stdout.strip(),r.stderr,flush=True)
   if r.returncode!=0 or 'depends on axioms' not in r.stdout or 'sorry' in r.stdout:raise RuntimeError(i)
if __name__=='__main__':run(sys.argv[1])
