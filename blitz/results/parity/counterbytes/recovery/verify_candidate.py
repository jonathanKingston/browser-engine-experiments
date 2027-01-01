"""Verify exact counter source checkpoints and complete archive-plus-overlay closure."""
import hashlib,json,os,pathlib,subprocess
R=pathlib.Path('/private/tmp/servo-security-counter-replay')
PACKET=pathlib.Path('/private/tmp/servo-security-counter-recovery/integration-packet')
BASE='a64656b7069d7145af8f53fd4f54a2bb93d12b78'
PATCH=PACKET/'blitz/patches/counterbytes/0001-representation-bytes.patch'
FIXTURE=PACKET/'engine-fixture/tests/blitz-tests/tests/counter_bytes.rs'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(repo,*args,env=None):return subprocess.check_output(['git','-C',str(repo),*map(str,args)],env=env).decode().strip()
def blob(raw):return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
assert sha(PATCH)=='fcd354c9c4d355bf9d00491d012cf093a52376cc8afd9ed69b7e2a2ce14200f1'
assert sha(FIXTURE)=='8c09adb11dfaf7f250c9ae666de525baf416b0070e53748fe8cff03384eef543'
source=R/'workspace/blitz';assert git(source,'write-tree')==BASE
candidate=R/'candidate-source/blitz'
if candidate.exists():
 assert git(candidate,'write-tree') in (BASE,'4804b27416a867c544d0bab35a6cbc9d80fe770e') and not git(candidate,'diff','--name-only')
else:
 candidate.mkdir(parents=True);git(candidate,'init','-q');(candidate/'.git/objects/info/alternates').write_text(str(source/'.git/objects')+'\n');git(candidate,'read-tree',BASE);git(candidate,'checkout-index','--all')
proof={'scope':'Fresh source-only reconstruction of exact previously recorded checkpoints. No engine tests, builds, sanitizer result, or historical raw evidence reconstructed.','patch_sha256':sha(PATCH),'fixture_sha256':sha(FIXTURE),'baseline':BASE,'partial_checkpoints':{}}
for label,option,expected in [('test_only','--include=tests/blitz-tests/tests/*','fbe0e9be84deb4301bebf69c98d1a927353c47d7'),('production_only','--exclude=tests/blitz-tests/tests/*','45a24ba33df90bcbdcda494f32379f7287539f5d')]:
 env=dict(os.environ,GIT_INDEX_FILE=str(R/f'{label}.index'));git(candidate,'read-tree',BASE,env=env);git(candidate,'apply','--cached','--whitespace=error-all',option,PATCH,env=env);git(candidate,'diff','--cached','--check',BASE,env=env);tree=git(candidate,'write-tree',env=env);assert tree==expected;proof['partial_checkpoints'][label]=tree
 git(candidate,'update-ref',f'refs/recovery/{label}',tree)
if git(candidate,'write-tree')==BASE:git(candidate,'apply','--index','--whitespace=error-all',PATCH)
git(candidate,'diff','--cached','--check',BASE);actual=git(candidate,'write-tree');assert actual=='4804b27416a867c544d0bab35a6cbc9d80fe770e';assert sha(candidate/'tests/blitz-tests/tests/counter_bytes.rs')==sha(FIXTURE);git(candidate,'update-ref','refs/recovery/candidate',actual)
proof['candidate']=actual;proof['candidate_source']=str(candidate);proof['baseline_source']=str(source)
full_inventory={};deps=json.loads((R/'dependency-base-archives.json').read_text());dep_proof={}
for name,archive in deps.items():
 repo=R/'workspace'/name
 prefix='style/' if name=='stylo' else ''
 archive_files={prefix+path:sha for path,sha in archive['files'].items()}
 entries={}
 for line in git(repo,'ls-files','--stage').splitlines():
  head,path=line.split('\t',1);mode,oid,stage=head.split();assert stage=='0';entries[path]=(mode,oid)
 actual_files={str(p.relative_to(repo)):p for p in repo.rglob('*') if p.is_file() and '.git' not in p.relative_to(repo).parts};expected_paths=set(archive_files)|set(entries);assert set(actual_files)==expected_paths
 for path,p in actual_files.items():
  if path in entries:assert blob(p.read_bytes())==entries[path][1],(name,path)
  else:assert sha(p)==archive_files[path],(name,path)
 full_inventory[name]={path:sha(p) for path,p in sorted(actual_files.items())}
 dep_proof[name]={'archive_sha256':archive['archive_sha256'],'overlay_tree':git(repo,'write-tree'),'archive_files':len(archive['files']),'tracked_overlay_files':len(entries),'complete_files':len(actual_files),'unpatched_archive_bytes_verified':len(set(actual_files)-set(entries)),'missing_files':[],'extra_files':[]}
for repo,label in [(source,'baseline'),(candidate,'candidate')]:
 entries=git(repo,'ls-files','--stage').splitlines()
 for line in entries:
  head,path=line.split('\t',1);mode,oid,stage=head.split();assert stage=='0'
  if mode=='160000':continue
  p=repo/path;raw=os.readlink(p).encode() if mode=='120000' else p.read_bytes();assert blob(raw)==oid,(label,path)
 proof[label+'_tracked_entries_verified']=len(entries)
 assert not git(repo,'diff','--name-only')
proof['complete_dependencies']=dep_proof
(R/'dependency-files.recovered.json').write_text(json.dumps(full_inventory,indent=2)+'\n')
proof['dependency_files']={'path':str(R/'dependency-files.recovered.json'),'sha256':sha(R/'dependency-files.recovered.json'),'origin':'New independently verified complete archive-plus-overlay inventory. Original measured inventory remains unavailable; do not label this as its recovered bytes.'}
(R/'candidate-source-verification.json').write_text(json.dumps(proof,indent=2)+'\n');print(json.dumps(proof,indent=2))
