"""Exact small-word replay for a deliberately approximate commuting replacement."""
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json,sys
def test(n,d,h):
 peak=F(0)
 for w in product(range(2),repeat=h):
  a=b=[1]+[0]*(n-1)
  for op in w:
   if op:a=[a[0],a[1]+d*a[0]]+a[2:]
   else:a=a[1:]+a[:1];b=b[1:]+b[:1]
  # a-b and a+b are nonnegative, so the two linear factors both attain
  # their largest absolute value at the all-ones vector.
  if not all(x>=y>=0 for x,y in zip(a,b)):raise ValueError('order')
  peak=max(peak,sum(a)**2-sum(b)**2)
 lo=(1+h*d)**2-1;hi=(1+d)**(2*h)-1
 if not lo<=peak<=hi:raise ValueError('enclosure')
 return dict(n=n,delta=str(d),h=h,words=2**h,lower=str(lo),maximum=str(peak),upper=str(hi))
r=[test(n,F(1,q),h)for n in range(3,7)for q in [2,16,256,65536]for h in range(9)]
p=Path(__file__).with_suffix('.json')
if 'write' in sys.argv:p.write_text(json.dumps(r,separators=(',',':'))+'\n')
elif json.loads(p.read_text())!=r:raise ValueError('record')
print(len(r),sum(x['words'] for x in r),'PASS',r[-1])
