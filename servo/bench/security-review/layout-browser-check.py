import sys,json,pathlib,tempfile
sys.path.insert(0,'scripts')
original_temporary = tempfile.TemporaryDirectory
tempfile.TemporaryDirectory = lambda **kwargs: original_temporary(**{k:v for k,v in kwargs.items() if k!='ignore_cleanup_errors'})
from servo_browser import Browser
out=pathlib.Path('.runs/security-review-2026-12-26')
binary=sys.argv[1] if len(sys.argv)>1 else '.runs/sites-safari/b7/servo/target/release/navigationcanceling-rtc'
label=sys.argv[2] if len(sys.argv)>2 else 'layout-browser'
script='''const p=document.createElement('p');p.style='font:1px monospace;line-height:2px;white-space:normal;text-wrap-style:balance';document.body.append(p);
const result={supported:CSS.supports('text-wrap-style','balance'),cases:[]};
for(const n of [1000,2000,4000,8000,16000]){p.textContent='a '.repeat(n);p.style.width=(n*.6)+'px';let rows=[];for(const mode of ['auto','balance','auto','balance']){p.style.textWrapStyle=mode;let start=performance.now();let height=p.offsetHeight;rows.push({mode,ms:performance.now()-start,height});}result.cases.push({n,rows});}return result;'''
with Browser(binary,log=out/(label+'.log')) as b:
 result=b.run(script,timeout=30)
 print(json.dumps(result,indent=2));(out/(label+'.json')).write_text(json.dumps(result,indent=2)+'\n')
