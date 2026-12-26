from pathlib import Path
import datetime,gzip,hashlib,io,json,shutil,tarfile
src=Path('/private/tmp/servo-security-main3177-validation');diag=Path('/private/tmp/servo-security-main3177-lock-diagnostic');build=Path('/private/tmp/servo-security-reconcile-3110/build');repo=Path('/private/tmp/servo-security-reconcile-3177/repo');out=repo/'servo/results/security-integration/current3177';out.mkdir(parents=True,exist_ok=False)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_text())
a=read(src/'pair-review.json');assert a['source_trees']['current3177']['servo']=='63710f3c935cc9483ebf0b3edbb4ca479d4953d8';assert a['source_trees']['current3177-combined']['servo']=='823fa51268a3da15a1d11cf840a25d3e70a760a0'
assert sum(x['before'] for x in a['custom'])==1222;assert sum(x['after'] for x in a['custom'])==1552;assert all(x['after']==x['total'] for x in a['custom']);assert all(all(not c['before'] and c['after'] for c in x['changes']) for x in a['custom'])
for name,expected in read(src/'handoff-files.json').items():assert sha((src/name).read_bytes())==expected,name
verified=[]
def verify_refs(x):
 if isinstance(x,dict):
  if isinstance(x.get('path'),str) and isinstance(x.get('sha256'),str) and x['path'].startswith(str(src)+'/'):
   path=Path(x['path']);assert sha(path.read_bytes())==x['sha256'],path;verified.append(str(path))
  for v in x.values():verify_refs(v)
 elif isinstance(x,list):
  for v in x:verify_refs(v)
verify_refs(a)
files={}
for root,prefix in [(src/'runtime','validation/runtime'),(src/'inputs','validation/inputs'),(src/'preflight','validation/preflight'),(diag,'startup-diagnostic')]:
 for p in root.rglob('*'):
  if p.is_file() and '__pycache__' not in p.parts:
   assert not p.is_symlink();files[p]=prefix+'/'+str(p.relative_to(root))
for p in src.iterdir():
 if p.is_file():files[p]='validation/'+p.name
for variant in ['current3177','current3177-combined']:
 p=src/'prepared'/variant/'plan.json';files[p]='validation/prepared/'+variant+'/plan.json'
 for suite in ['policy173','isolation-multi1']:
  p=src/'prepared'/variant/suite/'urls.txt';files[p]='validation/prepared/'+variant+'/'+suite+'/urls.txt'
# Preserve original baseline startup failure alongside its separate classification; do not replace it with repeats.
original=Path(read(diag/'classification.json')['original_result']['tabs_json']);assert sha(original.read_bytes())==read(diag/'classification.json')['original_result']['sha256'];files[original]='startup-diagnostic/original-full-baseline-tabs.json'
manifest={};buf=io.BytesIO()
with tarfile.open(fileobj=buf,mode='w') as tar:
 for p,name in sorted(files.items(),key=lambda item:item[1]):
  b=p.read_bytes();info=tarfile.TarInfo(name);info.size=len(b);info.mode=p.stat().st_mode & 0o777;info.mtime=0;tar.addfile(info,io.BytesIO(b));manifest[name]={'original_path':str(p),'sha256':sha(b),'bytes':len(b)}
archive=out/'core-evidence.tar.gz';archive.write_bytes(gzip.compress(buf.getvalue(),mtime=0))
with tarfile.open(archive) as tar:
 assert set(tar.getnames())==set(manifest)
 for member in tar:
  b=tar.extractfile(member).read();assert sha(b)==manifest[member.name]['sha256'];assert sha(Path(manifest[member.name]['original_path']).read_bytes())==manifest[member.name]['sha256']
for name in ['pair-review.json','baseline-review.json','fixture-freeze.json','fixture-import-addendum.json','selection.json','custom-input-compatibility.json','csp-disabled-input-compatibility.json']:
 shutil.copy2(src/name,out/name)
(out/'build').mkdir();build_records={}
for name in ['current3177-build.json','current3177-combined-build.json','current3177-crown.json']:
 p=build/name;record=read(p);assert record['status']=='complete' and record['exit_code']==0 and record['source_postcheck']=='pass';assert record['source_trees']==a['source_trees'][record['variant']]
 if 'binary_sha256' in record:assert record['binary_sha256']==a['binary_sha256'][record['variant']]
 shutil.copy2(p,out/'build'/name);log=p.with_suffix('.log');b=log.read_bytes();(out/'build'/(log.name+'.gz')).write_bytes(gzip.compress(b,mtime=0));build_records[name]={'original_path':str(p),'sha256':sha(p.read_bytes()),'raw_log_sha256':sha(b),'source_trees':record['source_trees'],'status':record['status']}
shutil.copy2(diag/'classification.json',out/'baseline-startup-classification.json');shutil.copy2(diag/'orphan-process-observation.json',out/'baseline-orphan-process-observation.json')
packet={'scope':'Fresh exact3177 paired core/custom and supplemental evidence; candidate rooting, policy WPT, mode matrix and sanitizers are separate gates.','packaged_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'variants':a['variants'],'source_trees':a['source_trees'],'binary_sha256':a['binary_sha256'],'archive':archive.name,'archive_sha256':sha(archive.read_bytes()),'archive_bytes':archive.stat().st_size,'member_count':len(manifest),'members':manifest,'build_records':build_records,'review_reference_hashes_rechecked':len(verified),'omitted':'Staged binaries, copied resources, duplicate WPT manifest and Python bytecode; source/binary/resource identities remain in exact records. Candidate Crown has no completed record in this packet.','original_absolute_paths':'Preserved unchanged in source records; members maps each portable archived path back to its original path and byte hash.'};(out/'archive.json').write_text(json.dumps(packet,indent=2)+'\n')
gates={'captured_at':packet['packaged_at'],'core_pair':'passed;1222 to1552 matched custom assertions, no lost pass or missing cases','baseline_crown':'complete,exit0,source_postcheck pass','candidate_crown':read(build/'current3177-combined-crown.json')['status'],'policy173':'pending separate reviewed packet','isolation_multiprocess1':'pending separate reviewed packet','full404_and_tabs':'candidate running; original baseline51/52 preserved with AddrInUse classification and separate12/12 bounded repeats','sanitizers':'owned separately; no pass inferred here','active_pins_changed':False};(out/'gates-at-core-packaging.json').write_text(json.dumps(gates,indent=2)+'\n');print(json.dumps({'archive':str(archive),'sha256':packet['archive_sha256'],'bytes':packet['archive_bytes'],'members':len(manifest),'refs_verified':len(verified),'candidate_crown':gates['candidate_crown']}))
