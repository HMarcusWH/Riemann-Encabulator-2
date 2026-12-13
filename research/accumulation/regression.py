"""Post-score engineering checks. Requires the frozen verifier and recorded artifacts."""
from study import *
import subprocess,sys
def main():
 k='4439d495135cd7110e23d0fb'
 h=read(Path('run/interventions/history.json.gz'))
 for j in ['62d884a295c642a1','9cdb3bb32856ebde']:need(h['C-block-'+j]['lost']==[k])
 need(h['C-block-9a94d2a69cae5c6f']['lost']==[])
 for g,a,y in [(0,'A',0),(7,'C',0),(8,'C',1),(10,'B',0),(10,'C',1),(10,'D',1)]:
  z=json.loads(subprocess.check_output([sys.executable,'-IB','capability.py',str(g),a,'--held-out',k]))
  need(z['verified']==bool(y))
  if y and a=='C':need(z['prediction']['via']=='62d884a295c642a1')
 print('Matched chained example, controls and interventions')
if __name__=='__main__':main()
