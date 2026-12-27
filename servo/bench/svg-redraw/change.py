"""Count the shades that the first bar of chart.html takes in the frames of hover.py: change.py DIR"""
import sys,glob
from PIL import Image
import numpy as np
v=[]
for f in sorted(glob.glob(sys.argv[1]+'/f*.png')):
    a=np.asarray(Image.open(f).convert('RGB')); v.append(tuple(a[150,75])) # inside the first bar
print('distinct shades of first bar',len(set(v)),'longest freeze after start:',end=' ')
b=m=0
ch=[i for i in range(1,len(v)) if v[i]!=v[i-1]]
print(max([y-x for x,y in zip(ch,ch[1:])],default=None),'changes',len(ch))
