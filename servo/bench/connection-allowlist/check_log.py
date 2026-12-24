import json,re,sys
from urllib.parse import unquote
L=open(__file__.rsplit('/',1)[0]+'/log').read().split('\n'); hits={}; plan=None
for l in L:
    m=re.match(r'(\w+) (\S+) ?(.*)',l)
    if not m: continue
    u=m[2]
    if '/result' in u: plan=json.loads(m[3]); continue
    m=re.search(r'(?:/hit|/hop)\?id=([^&]*)',u) or re.search(r'/hit\?.*id=([^&]*)',u)
    if m: hits[m[1]]=hits.get(m[1],0)+1
if plan is None: sys.exit('no result')
leak=[k for k,w in plan.items() if not w and k in hits]; miss=[k for k,w in plan.items() if w and k not in hits]
print(len(plan),'cases; LEAKED:',leak,'; NOT SENT:',miss)
stray=sorted({m[1] for l in L for m in [re.match(r'\w+ ([^ ?]+)',l)] if m and not re.search(r'/(hit|hop|result)$|web-platform.test:9143/(favicon.ico|\w+\.\w+)$',m[1]) or m and m[1].startswith('www') and not m[1].endswith('/hit')})
print('STRAY:',stray)
