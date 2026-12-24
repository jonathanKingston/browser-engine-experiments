"""Compare hit tests that skip boxes with hit tests that visit every fragment.

Build Servo with hit-test-check.patch applied on top of the series. With SERVO_HIT_CHECK set,
that build runs each hit test both ways and prints whether the results agree. This script loads
servo_fuzz.py pages in it, probes a grid of points before and after scrolling and style changes,
and counts the answers. Run it from the repository root:

    python3 servo/bench/hit-test-check.py --binary PATH --out .runs/hit-test-check
"""
import os, sys, re, argparse
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, "scripts")
import servo_fuzz as F

PROBE = """
{
  const W=innerWidth,H=innerHeight,probe=()=>{L();for(let i=0;i<7;i++)for(let j=0;j<7;j++){const x=(i+.5)*W/7,y=(j+.5)*H/7;
    T(()=>document.elementsFromPoint(x,y));T(()=>document.elementFromPoint(x+.25,y-.75))}
    for(const [x,y] of [[0,0],[W-1,H-1],[-5,-5],[W+9,H+9],[1e7,1e7],[NaN,3],[W/2,0.01]]){T(()=>document.elementsFromPoint(x,y))}};
  probe();
  const sc=[...document.querySelectorAll('*')].filter(e=>e.scrollHeight>e.clientHeight+1||e.scrollWidth>e.clientWidth+1).slice(0,6);
  for(const [fx,fy] of [[0,.5],[0,1],[1,1],[.3,.1],[0,0]]){
    const de=document.documentElement;scrollTo(fx*de.scrollWidth,fy*de.scrollHeight);probe();
    for(const e of sc){e.scrollTop=fy*e.scrollHeight;e.scrollLeft=fx*e.scrollWidth}
    probe();await F();probe();
  }
  const all=[...document.querySelectorAll('body *')];
  for(let k=0;k<4&&all.length;k++){const e=all[(k*7919)%all.length];
    T(()=>{e.style.marginTop=(k*37)+'px'});probe();T(()=>{e.style.transform='translate(40px,'+(k*25)+'px) rotate('+k*20+'deg)'});probe();
    T(()=>{e.style.overflow=['hidden','scroll','visible','clip'][k]});probe();T(()=>{e.style.position=['relative','absolute','fixed','sticky'][k];e.style.top=k*9+'px'});probe();
    T(()=>{e.style.pointerEvents=k%2?'none':'auto'});probe();await F();probe();}
}
"""

def page(seed, kind):
    html = F.render(F.Gen(seed, kind).lines(), False)
    marker = f"console.log('{F.DONE}')"
    assert marker in html
    return html.replace(marker, PROBE + marker)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--binary", type=Path, required=True)
    p.add_argument("--kinds", nargs="+", default=F.KINDS)
    p.add_argument("--start", type=int, default=0)
    p.add_argument("--count", type=int, default=50)
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--marker", default="HIT-TEST")
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    os.environ["SERVO_HIT_CHECK"] = "1"
    jobs = [(s, k) for s in range(a.start, a.start + a.count) for k in a.kinds]
    total = Counter()
    def one(job):
        seed, kind = job
        html = page(seed, kind)
        outcome, sig, log = F.run(a.binary.resolve(), html, 30)
        same = log.count(a.marker + "-SAME"); bad = log.count(a.marker + "-MISMATCH")
        hits = sum(int(m) for m in re.findall(a.marker + r"-SAME (\d+)", log))
        if bad or outcome == "PANIC":
            (a.out / f"{kind}-{seed}.html").write_text(html, encoding="utf-8", errors="surrogatepass")
            (a.out / f"{kind}-{seed}.log").write_text(log[-200000:], errors="replace")
        return outcome, same, bad, hits, sig
    with ThreadPoolExecutor(a.jobs) as pool:
        for (seed, kind), (outcome, same, bad, hits, sig) in zip(jobs, pool.map(one, jobs)):
            total[outcome] += 1; total["same"] += same; total["mismatch"] += bad; total["items"] += hits
            if bad or outcome == "PANIC":
                print(kind, seed, outcome, same, bad, sig, flush=True)
    print(dict(total))

main()
