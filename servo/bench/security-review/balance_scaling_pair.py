"""Bounded same-source baseline/candidate browser timing; no pass/fail speed threshold.

Usage: python3 balance_scaling_pair.py DIRECTORY_WITH_BUILD_RECORDS
The directory must contain baseline-build.json and balance-build.json. Outputs
are written there. Binary paths and hashes come from those source-build records."""
import hashlib,json,statistics,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'scripts'))
_original=tempfile.TemporaryDirectory
tempfile.TemporaryDirectory=lambda **kwargs:_original(**{k:v for k,v in kwargs.items() if k!='ignore_cleanup_errors'})
from servo_browser import Browser
OUT=Path(sys.argv[1]).resolve()
SCRIPT="""
const p=document.createElement('p'); p.style='margin:0;font:1px monospace;line-height:2px;white-space:normal'; document.body.append(p);
const result={supported:CSS.supports('text-wrap-style','balance'),device_pixel_ratio:devicePixelRatio,cases:[]};
for(const n of [1000,2000,4000,8000,16000]){
  p.textContent='a '.repeat(n);p.style.width=(n*.6)+'px'; const rows=[];
  for(let repeat=0;repeat<3;repeat++) for(const mode of ['auto','balance']){
    p.style.textWrapStyle=mode; const start=performance.now(); const height=p.offsetHeight;
    rows.push({repeat,mode,milliseconds:performance.now()-start,height});
  }
  result.cases.push({n,rows});
}
result.font=getComputedStyle(p).font;return result;
"""
records=[]
builds={v:json.loads((OUT/(v+'-build.json')).read_text()) for v in ['baseline','balance']}
for build in builds.values():
    assert hashlib.sha256(Path(build['binary']).read_bytes()).hexdigest()==build['binary_sha256']
for round in range(3):
    for variant in (['baseline','balance'] if round%2==0 else ['balance','baseline']):
        build=builds[variant]
        with Browser(build['binary'],args=['--single-process','--pref=layout_css_text_wrap_style_enabled=true'],log=OUT/f'balance-scaling-{variant}-{round}.log') as browser:
            result=browser.run(SCRIPT,timeout=30)
        assert result['supported'] is True
        assert all(row['height']==4 for case in result['cases'] for row in case['rows'])
        records.append({'variant':variant,'round':round,'result':result})
summary=[]
for n in [1000,2000,4000,8000,16000]:
    medians={}
    for variant in ['baseline','balance']:
        for mode in ['auto','balance']:
            values=[row['milliseconds'] for rec in records if rec['variant']==variant for case in rec['result']['cases'] if case['n']==n for row in case['rows'] if row['mode']==mode and row['repeat']>0]
            medians[variant+'_'+mode+'_median_ms']=statistics.median(values)
    summary.append({'segments_approx_words':n,**medians})
report={'scope':'Same-source active baseline versus independent unlanded balancing draft. Bounded16000-word maximum;3 fresh browser rounds with alternating build order;3 auto/balance repetitions, first per-case sample excluded from timing summary.','prefs':{'layout_css_text_wrap_style_enabled':True},'experimental_web_platform_features':True,'process_mode':'single-process','script_timeout_seconds':30,'sources':{v:{'binary_sha256':b['binary_sha256'],'source_tree':b['source_trees']['servo']} for v,b in builds.items()},'script_sha256':hashlib.sha256(SCRIPT.encode()).hexdigest(),'all_supported':True,'all_heights_equal_two_lines':True,'summary':summary,'runs':records}
(OUT/'balance-scaling-pair.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(summary,indent=2))
