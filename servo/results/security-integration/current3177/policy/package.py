from pathlib import Path
import datetime,gzip,hashlib,io,json,shutil,tarfile
src=Path('/private/tmp/servo-security-main3177-validation/policy-pristine-v2');repo=Path('/private/tmp/servo-security-reconcile-3177/repo');out=repo/'servo/results/security-integration/current3177/policy';out.mkdir(parents=True,exist_ok=False)
def digest(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(Path(p).read_text())
a=read(src/'comparison.json');prep=read(src/'preparation.json');driver=read(src/'driver.json');notes=read(src/'review-notes.json');assert driver['status']=='complete' and len(driver['runs'])==4 and all(x['exit_code']==0 for x in driver['runs']);assert not a['suites']['policy173']['lost_passes'] and not a['suites']['policy173']['inventory_changes'];assert len(a['suites']['policy173']['status_changes'])==2;assert all(x['before']['status']=='FAIL' and x['after']['status']=='PASS' for x in a['suites']['policy173']['status_changes']);assert a['suites']['isolation-multi1']['subtest_status_counts']==[{'PASS':4},{'PASS':4}];assert not a['suites']['isolation-multi1']['status_changes'];assert digest(src/'comparison.json')==notes['comparison']['sha256']
files={p:str(p.relative_to(src)) for p in src.iterdir() if p.is_file()}
for variant in ['current3177','current3177-combined']:
 p=src/variant/'plan.json';files[p]=variant+'/plan.json'
 for suite in ['policy173','isolation-multi1']:
  for p in (src/variant/suite).iterdir():
   if p.is_file():files[p]=str(p.relative_to(src))
for n in ['run_prepared_wpt_v2.py','prepare_endpoint.py','selection.json','policy-173.txt','isolation-multiprocess-1.txt']:
 p=src.parent/n;files[p]='drivers/'+n
assert digest(src.parent/'run_prepared_wpt_v2.py')==driver['wrapper_sha256'];assert digest(src/'run_pair.py')==driver['driver_sha256'];assert digest(src/'review_pair.py')==a['reviewer_sha256']
for original,sha in prep['original_records'].items():
 p=Path(original);assert original.startswith('/private/tmp/') and digest(p)==sha;files[p]='original-setup-attempt/'+str(p.relative_to(src.parent))
refs=[]
def check_refs(x):
 if isinstance(x,dict):
  if isinstance(x.get('path'),str) and isinstance(x.get('sha256'),str):
   p=Path(x['path']);assert str(p).startswith('/private/tmp/');assert digest(p)==x['sha256'];refs.append(str(p))
  for v in x.values():check_refs(v)
 elif isinstance(x,list):
  for v in x:check_refs(v)
check_refs(a);check_refs(prep);check_refs(notes)
manifest={};archive=out/'evidence.tar.gz'
with archive.open('wb') as raw,gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0) as zipped,tarfile.open(fileobj=zipped,mode='w|') as tar:
 for p,name in sorted(files.items(),key=lambda item:item[1]):
  assert not p.is_symlink();b=p.read_bytes();info=tarfile.TarInfo(name);info.size=len(b);info.mode=p.stat().st_mode & 0o777;info.mtime=0;tar.addfile(info,io.BytesIO(b));manifest[name]={'original_path':str(p),'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
with tarfile.open(archive) as tar:
 assert set(tar.getnames())==set(manifest)
 for member in tar:
  assert hashlib.sha256(tar.extractfile(member).read()).hexdigest()==manifest[member.name]['sha256'];assert digest(manifest[member.name]['original_path'])==manifest[member.name]['sha256']
for name in ['preparation.json','driver.json','comparison.json','review-notes.json']:shutil.copy2(src/name,out/name)
packet={'scope':'Fresh exact3177 policy173 and explicit1-page multiprocess isolation pair; original setup-only rejection preserved.','packaged_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'archive':archive.name,'archive_sha256':digest(archive),'archive_bytes':archive.stat().st_size,'member_count':len(manifest),'members':manifest,'references_rehashed':len(refs),'source_trees':a['suites']['policy173']['source_trees'],'binary_sha256':a['suites']['policy173']['binary_sha256'],'omitted':'Staged binaries/resources and duplicate manifests; exact source/harness/input/resource identities and pre/postchecks remain in the records. Frozen common runner inputs are also preserved in ../core-evidence.tar.gz and ../modes/evidence.tar.gz.','active_pins_changed':False};(out/'packet.json').write_text(json.dumps(packet,indent=2)+'\n');print(json.dumps({'archive_sha256':packet['archive_sha256'],'bytes':packet['archive_bytes'],'members':len(manifest),'references':len(refs)}))
