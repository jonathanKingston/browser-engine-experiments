"""latency.py BINARY PAGE DISPLAY [n]: time from moving the pointer onto a bar until another bar fades, and back."""
import ctypes as C,os,subprocess,sys,tempfile,time,statistics as S
b,page,n=sys.argv[1:4]; N=int(sys.argv[4]) if len(sys.argv)>4 else 24
out=tempfile.mkdtemp(prefix="lat-"); d=f":{n}"
env=dict(os.environ,DISPLAY=d,LIBGL_ALWAYS_SOFTWARE="1",HOME=out); env.pop("WAYLAND_DISPLAY",None)
x=subprocess.Popen(["Xvfb",d,"-screen","0","1000x700x24"],stdout=-3,stderr=-3); time.sleep(1)
s=subprocess.Popen([b,"--window-size","1000x700",*[f"--pref={p}" for p in os.environ.get("EXTRA_PREFS","").split(",") if p],f"file://{page}"],env=env,stdout=open(out+"/log","w"),stderr=subprocess.STDOUT)
X=C.CDLL("libX11.so.6"); X.XOpenDisplay.restype=C.c_void_p; X.XDefaultRootWindow.restype=C.c_ulong; X.XDefaultRootWindow.argtypes=[C.c_void_p]
X.XGetImage.restype=C.c_void_p; X.XGetImage.argtypes=[C.c_void_p,C.c_ulong,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_ulong,C.c_int]
X.XGetPixel.restype=C.c_ulong; X.XGetPixel.argtypes=[C.c_void_p,C.c_int,C.c_int]; X.XDestroyImage.argtypes=[C.c_void_p]
X.XWarpPointer.argtypes=[C.c_void_p,C.c_ulong,C.c_ulong]+[C.c_int]*2+[C.c_uint]*2+[C.c_int]*2; X.XFlush.argtypes=[C.c_void_p]
try:
    time.sleep(9); D=X.XOpenDisplay(d.encode()); R=X.XDefaultRootWindow(D)
    def px():
        i=X.XGetImage(D,R,75,150,1,1,0xffffffff,2); v=X.XGetPixel(i,0,0); X.XDestroyImage(i); return v&0xffffff
    def move(a,b): X.XWarpPointer(D,0,R,0,0,0,0,a,b); X.XFlush(D)
    move(800,500); time.sleep(8 if "busy" in page else 1); 
    if "busy" in page: time.sleep(1)
    t=[];miss=0
    for k in range(N):
        old=px(); a=time.perf_counter(); move(*((115+47*(k//2%10),270) if k%2==0 else (800,500)))
        while px()==old and time.perf_counter()-a<3: time.sleep(.0007)
        e=time.perf_counter()-a
        if e>=3: miss+=1
        else: t.append(e*1000)
        time.sleep(.35)
    q=sorted(t); print(os.path.basename(page),"n",len(t),"miss",miss,"median ms %.0f"%S.median(t),"p90 %.0f"%q[int(len(q)*.9)],"max %.0f"%q[-1],"first",["%.0f"%v for v in t[:4]])
finally: s.terminate(); s.wait(10); x.terminate()
