"""Bounded baseline-only controls for image-partition compositing differences."""
import argparse,base64,fcntl,hashlib,importlib.util,json,os,sys
from pathlib import Path
from urllib.parse import urlencode
from PIL import Image
from collections import Counter
HERE=Path(__file__).resolve().parent
WORK=HERE.parent
spec=importlib.util.spec_from_file_location('label_probe',WORK/'bench-draft/run.py')
probe=importlib.util.module_from_spec(spec);spec.loader.exec_module(probe)
sys.path.insert(0,str(WORK/'repo/scripts'))
import servo_browser
from replay_servo import process_flags
servo_browser.WINDOW=(1000,750)
CASES=[('nested-1',1,1,7.3,'nested'),('nested-2-overlap',2,1,7.3,'nested'),('nested-2-separated',2,1,20,'nested'),('nested-10-one-row',10,10,7.3,'nested'),('bidi-2-overlap',2,1,7.3,'bidi'),('bidi-2-separated',2,1,20,'bidi'),('nested-20-overlap',20,10,7.3,'nested'),('nested-20-separated',20,10,20,'nested')]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def detail(a,b):
 import io
 left,right=[Image.open(io.BytesIO(v)).convert('RGB') for v in [a,b]]
 out=probe.pixels(a,b); deltas=[]; rows=Counter()
 for y in range(left.height):
  for x in range(left.width):
   v,w=left.getpixel((x,y)),right.getpixel((x,y))
   if v!=w: deltas.extend(abs(i-j) for i,j in zip(v,w));rows[y]+=1
 out.update(max_channel_delta=max(deltas,default=0),row_counts=dict(rows));return out
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--cases');p.add_argument('--binary',type=Path,default=WORK/'target/release/labels-before-optimized');p.add_argument('--identity',type=Path,default=WORK/'labels-before-build.json');args=p.parse_args()
out=args.out.resolve();out.mkdir(parents=True,exist_ok=False);binary=args.binary.resolve()
identity=json.loads(args.identity.read_text());assert sha(binary)==identity['sha256']
record={'build':identity,'binary_sha256':sha(binary),'fixture_sha256':sha(HERE/'minimal.html'),'runner_sha256':sha(Path(__file__)),'helper_sha256':sha(WORK/'bench-draft/run.py'),'cases':[]}
for name,n,cols,gap,variant in CASES:
 if args.cases and name not in args.cases.split(','):continue
 case=out/name;case.mkdir()
 for folder in ['tmp','cache','config','data']:(case/folder).mkdir()
 env={f'XDG_{key}_HOME':str(case/folder) for key,folder in [('CACHE','cache'),('CONFIG','config'),('DATA','data')]}
 params={'n':n,'cols':cols,'gap':gap,'variant':variant}
 log=case/'browser.log';captures=[]
 with probe.temporary_alias(case/'tmp') as short_tmp,open('/private/tmp/skim-perf-native-work.lock','a') as lock:
  env['TMPDIR']=str(short_tmp);print('waiting native lock: '+name,flush=True);fcntl.flock(lock,fcntl.LOCK_EX)
  flags=[*process_flags(binary,True),'--device-pixel-ratio=1','--pref=layout_svg_direct_drawing_enabled=true','--pref=layout_svg_direct_drawing_log_enabled=true']
  with servo_browser.Browser(binary,args=flags,log=log,env=env) as browser:
   def visit(values):
    browser.call('POST','/url',{'url':(HERE/'minimal.html').as_uri()+'?'+urlencode(values)})
    assert browser.run('return window.ready === true')
   def shot(filename):
    data=base64.b64decode(browser.call('GET','/screenshot'));(case/filename).write_bytes(data);return data
   visit(params);shot('initial.png')
   for i,state in enumerate([1,0,1],1):
    start=log.stat().st_size;browser.run('return change(arguments[0])',state);png=shot(f'update-{i}.png');end=log.stat().st_size
    captures.append((i,state,png,browser.run('return geometry()'),[start,end]))
   fresh={}
   for state in [0,1]:
    browser.call('POST','/url',{'url':'about:blank'});visit({**params,'fresh':1,'state':state});fresh[state]=(shot(f'fresh-{state}.png'),browser.run('return geometry()'))
 raw=log.read_bytes();rows=[]
 for i,state,png,geometry,(start,end) in captures:
  row={'change':i,'state':state,'pixels':detail(png,fresh[state][0]),'geometry_equal':geometry==fresh[state][1],'preparation':probe.preparation_lines(raw[start:end].decode(errors='replace'))};rows.append(row)
 entry={'name':name,'params':params,'changes':rows};record['cases'].append(entry)
 (out/'results.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(entry),flush=True)
