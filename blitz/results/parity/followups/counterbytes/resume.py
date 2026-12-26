"""Resume the unchanged pair after a rejected renderer CLI argument."""
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

workspace = Path(__file__).resolve().parent
root = workspace.parents[1]
sys.path.insert(0, str(root / 'blitz/bench'))
import counter_bytes as cb

output = workspace / 'pair-2'
engine = workspace / 'blitz'
record = json.loads((output / 'validation.json').read_text())
assert not record.get('candidate_tree')
assert cb.sha(cb.PATCH) == record['patch_sha256']
assert cb.sha(engine/'tests/blitz-tests/tests/counter_bytes.rs') == record['test_source_sha256']
assert cb.git(engine, 'write-tree') == record['baseline_tree_with_tests']
assert not cb.git(engine, 'diff', '--name-only')
assert record['runs']['before-wpt-build']['exit_code'] == 0
assert record['runs']['before-wpt']['exit_code'] == 1
assert 'Unknown renderer "cpu". Available: vello-cpu' in (output/'before-wpt.log').read_text()
shutil.copyfile(output/'validation.json', output/'validation-invalid-invocation.json')
(output/'before-wpt.log').rename(output/'before-wpt-invalid-renderer.log')
invalid = record['runs'].pop('before-wpt')
invalid.update(reason='Rejected renderer argument before any WPT URL execution', log='before-wpt-invalid-renderer.log')
record['invalid_attempts'] = [invalid]
record['resumed'] = 'Corrected renderer to vello-cpu; reused completed baseline integration and WPT builds.'
record['resume_script_sha256'] = cb.sha(Path(__file__))
env = dict(os.environ, **record['environment'])
binary = Path(env['CARGO_TARGET_DIR'])/'release/wpt'
assert cb.sha(binary) == record['before_wpt_binary_sha256']
cargo = ['cargo', '--config', str(output/'paths.toml')]
reports = {}

def save():
    (output/'validation.json').write_text(json.dumps(record, indent=2)+'\n')

def run(label, command):
    start = time.monotonic()
    with (output/(label+'.log')).open('w') as log:
        result = subprocess.run(command, cwd=engine, env=env, stdout=log, stderr=subprocess.STDOUT)
    record['runs'][label] = {'command':[str(p) for p in command], 'exit_code':result.returncode,
                              'seconds':round(time.monotonic()-start,3)}
    save()
    print(label, result.returncode, record['runs'][label]['seconds'], flush=True)
    return result.returncode

def wpt(variant):
    record[variant+'_wpt_binary_sha256'] = cb.sha(binary)
    save()
    with open('/tmp/browser-engine-experiments-security-wpt.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        code = run(variant+'-wpt',[binary,'--renderer','vello-cpu','full','--verbose'])
    if code:
        raise RuntimeError('WPT execution failed')
    destination=output/(variant+'-wpt.json')
    shutil.copyfile(engine/'wpt/output/wptreport.json',destination)
    reports[variant]=cb.read_report(destination,cb.PIN,cb.WPT_PIN)
    selected=set((output/'urls.txt').read_text().splitlines())
    assert reports[variant].keys()==selected
    record.setdefault('wpt',{})[variant]={'urls':len(reports[variant]),'digest':cb.status_digest(reports[variant])}
    save()

save()
with open('/tmp/browser-engine-experiments-security-build.lock','a') as lock:
    print('Waiting for shared build lock to resume frozen pair',flush=True)
    fcntl.flock(lock,fcntl.LOCK_EX)
    print('Acquired build lock; reusing completed baseline binaries',flush=True)
    wpt('before')
    for crate,tree in dict(cb.TREES,blitz=record['baseline_tree_with_tests']).items():
        assert cb.git(workspace/crate,'write-tree')==tree
        assert not cb.git(workspace/crate,'diff','--name-only')
    cb.git(engine,'apply','--index','--whitespace=error-all','--exclude=tests/blitz-tests/tests/*',str(cb.PATCH))
    record['candidate_tree']=cb.git(engine,'write-tree')
    assert record['candidate_tree']==json.loads((root/'blitz/results/parity/followups/counterbytes/checkpoint.json').read_text())['candidate_tree']
    assert cb.sha(engine/'tests/blitz-tests/tests/counter_bytes.rs')==record['test_source_sha256']
    save()
    command=record['runs']['before-integration']['command']
    code=run('after-integration',command)
    text=(output/'after-integration.log').read_text()
    rows=dict(re.findall(r'^test (\S+) \.\.\. (ok|FAILED|ignored)$',text,re.MULTILINE))
    assert code in [0,101] and rows
    assert rows.keys()==record['integration']['before'].keys()
    record['integration']['after']=rows
    save()
    with cb.filter_runner(engine):
        expected=json.loads((root/'blitz/results/parity/followups/counterbytes/wpt-harness.json').read_text())['files']
        actual={name:cb.sha(engine/name) for name in expected}
        assert actual==expected
        record['after_harness_source_check']={'status':'pass','files':actual}
        code=run('after-wpt-build',cargo+['build','--offline','--locked','--release','-p','wpt','--no-default-features','--features','cpu','--jobs','2'])
        if code:
            raise RuntimeError('Candidate WPT build failed')
        wpt('after')
    for crate,tree in dict(cb.TREES,blitz=record['candidate_tree']).items():
        assert cb.git(workspace/crate,'write-tree')==tree
        assert not cb.git(workspace/crate,'diff','--name-only')
    record['source_postchecks']='pass before and after; runner overlay restored'
    assert cb.sha(engine/'Cargo.lock')==record['cargo_lock_sha256']
    record['integration_changes']={name:[record['integration']['before'][name],status]
        for name,status in rows.items() if record['integration']['before'][name]!=status}
    record['wpt_changes']={url:[reports['before'][url],status]
        for url,status in reports['after'].items() if reports['before'][url]!=status}
    record['wpt_regressions']=[issue for url,status in reports['after'].items()
        for issue in cb.losses('counter-bytes',url,reports['before'][url],status)]
    save()
    if any(status=='FAILED' for status in rows.values()) or record['wpt_regressions']:
        raise SystemExit('Candidate failures or regressions need inspection')
    print('Pair complete without candidate integration failures or WPT regressions',flush=True)
