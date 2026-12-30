"""Read-only front end for the recorded search, never a promotion interface."""
import argparse,sys,os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent);sys.path.insert(0,str(Path.cwd()))
# The frozen study controller imports POSIX process accounting. A read-only
# replay needs the original search and verifier, plus both integrity lists.
import gzip, hashlib, json
from learn import judge
from policy import Native, predict
from verify import canonical, digest, need, program, vector

def guards(filename):
 for line in Path(filename).read_text(encoding="utf-8").splitlines():
  expected, name = line.split("  ", 1)
  need(hashlib.sha256(Path(name).read_bytes()).hexdigest() == expected)

def read(path):
 data = path.read_bytes()
 return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)

def main():
 p=argparse.ArgumentParser()
 p.add_argument('generation',type=int,choices=range(11));p.add_argument('arm',choices=list('ABCD'))
 g=p.add_mutually_exclusive_group(required=True)
 g.add_argument('--held-out',metavar='ID')
 g.add_argument('--samples',help='JSON array of exactly 32 integers, proposal only')
 g.add_argument('--model',help='path to JSON with id, A, c, x, train. Validated independently')
 a=p.parse_args()
 guards('SEARCH.sha256');guards('LOCK.sha256')
 root=Path('run/original');st=read(root/('G%02d.json'%a.generation))
 event=next(v for v in read(root/'timeline.json')if v[:2]==['snapshot',a.generation])
 need(digest(st)==event[2])
 state=st[a.arm]
 for q in state['programs']:program(q,state['sources'])
 model=None
 if a.held_out:model=next(z for z in read(Path('bank/data/final.json'))if z['id']==a.held_out)
 if a.model:model=read(Path(a.model))
 seq=model['train'] if model is not None else json.loads(a.samples);vector(seq,32)
 engine=Native()
 try:q=predict(seq,state,engine,a.arm)
 finally:engine.close()
 result={'prediction':q,'verified':False}
 if model is not None:
  z,_=judge(model,q);result.update(verified=z['ok'],certificate=z['proof'] if z['ok'] else None)
 if a.held_out:
  k='f%02d-%s'%(a.generation,a.arm)
  need(q==read(root/'final.frozen.json.gz')[k][a.held_out])
  need(result['verified']==read(root/'scores.json')[k][a.held_out])
 print(canonical(result))
if __name__=='__main__':main()
