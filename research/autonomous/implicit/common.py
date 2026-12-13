"""Portable deterministic file formats and row store."""
import csv, gzip, hashlib, json, sys
from pathlib import Path
def encode(v): return json.dumps(v,separators=(',',':'),sort_keys=True).encode()
def write(path,v):
    b=encode(v)
    Path(path).write_bytes(gzip.compress(b,mtime=0) if str(path).endswith('.gz') else b+b'\n')
def read(path):
    b=Path(path).read_bytes()
    return json.loads(gzip.decompress(b) if str(path).endswith('.gz') else b)
def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def csvout(path,rows):
    with open(path,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
def csvin(path):
    with open(path,newline='') as f:return list(csv.DictReader(f))
