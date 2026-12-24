"""Compare layout that leaves skipped contents out with layout that keeps them.

This loads servo_fuzz.py pages with `content-visibility: hidden` forced onto many boxes in two
builds. Each page asks for the geometry of every element, changes the skipping boxes and their
contents from script, asks again, and ends with a layout from scratch. Each step prints a digest
of what script saw. The two builds must print the same digests, and within one build the last
incremental layout must match the one from scratch. Some pages use random numbers or load
things, so the first build runs twice and a page whose two runs differ is left out. Run it
from the repository root:

    python3 servo/bench/content-visibility-check.py --before OLD --after NEW --out .runs/cv-check
"""
import sys, re, argparse
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, "scripts")
import servo_fuzz as F

# Rules that make boxes skip their contents, by seed. The last one adds none, so that script
# is the only source.
RULES = [
    "body>*:nth-child(odd){content-visibility:hidden}",
    "body *:nth-child(3n){content-visibility:hidden}",
    "body *{content-visibility:hidden}",
    "body *:nth-child(even){content-visibility:hidden;contain-intrinsic-size:auto 70px}",
    "",
]

PROBE = """
{
  const all=[...document.querySelectorAll('*')].filter(e=>!e.closest('head'));
  const r=v=>Math.abs(v)<1e5?Math.round(v):'x';
  const one=e=>{const b=e.getBoundingClientRect();
    return [b.x,b.y,b.width,b.height,e.offsetTop,e.offsetWidth,e.clientHeight,e.scrollWidth,e.scrollHeight].map(r).join()+
      ','+getComputedStyle(e).width+','+(e.offsetParent?e.offsetParent.localName:'-')+','+e.getClientRects().length};
  let step=0;
  const dump=(list)=>{let h=0,s='';for(const e of list){s=one(e);for(let i=0;i<s.length;i++)h=(h*31+s.charCodeAt(i))|0}
    console.log('CV-STEP '+(step++)+' '+list.length+' '+h)};
  const skipping=all.filter(e=>getComputedStyle(e).contentVisibility=='hidden');
  const inside=all.filter(e=>e.parentElement&&e.parentElement.closest&&skipping.some(s=>s!==e&&s.contains(e)));
  // A few deep elements first, so that only their ancestors are laid out.
  dump(inside.filter((e,i)=>i%5==0));
  dump(all);
  for(let k=0;k<6&&all.length>2;k++){
    const e=all[2+(k*7919)%(all.length-2)],s=skipping.length?skipping[(k*31)%skipping.length]:e;
    T(()=>{const t=inside.length?inside[(k*13)%inside.length]:e;t.insertAdjacentText('beforeend',' more text here '+k)});
    dump(inside.filter((e,i)=>i%3==k%3));
    T(()=>{s.style.width=(60+k*45)+'px'});dump(all);
    T(()=>{s.style.contentVisibility='visible'});dump(all);
    T(()=>{e.style.contentVisibility='hidden'});dump(inside);
    T(()=>{e.style.overflow=['auto','visible','hidden','clip','scroll','visible'][k]});dump(all);
    T(()=>{e.style.display=['block','flex','grid','inline-block','table','inline'][k]});dump(all);
    T(()=>{s.style.contentVisibility='hidden';s.style.padding=k+'px'});
    T(()=>{const c=document.createElement('div');c.textContent='new';c.style.cssText='height:33px;position:'+['static','absolute','fixed','relative','sticky','static'][k];s.append(c);all.push(c)});
    await F();dump(all);
    T(()=>{e.style.containIntrinsicSize=['auto 40px','none','10px 20px','auto none','auto 1e7px','0px'][k]});dump(all);
  }
  await F();dump(all);
  const snap=()=>all.map(e=>{const b=e.getBoundingClientRect();return [b.x,b.y,b.width,b.height]});
  const reset=()=>all.forEach(e=>{if(e.scrollTop)e.scrollTop=0;if(e.scrollLeft)e.scrollLeft=0});
  scrollTo(0,0);reset();await F();reset();L();
  const before=snap(),root=document.documentElement;
  // A frame without boxes forgets which content-visibility: auto contents are skipped.
  const auto=all.some(e=>getComputedStyle(e).contentVisibility=='auto');
  root.style.display='none';L();if(!auto)await F();root.style.display='';L();reset();scrollTo(0,0);L();
  const after=snap(),near=(a,b)=>Math.abs(a-b)<=1||!(Math.abs(a)<1e5)||!(Math.abs(b)<1e5);
  const i=before.findIndex((b,n)=>!b.every((v,k)=>near(v,after[n][k])));
  if(i>=0)console.log('CV-FRESH-DIFF '+all[i].localName+' '+(all[i].id||'-')+' '+before[i].map(Math.round)+' -> '+after[i].map(Math.round));
  console.log('CV-SKIPPING '+skipping.length+' '+inside.length);
}
"""

def page(seed, kind):
    lines = F.Gen(seed, kind).lines()
    lines["css"] = [r for r in lines["css"] if "animation:" not in r] + [RULES[seed % len(RULES)]]
    html = F.render(lines, False)
    marker = f"console.log('{F.DONE}')"
    assert marker in html
    return html.replace(marker, PROBE + marker)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--before", type=Path, required=True)
    p.add_argument("--after", type=Path, required=True)
    p.add_argument("--kinds", nargs="+", default=["layout", "mixed", "dom"])
    p.add_argument("--start", type=int, default=0)
    p.add_argument("--count", type=int, default=50)
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--auto", action="store_true",
                   help="use content-visibility: auto, where the builds may differ but each "
                        "must still match its own layout from scratch")
    a = p.parse_args()
    if a.auto:
        global PROBE
        RULES[:] = [rule.replace("content-visibility:hidden", "content-visibility:auto") for rule in RULES]
        # Which contents are skipped is decided once a frame. Let it settle before the two
        # layouts that are compared.
        for old, new in (("'hidden'", "'auto'"),
                         ("const before=snap()", "await F();await F();await F();L();const before=snap()")):
            assert old in PROBE
            PROBE = PROBE.replace(old, new)
    a.out.mkdir(parents=True, exist_ok=True)
    jobs = [(s, k) for s in range(a.start, a.start + a.count) for k in a.kinds]
    total = Counter()
    def one(job):
        seed, kind = job
        html = page(seed, kind)
        logs = [F.run(binary.resolve(), html, 40) for binary in (a.before, a.after, a.before)]
        steps = [re.findall(r"CV-STEP \d+ \d+ -?\d+", log) for _, _, log in logs]
        fresh = [re.findall(r"CV-FRESH-DIFF.*", log) for _, _, log in logs]
        skipping = re.findall(r"CV-SKIPPING (\d+) (\d+)", logs[1][2])
        unstable = steps[0] != steps[2]
        logs.pop()
        result = {"outcomes": [o for o, _, _ in logs], "steps": len(steps[1]), "unstable": unstable,
                  "differs": not unstable and steps[0] != steps[1], "fresh": fresh[:2],
                  "skipping": [int(n) for n in skipping[0]] if skipping else [0, 0]}
        if result["differs"] or fresh[1] or len(set(result["outcomes"])) > 1:
            (a.out / f"{kind}-{seed}.html").write_text(html, encoding="utf-8", errors="surrogatepass")
            for name, (_, _, log) in zip(("before", "after"), logs):
                (a.out / f"{kind}-{seed}.{name}.log").write_text(log[-200000:], errors="replace")
        return result
    with ThreadPoolExecutor(a.jobs) as pool:
        for (seed, kind), result in zip(jobs, pool.map(one, jobs)):
            total["pages"] += 1; total["steps"] += result["steps"]; total["unstable pages left out"] += result["unstable"]
            total["skipping boxes"] += result["skipping"][0]; total["elements inside"] += result["skipping"][1]
            total["outcome " + "/".join(result["outcomes"])] += 1
            total["pages that differ"] += result["differs"]
            total["fresh layout differs before"] += bool(result["fresh"][0])
            total["fresh layout differs after"] += bool(result["fresh"][1])
            if result["differs"] or result["fresh"][1] or len(set(result["outcomes"])) > 1:
                print(kind, seed, result, flush=True)
    print(dict(total))

main()
