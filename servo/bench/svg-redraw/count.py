"""Count the frames of hover.py in which the chart is missing: count.py DIR"""
import sys,glob
from PIL import Image
import numpy as np
prev=None;run=0
out=[]
for f in sorted(glob.glob(sys.argv[1]+'/f*.png')):
    a=np.asarray(Image.open(f).convert('RGB')).astype(int)[0:700]
    # saturated or dark bar pixels
    c=int(((a.max(2)-a.min(2))>60).sum())
    out.append(c)
m=max(out)
print('frames',len(out),'max',m,'blank',sum(c<m*.2 for c in out))
s=''.join('.' if c<m*.2 else '#' for c in out);print(s)
