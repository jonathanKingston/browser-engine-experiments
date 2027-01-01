"""Print the low points of page memory after each drop of 25 MB or more: lows.py LOG...

Compare low points over 30 minutes or longer. A short climb is only garbage that waits.
"""
import sys
for f in sys.argv[1:]:
    r=[tuple(map(float,l.split()[:3])) for l in open(f) if len(l.split())>=3]
    lows=[];hi=0
    for i,(t,m,c) in enumerate(r):
        hi=max(hi,c)
        if hi-c>=25: lows.append((round(t/60,1),int(min(x[2] for x in r[i:i+6])),int(hi),int(m))); hi=c
    print(f,'last %.0f min'%(r[-1][0]/60),lows)
