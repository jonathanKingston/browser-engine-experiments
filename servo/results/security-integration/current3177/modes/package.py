from pathlib import Path
import datetime,gzip,hashlib,io,json,shutil,tarfile
src=Path('/private/tmp/servo-security-main3177-modes');repo=Path('/private/tmp/servo-security-reconcile-3177/repo');out=repo/'servo/results/security-integration/current3177/modes';out.mkdir(parents=True,exist_ok=True);assert not any(out.iterdir())
def digest(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(Path(p).read_text())
a=read(src/'main3177-to-candidate-comparison.json');driver=read(src/'run-driver.json');assert driver['status']=='complete' and driver['input_compatibility_postcheck'];assert digest(src/'compare_pair.py')==driver['driver_sha256'];reference=Path('/private/tmp/servo-security-nested-opener-modes/compare_final.py');assert digest(reference)==driver['reference_comparator_sha256']
assert not a['persistent_changes'] and not a['unstable_rows'];assert all(not x for x in a['run_changes'].values());assert a['summary']['tabs_accepted']=={'baseline':51,'candidate':52};assert len(a['tab_changes'])==1 and a['tab_changes'][0]['name']=='locks-after-redirect'
expected={'baseline':'63710f3c935cc9483ebf0b3edbb4ca479d4953d8','candidate':'823fa51268a3da15a1d11cf840a25d3e70a760a0'};proof_checks=0
for endpoint in expected:
 assert a['endpoints'][endpoint]['source_trees']['servo']==expected[endpoint]
 for run in a['endpoints'][endpoint]['run_counts'].values():
  assert run['page_status_counts']=={'OK':392,'PASS':12};assert run['subtest_status_counts']=={'PASS':3141,'FAIL':118}
 proof=read(src/endpoint/'batch-proof.json')
 for path,sha in {**proof['inputs_sha256'],**proof['evidence_sha256']}.items():
  assert path.startswith('/private/tmp/') or path == '/Users/jonathankingston/.local/share/uv/python/cpython-3.11.16-macos-aarch64-none/bin/python3.11',path;assert digest(path)==sha,path;proof_checks+=1
 for run in ['single1','multi1','multi2','single2']:
  assert digest(src/endpoint/(run+'-report.json'))==a['endpoints'][endpoint]['run_counts'][run]['report_sha256']
assert digest(driver['baseline_startup_diagnostic'])==driver['baseline_startup_diagnostic_sha256']
files={}
for freeze,directory in [('input-freeze.json','inputs'),('candidate-input-freeze.json','candidate-inputs')]:
 for path,sha in read(src/freeze)['inputs_sha256'].items():
  p=src/directory/path;assert not p.is_symlink() and digest(p)==sha,path;files[p]=directory+'/'+path
for directory in ['baseline','candidate','preflight','candidate-preflight']:
 for p in (src/directory).iterdir():
  if p.is_file():files[p]=directory+'/'+p.name
for p in src.iterdir():
 if p.is_file():files[p]=p.name
files[reference]='comparison-reference/compare_final.py'
archive=out/'evidence.tar.gz';manifest={}
with archive.open('wb') as raw,gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0,compresslevel=6) as zipped,tarfile.open(fileobj=zipped,mode='w|') as tar:
 for p,name in sorted(files.items(),key=lambda item:item[1]):
  b=p.read_bytes();info=tarfile.TarInfo(name);info.size=len(b);info.mode=p.stat().st_mode & 0o777;info.mtime=0;tar.addfile(info,io.BytesIO(b));manifest[name]={'original_path':str(p),'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
with tarfile.open(archive) as tar:
 assert set(tar.getnames())==set(manifest)
 for member in tar:
  assert hashlib.sha256(tar.extractfile(member).read()).hexdigest()==manifest[member.name]['sha256'];assert digest(manifest[member.name]['original_path'])==manifest[member.name]['sha256']
for name in ['main3177-to-candidate-comparison.json','run-driver.json','input-freeze.json','candidate-input-freeze.json']:shutil.copy2(src/name,out/name)
record={'scope':'Fresh exact3177 full404 single/multiprocess matrix plus52 tabs; original baseline startup failure retained separately from engine outcomes.','packaged_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'archive':archive.name,'archive_sha256':digest(archive),'archive_bytes':archive.stat().st_size,'member_count':len(manifest),'members':manifest,'proof_entries_rehashed':proof_checks,'source_trees':{k:v['source_trees'] for k,v in a['endpoints'].items()},'binary_sha256':{k:v['binary_sha256'] for k,v in a['endpoints'].items()},'summary':a['summary'],'baseline_startup_classification':'../baseline-startup-classification.json and ../core-evidence.tar.gz','omitted':'Staged engine binaries, Python interpreter binary, copied resources and duplicate endpoint WPT manifests; both frozen input repositories and their pinned WPT manifests are retained. All original path references remain unchanged.','active_pins_changed':False};(out/'packet.json').write_text(json.dumps(record,indent=2)+'\n')
build=Path('/private/tmp/servo-security-reconcile-3110/build/current3177-combined-crown.json');c=read(build);assert c['status']=='complete' and c['exit_code']==0 and c['source_postcheck']=='pass';assert c['source_trees']==record['source_trees']['candidate'];shutil.copy2(build,out.parent/'build'/build.name);b=build.with_suffix('.log').read_bytes();(out.parent/'build'/(build.with_suffix('.log').name+'.gz')).write_bytes(gzip.compress(b,mtime=0));(out.parent/'candidate-crown-proof.json').write_text(json.dumps({'source_record':str(build),'record_sha256':digest(build),'raw_log_sha256':hashlib.sha256(b).hexdigest(),'status':'complete','exit_code':0,'source_postcheck':'pass','source_trees':c['source_trees'],'earlier_waiting_snapshot':'gates-at-core-packaging.json remains unchanged and historically scoped'},indent=2)+'\n');print(json.dumps({'archive_sha256':record['archive_sha256'],'bytes':record['archive_bytes'],'members':len(manifest),'proof_entries':proof_checks,'candidate_crown':'complete'}))
