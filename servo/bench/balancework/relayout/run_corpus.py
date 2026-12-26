"""Log every case while invoking the unchanged servo_fuzz CLI and relayout oracle."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import shlex
import sys
import time

SCRIPT_DIR = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--binary',type=Path,required=True)
parser.add_argument('--label',required=True)
parser.add_argument('--experiment-repo',type=Path,default=Path.cwd())
parser.add_argument('--corpus',type=Path,default=SCRIPT_DIR/'corpus.json')
parser.add_argument('--out',type=Path)
args = parser.parse_args()
ROOT = args.experiment_repo.resolve()
OUT = args.corpus.resolve().parent
binary = args.binary.resolve()
corpus = json.loads(args.corpus.read_text())
directory = args.out.resolve() if args.out else OUT/args.label
directory.mkdir(parents=True,exist_ok=True)
wrapper = directory/'servo-with-balance'
wrapper.write_text('#!/bin/sh\nexec '+shlex.quote(str(binary))+' --pref=layout_css_text_wrap_style_enabled=true "$@"\n')
wrapper.chmod(0o755)
sys.path.insert(0,str(ROOT/'scripts'))
import servo_fuzz as fuzz
assert hashlib.sha256((ROOT/'scripts/servo_fuzz.py').read_bytes()).hexdigest()==corpus['servo_fuzz_sha256']
cases = {r['sha256']:r for r in corpus['cases']}
if len(cases) != len(corpus['cases']):
    parser.error('corpus repeats a fixture hash')
original_run = fuzz.run
results = []
started = time.time()
def logged_run(used_binary,html,timeout):
    digest = hashlib.sha256(html.encode('utf-8','surrogatepass')).hexdigest()
    case = cases[digest]
    start = time.monotonic()
    outcome,signature,log = original_run(used_binary,html,timeout)
    record = {**case,'outcome':outcome,'signature':signature,'elapsed_seconds':round(time.monotonic()-start,3)}
    if case['category']=='balance-targeted':
        marker = re.search(r'BALANCE-COVERAGE (\S+) (\d+)',log)
        record['balance_style_observed'] = marker.group(1) if marker else None
        record['estimated_line_count'] = int(marker.group(2)) if marker else None
    results.append(record)
    (directory/(case['name']+'.log')).write_text(log,errors='replace')
    with (directory/'runs.jsonl').open('a') as f:
        f.write(json.dumps(record)+'\n')
    return outcome,signature,log
fuzz.run = logged_run
(directory/'runs.jsonl').write_text('')
argv = ['servo_fuzz.py','--binary',str(wrapper),'--out',str(directory),'--timeout',str(corpus['timeout_seconds']),
        '--jobs','1','--relayout','--replay',*[str(OUT/r['path']) for r in corpus['cases']]]
metadata = {'label':args.label,'binary':str(binary),'binary_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),
            'process_flags':fuzz.process_flags(wrapper),
            'preference':corpus['preference'],'wrapper_text':wrapper.read_text(),'runner_argv':argv,
            'runner':'unmodified scripts/servo_fuzz.py main(); logging-only adapter around run()',
            'servo_fuzz_sha256':corpus['servo_fuzz_sha256'],'started_unix':started}
(directory/'metadata.json').write_text(json.dumps(metadata,indent=2)+'\n')
sys.argv = argv
fuzz.main()
summary = {**metadata,'completed_cases':len(results),'finished_unix':time.time(),
           'outcomes':{key:sum(r['outcome']==key for r in results) for key in sorted({r['outcome'] for r in results})},
           'failures':[r for r in results if r['outcome']!='OK']}
observed = Counter(row['sha256'] for row in results)
summary['coverage'] = {
    'expected_cases': len(cases),
    'missing': [case['name'] for digest, case in cases.items() if not observed[digest]],
    'duplicates': [{'name': cases[digest]['name'], 'count': count}
                   for digest, count in observed.items() if count > 1],
}
summary['status'] = ('PASS' if not summary['failures'] and
                     not summary['coverage']['missing'] and
                     not summary['coverage']['duplicates'] and
                     len(results) == len(cases) else 'FAIL')
(directory/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps({key: summary[key] for key in
                  ('status', 'completed_cases', 'outcomes', 'coverage')}, indent=2))
sys.exit(0 if summary['status'] == 'PASS' else 1)
