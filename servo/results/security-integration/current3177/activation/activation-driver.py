from pathlib import Path
import hashlib,json,subprocess,sys,time,gzip
r=Path('/private/tmp/servo-security-reconcile-3177');repo=r/'repo';workspace=r/'landing-workspace';out=repo/'servo/results/security-integration/current3177/activation';out.mkdir(parents=True,exist_ok=False)
names=['cspadoption','csphandlerpositions','balancework','processlocaldelivery','closingwindowgroups','remotecloseauth','selecttextrestore'];pins_path=repo/'servo/pins.json';original=json.loads(pins_path.read_text());assert len(original['patches'])==3177 and original['patches'][-1]['name']=='serializedbodytypes'
expected=json.loads((r/'trees-current3177-combined.json').read_text());assert expected['servo']=='823fa51268a3da15a1d11cf840a25d3e70a760a0';old={x['name']:x for x in json.loads(Path('/private/tmp/servo-security-reconcile-3110/repo/servo/pins.json').read_text())['patches'][-8:]}
original_hash=hashlib.sha256(pins_path.read_bytes()).hexdigest();started=time.time();cmd=[sys.executable,str(repo/'scripts/land_servo.py'),'--out',str(workspace),*names]
with (out/'landing.log').open('w') as log:subprocess.run(cmd,cwd=repo,check=True,stdout=log,stderr=subprocess.STDOUT)
pins=json.loads(pins_path.read_text());assert pins['patches'][:3177]==original['patches'];assert [s['name'] for s in pins['patches'][-7:]]==names and pins['patches'][-1]['trees']==expected;assert pins['ipc-channel']=='aba4878996068605aef5f4861c6735394d8bf343'
for stage in pins['patches'][-7:]:
 assert not (repo/'servo/pending'/stage['name']).exists();assert stage['recorded_sources']==old[stage['name']]['recorded_sources']
for name,tree in expected.items():
 assert subprocess.check_output(['git','write-tree'],cwd=workspace/name,text=True).strip()==tree
 assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=workspace/name,text=True).strip()==pins[name]
 assert not subprocess.check_output(['git','diff','--name-only'],cwd=workspace/name)
 assert not subprocess.check_output(['git','ls-files','--others','--exclude-standard'],cwd=workspace/name)
sys.path.insert(0,str(repo/'scripts'));import servo_results,servo_score
inventory,_=servo_score.reference();rows=[]
for previous,stage in zip(pins['patches'][-8:],pins['patches'][-7:]):
 before,after=servo_results.load_pair(previous['name'],stage,inventory,repo/'servo/results/focused'/(stage['name']+'.json.gz'));rows.append({'stage':stage['name'],'focused_sha256':stage['focused_sha256'],'pages':len(before),'recorded_sources':stage['recorded_sources']})
assert servo_results.render()==(repo/'servo/results/focused.md').read_text();log=(out/'landing.log').read_bytes();(out/'landing.log.gz').write_bytes(gzip.compress(log,mtime=0));(out/'landing.log').unlink()
a={'status':'passed','method':'Unmodified normal land_servo.py, complete per-stage replay and full tree checks; prior measurements preserved with recorded_sources and separate fresh3177 runtime acceptance.','command':cmd,'started_at_unix':started,'finished_at_unix':time.time(),'original_stage':{'number':3177,'name':'serializedbodytypes','pins_sha256':original_hash},'final_stage':{'number':3184,'name':'selecttextrestore','pins_sha256':hashlib.sha256(pins_path.read_bytes()).hexdigest(),'source_trees':expected},'stage_reports':rows,'preserved_first3177_records':True,'all28_replayed_worktrees_verified':True,'all_focused_hashes_and_report_render_verified':True,'folded_stage':'nestedopenerlookup is incorporated into remotecloseauth; frozen3110 source and measurements remain archived','runtime_packet':'../runtime-gates.json','native_sanitizer_scope':'Separate; no pass inferred','raw_landing_log_sha256':hashlib.sha256(log).hexdigest()};(out/'replay.json').write_text(json.dumps(a,indent=2)+'\n');print(json.dumps({'status':'passed','stage':3184,'servo':expected['servo'],'sources':len(expected)}))
