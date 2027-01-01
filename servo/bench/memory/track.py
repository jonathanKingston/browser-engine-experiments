"""Log the memory of the browser and of each page process every 5 seconds.

track.py BINARY URL DISPLAY SECONDS OUT [servo options]
Each line has the seconds, the main process in MB, then every child in MB. lows.py reads it.
"""
import os,subprocess,sys,tempfile,time
b,page,n,secs,out=sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[4]),sys.argv[5]
env=dict(os.environ,DISPLAY=f":{n}",LIBGL_ALWAYS_SOFTWARE="1",HOME=tempfile.mkdtemp(prefix="mem-")); env.pop("WAYLAND_DISPLAY",None)
x=subprocess.Popen(["Xvfb",f":{n}","-screen","0","1400x900x24"],stdout=-3,stderr=-3); time.sleep(1)
s=subprocess.Popen([b,"--window-size","1400x900",*sys.argv[6:],page],env=env,stdout=-3,stderr=-3)
def rss(p):
    try: return int(open(f'/proc/{p}/stat').read().rsplit(')',1)[1].split()[21])*4096/1048576
    except OSError: return 0
def kids(): return [int(p) for p in open(f'/proc/{s.pid}/task/{s.pid}/children').read().split()] if os.path.exists(f'/proc/{s.pid}') else []
t=time.time(); f=open(out,'w')
import glob
while time.time()-t<secs and s.poll() is None:
    time.sleep(5); ks=set()
    for c in glob.glob(f'/proc/{s.pid}/task/*/children'):
        try: ks|=set(map(int,open(c).read().split()))
        except OSError: pass
    f.write(f"{time.time()-t:.0f} {rss(s.pid):.1f} {' '.join('%.1f'%rss(k) for k in sorted(ks))}\n"); f.flush()
s.kill(); x.terminate()
