"""Run frozen select and balance relayout supplements on exact saved3110 builds."""
import argparse,hashlib,importlib.util,json,os,shutil,subprocess,sys,time
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parent
REPO=ROOT/'repo'
OUT=ROOT/'supplemental-runs-corrected'
PYTHON='/Users/jonathankingston/.local/bin/python3.11'
def read(p):return json.loads(p.read_text())
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def require(x,msg):
 if not x:raise ValueError(msg)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('variant',choices=['current3110-corrected']);ap.add_argument('suite',choices=['select','relayout']);args=ap.parse_args()
 helper=REPO/'servo/bench/security-fixes/run.py';spec=importlib.util.spec_from_file_location('supplement_security_run',helper);run=importlib.util.module_from_spec(spec);spec.loader.exec_module(run)
 record=ROOT/'build'/f'{args.variant}-build.json';require(read(record)['status']=='complete','Build not complete')
 opts=SimpleNamespace(record=record,resources=None,source_repo=Path(read(Path(read(record)['providers_file']))['sources']['servo']['repository']));build,binary,resources=run.verify_build(opts)
 require(build['source_trees']==read(ROOT/f'trees-{args.variant}.json'),'Source manifest differs')
 out=OUT/args.variant/args.suite;require(not out.exists(),'Use fresh output');out.mkdir(parents=True)
 shutil.copyfile(record,out/'build-record.json');write(out/'resources-verification.json',resources)
 inputs=[Path(__file__),helper,REPO/'scripts/servo_browser.py']
 if args.suite=='select':
  runner=REPO/'servo/bench/selecttextrestore/check.py';fixtures=runner.parent/'fixtures';inputs += [runner,*sorted(fixtures.iterdir())]
  command=[PYTHON,str(runner),'--build-record',str(record),'--output',str(out/'results.json')]
  preference={}
 else:
  runner=REPO/'servo/bench/balancework/relayout/run_corpus.py';corpuspath=runner.parent/'corpus.json';corpus=read(corpuspath);require(len(corpus['cases'])==16,'Wrong corpus count');inputs += [runner,corpuspath,REPO/'scripts/servo_fuzz.py',REPO/'scripts/servo_flags.py'] if (REPO/'scripts/servo_flags.py').exists() else [runner,corpuspath,REPO/'scripts/servo_fuzz.py']
  for case in corpus['cases']:
   p=corpuspath.parent/case['path'];require(digest(p)==case['sha256'],'Changed fixture: '+case['name']);inputs.append(p)
  command=[PYTHON,str(runner),'--binary',str(binary),'--label',args.variant,'--experiment-repo',str(REPO),'--corpus',str(corpuspath),'--out',str(out/'run')]
  preference={'layout_css_text_wrap_style_enabled':True}
 snapshots={};(out/'inputs').mkdir()
 for i,p in enumerate(inputs):
  target=out/'inputs'/str(i);shutil.copyfile(p,target);snapshots[str(p)]=str(target.relative_to(out))
 provenance={'variant':args.variant,'suite':args.suite,'build_record_sha256':digest(record),'binary':str(binary),'binary_sha256':build['binary_sha256'],'source_trees':build['source_trees'],'preferences':preference,'argv':command,'python':PYTHON,'input_sha256':{str(p):digest(p) for p in inputs},'snapshots':snapshots,'started_at_unix':time.time(),'status':'running'};write(out/'provenance.json',provenance)
 with (out/'runner.log').open('wb') as log:
  code=subprocess.run(command,cwd=REPO,stdout=log,stderr=subprocess.STDOUT,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','UV_OFFLINE':'true'}).returncode
 provenance['exit_code']=code;provenance['finished_at_unix']=time.time();provenance['binary_postcheck']=digest(binary)==build['binary_sha256'];provenance['inputs_postcheck']=all(digest(Path(p))==h for p,h in provenance['input_sha256'].items());provenance['resources_postcheck']=run.verify_build(opts)[2]['files']==resources['files']
 result_path=out/'results.json' if args.suite=='select' else out/'run/summary.json'
 if not result_path.is_file():
  provenance.update(status='incomplete',complete=False,error='Runner produced no completed results');write(out/'provenance.json',provenance);raise ValueError('Runner produced no completed results; inspect runner.log')
 if args.suite=='select':
  result=read(out/'results.json');require(result['source_trees']==build['source_trees'] and result['binary_sha256']==build['binary_sha256'],'Result source differs')
  complete=True
  for name,n in [('selecttext.js',49),('tabletext.js',56)]:
   suite=result[name];require(suite['total']==len(suite['results'])==n and all(isinstance(x.get('pass'),bool) for x in suite['results']),'Incomplete '+name);require(suite['passed']==sum(x['pass'] for x in suite['results']),'Incorrect '+name+' count')
  expected=int(not(result['minimal']['pass'] and all(result[n]['passed']==result[n]['total'] for n in ['selecttext.js','tabletext.js'])));require(code==expected,'Unexpected suite exit')
  provenance['result_sha256']=digest(out/'results.json');provenance['outcomes']={n:{k:result[n][k] for k in ['passed','total']} for n in ['selecttext.js','tabletext.js']};provenance['minimal_pass']=result['minimal']['pass']
 else:
  summary=read(out/'run/summary.json');complete=summary['completed_cases']==16 and not summary['coverage']['missing'] and not summary['coverage']['duplicates'];rows=[json.loads(l) for l in (out/'run/runs.jsonl').read_text().splitlines()];require(len(rows)==16,'Missing relayout outcomes');require(all(x.get('balance_style_observed')=='balance' for x in rows if x['category']=='balance-targeted'),'Balance preference not observed');require(code==int(summary['status']!='PASS'),'Unexpected relayout exit');provenance['result_sha256']=digest(out/'run/summary.json');provenance['outcomes']=summary['outcomes']
 provenance['complete']=complete;provenance['status']='complete' if complete else 'incomplete';write(out/'provenance.json',provenance);require(complete and all(provenance[k] for k in ['binary_postcheck','inputs_postcheck','resources_postcheck']),'Incomplete or altered input');print(json.dumps({k:provenance[k] for k in ['variant','suite','complete','outcomes','exit_code']}));return 0
if __name__=='__main__':raise SystemExit(main())
