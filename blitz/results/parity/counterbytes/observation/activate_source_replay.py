"""Source-only normal replay with bounded archive-verified crate retrieval."""
import hashlib,json,os,pathlib,shutil,sys,tarfile,tomllib
R=pathlib.Path('/private/tmp/servo-security-counter-replay')
REPO=pathlib.Path('/private/tmp/servo-security-reconcile-3110/repo')
sys.path.insert(0,str(REPO/'scripts'))
os.environ['GIT_ALTERNATE_OBJECT_DIRECTORIES']=str(R/'historical-experiment/.git/objects')
os.environ['GIT_NO_LAZY_FETCH']='1'
import setup
setup.CACHE=R/'cache'
archives={}
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def copy_verified_crate(engine,name,version,dest):
    packages=tomllib.loads((engine/'Cargo.lock').read_text())['package']
    package=next(p for p in packages if p['name']==name and p['version']==version)
    source=pathlib.Path('/Users/jonathankingston/.cargo/registry/cache/index.crates.io-1949cf8c6b5b557f')/f'{name}-{version}.crate'
    assert package['source']=='registry+https://github.com/rust-lang/crates.io-index'
    assert digest(source)==package['checksum']
    dest.mkdir(parents=True)
    prefix=f'{name}-{version}/'
    with tarfile.open(source) as archive:
        for item in archive:
            assert item.name.startswith(prefix) and item.isfile(),item.name
            relative=pathlib.PurePosixPath(item.name[len(prefix):]);assert not relative.is_absolute() and '..' not in relative.parts
            path=dest.joinpath(*relative.parts);path.parent.mkdir(parents=True,exist_ok=True)
            with archive.extractfile(item) as stream:path.write_bytes(stream.read())
            path.chmod(item.mode & 0o777)
    archives[name]={'version':version,'archive':str(source),'archive_sha256':digest(source),'locked_checksum':package['checksum'],'destination':str(dest),'files':{str(p.relative_to(dest)):digest(p) for p in sorted(dest.rglob('*')) if p.is_file()},'cargo_marker':'Not needed for source replay; historical .cargo-ok excluded by measured inventory rule.'}
setup.copy_crate=copy_verified_crate
import replay_parity
out=pathlib.Path('/private/tmp/servo-security-reconcile-3110/counter-activation-workspace');assert not out.exists();out.mkdir()
inputs={}
for parent in ['scripts','blitz/patches','stylo/patches','taffy/patches']:
 for p in sorted((REPO/parent).rglob('*')):
  if p.is_file() and '__pycache__' not in p.parts:inputs[str(p.relative_to(REPO))]=digest(p)
for p in sorted((REPO/'blitz/results').rglob('*.csv')):inputs[str(p.relative_to(REPO))]=digest(p)
replay_parity.replay(out,'counterbytes',False,False)
expected={'blitz':'4804b27416a867c544d0bab35a6cbc9d80fe770e','stylo':'fd81a01dc3cfe989119789628e4f1dfa24c39cbe','taffy':'d3dfe786c4bfdc987f84bfff21893d998a435b2b'}
actual={name:setup.git(out/name,'write-tree') for name in expected};assert actual==expected,(actual,expected)
assert all(digest(REPO/path)==sha for path,sha in inputs.items())
proof={'scope':'Source-only normal replay through counterbytes; no build or engine tests run. Normal replay functions unchanged. Only source retrieval uses bounded checksum-verified archives instead of cargo metadata.','source_repo':str(REPO),'source_repo_revision':setup.git(REPO,'rev-parse','HEAD'),'workspace':str(out),'expected_trees':expected,'actual_trees':actual,'archives':archives,'input_sha256':inputs,'inputs_postcheck':'pass','historical_experiment_commit':'9308f3d6ee47477c13f52f996d8a025b25218ff6','dependency_tree_scope':'Partial Git overlays; complete crate bytes separately enumerated against locked checksum archives.'}
(REPO/'blitz/results/parity/counterbytes/activation-replay.json').write_text(json.dumps(proof,indent=2)+'\n')

print(json.dumps({'complete':True,'trees':actual,'proof':str(REPO/'blitz/results/parity/counterbytes/activation-replay.json')}),flush=True)
