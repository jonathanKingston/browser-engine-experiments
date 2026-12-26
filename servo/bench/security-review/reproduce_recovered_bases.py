"""Recreate the four recovered pending bases from exact historical patch bytes.

Example:
  python3 reproduce_recovered_bases.py --experiment-repo /path/to/experiments \
    --source servo=/path/to/servo --source taffy=/path/to/taffy --output /tmp/recovered

Source repos need their pinned upstream commit, or the recorded starting tree.
Only the output directory is modified. No network, metadata edits, or current-tree
substitution is used. If a starting tree is absent, its historical active prefix
is replayed from the pin and checked at every source-changing stage.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import tarfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--experiment-repo', type=Path, required=True)
parser.add_argument('--source', action='append', default=[], metavar='NAME=REPO')
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
ROOT = args.experiment_repo.resolve()
OUT = args.output.resolve()
OUT.mkdir(parents=True, exist_ok=True)
sources = dict(item.split('=', 1) for item in args.source)

def git(repo, *argv, **kwargs):
    return subprocess.run(['git', '-c', 'index.skipHash=true', '-C', str(repo), *argv],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kwargs)

recipes = [
    {'name':'attributenames', 'source':'servo',
     'commit':'c396e9a1beadc207c8be0ff3d76ba459401b3d8d', 'chain_target':'attributenames',
     'targets':['6721ec5f4c07c14e159165099d250c43fd1bc1fd']},
    {'name':'blocksbelowfloats-and-blocksbesidefloats', 'source':'servo',
     'commit':'ce36d78ab32cffd82ddae72515225cd88485e531', 'active_base':'__tip__',
     'pending':['blockrebuild','blocksbelowfloats'],
     'targets':['761e7707ff3b752c57274f693402fe68fd53e7ef','603933de2bc846f0a11be58273475b4571582a0a'],
     'note':'The exact child bases are produced by blockrebuild on the historical active tip. '
            'This differs from blockrebuild metadata declaring the earlier hyphensproperty base; '
            'the alternate historical input is explicit and no current input is used.'},
    {'name':'gridcontentbaseline-taffy', 'source':'taffy',
     'commit':'e5b8ee71ce358fdfadc2f4938549c0a231ec9fb2', 'chain_target':'swashsupports',
     'targets':['2777da5221b5c927606e6036e63a380eae85bcc8']},
]
results = []
for recipe in recipes:
    source, commit = recipe['source'], recipe['commit']
    if source not in sources:
        raise SystemExit('Missing --source ' + source + '=REPO')
    upstream = Path(sources[source]).resolve()
    common = git(upstream, 'rev-parse', '--git-common-dir', text=True)
    if common.returncode:
        raise RuntimeError(common.stderr)
    objects = (upstream / common.stdout.strip() / 'objects').resolve()
    repo = OUT / recipe['name']
    repo.mkdir(exist_ok=True)
    subprocess.run(['git','init','--quiet',str(repo)],check=True)
    (repo/'.git/objects/info/alternates').write_text(str(objects)+'\n')
    env = {**os.environ,'GIT_INDEX_FILE':str(repo/'reproduction.index')}
    raw = git(ROOT, 'archive', commit, 'servo/pins.json', 'servo/patches', 'servo/pending')
    if raw.returncode:
        raise RuntimeError(raw.stderr.decode())
    with tarfile.open(fileobj=io.BytesIO(raw.stdout)) as tar:
        files = {m.name:tar.extractfile(m).read() for m in tar.getmembers() if m.isfile()}
    pins = json.loads(files['servo/pins.json'])
    metadata = {Path(p).parent.name:json.loads(b) for p,b in files.items()
                if p.startswith('servo/pending/') and p.endswith('/stage.json')}
    if 'chain_target' in recipe:
        name, chain = recipe['chain_target'], []
        while name in metadata:
            chain.append(name)
            name = metadata[name]['after']
        base_name = name
        pending = list(reversed(chain))
    else:
        base_name = pins['patches'][-1]['name'] if recipe['active_base']=='__tip__' else recipe['active_base']
        pending = recipe['pending']
    base_position = next(i for i,s in enumerate(pins['patches']) if s['name']==base_name)
    active = pins['patches'][:base_position+1]
    start = active[-1]['trees'][source]
    record = {**recipe, 'source_pin':pins[source], 'starting_stage':base_name,
              'starting_tree':start, 'transitions':[], 'recovered_targets':[]}

    def apply(path, expected, stage, kind):
        before = git(repo,'write-tree',env=env,text=True).stdout.strip()
        patch = files[path]
        check = git(repo,'apply','--cached','--whitespace=error-all','-',input=patch,env=env)
        if check.returncode:
            raise RuntimeError(stage+': '+check.stderr.decode())
        after = git(repo,'write-tree',env=env,text=True).stdout.strip()
        transition = {'commit':commit,'path':path,'patch_sha256':hashlib.sha256(patch).hexdigest(),
                      'stage':stage,'kind':kind,'before':before,'after':after,'recorded_after':expected,
                      'recorded_after_matches':after==expected}
        record['transitions'].append(transition)
        return after

    if git(repo,'cat-file','-e',start+'^{tree}').returncode:
        check = git(repo,'read-tree',pins[source],env=env)
        if check.returncode:
            raise RuntimeError('Pinned source commit unavailable: '+pins[source])
        for stage in active:
            if source in stage['files']:
                after = apply('servo/'+stage['files'][source],stage['trees'][source],stage['name'],'active')
                if after!=stage['trees'][source]:
                    raise RuntimeError('Historical active prefix drift at '+stage['name'])
        if git(repo,'write-tree',env=env,text=True).stdout.strip()!=start:
            raise RuntimeError('Starting tree was not reproduced')
        record['starting_tree_method']='replayed historical active prefix from source pin'
    else:
        git(repo,'read-tree',start,env=env)
        record['starting_tree_method']='existing exact recorded tree in supplied local source objects'
    for name in pending:
        path = 'servo/pending/'+name+'/'+source+'.patch'
        if path not in files:
            continue
        after = apply(path,metadata[name]['trees'][source],name,'pending')
        if after in recipe['targets']:
            record['recovered_targets'].append(after)
            print('EXACT',source,after,commit,name,flush=True)
        if set(record['recovered_targets'])==set(recipe['targets']):
            break
    record['all_targets_reproduced']=set(record['recovered_targets'])==set(recipe['targets'])
    results.append(record)
    if not record['all_targets_reproduced']:
        raise RuntimeError('Failed to recreate requested trees: '+recipe['name'])
(OUT/'reproduction-results.json').write_text(json.dumps(results,indent=2)+'\n')
print('PASS: four exact pending base trees reproduced',flush=True)
