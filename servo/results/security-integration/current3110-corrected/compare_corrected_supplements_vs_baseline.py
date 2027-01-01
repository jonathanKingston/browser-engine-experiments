import hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parent/'supplemental-runs'
def read(p):return json.loads(p.read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
result={'scope':'Exact corrected3110 versus baseline; select49/table56 and explicit balance-enabled16 relayout. Historical3054 reports are separate.','variants':['current3110', 'current3110-corrected'],'suites':{}}
for suite in ['select','relayout']:
 dirs=[(R.parent/'supplemental-runs-corrected' if v=='current3110-corrected' else R)/v/suite for v in result['variants']];a,b=[read(d/'provenance.json') for d in dirs]
 assert a['complete'] and b['complete'] and a['status']==b['status']=='complete'
 for p in [a,b]:assert all(p[k] for k in ['binary_postcheck','resources_postcheck','inputs_postcheck'])
 compat=read(R.parent/'corrected-supplement-wrapper-compatibility.json');oldwrapper=str(R.parent/'run_supplemental_pair.py');newwrapper=str(R.parent/'run_corrected_supplements.py');assert a['input_sha256'][oldwrapper]==compat['original_sha256'];assert b['input_sha256'][newwrapper]==compat['corrected_sha256'];assert {k:v for k,v in a['input_sha256'].items() if k!=oldwrapper}=={k:v for k,v in b['input_sha256'].items() if k!=newwrapper} and a['preferences']==b['preferences'] and a['python']==b['python']
 out={'before_binary_sha256':a['binary_sha256'],'after_binary_sha256':b['binary_sha256'],'before_trees':a['source_trees'],'after_trees':b['source_trees'],'preferences':a['preferences'],'input_sha256':a['input_sha256'],'provenance_sha256':{v:digest(d/'provenance.json') for v,d in zip(result['variants'],dirs)}}
 if suite=='select':
  before,after=[read(d/'results.json') for d in dirs];assert before['fixture_sha256']==after['fixture_sha256'];out['minimal']={'before':before['minimal'],'after':after['minimal']};out['selections']={}
  for name,n in [('selecttext.js',49),('tabletext.js',56)]:
   old,new=before[name],after[name];assert old['total']==new['total']==n;assert [x['name'] for x in old['results']]==[x['name'] for x in new['results']]
   changes=[{'index':i,'name':x['name'],'before':x,'after':y} for i,(x,y) in enumerate(zip(old['results'],new['results'])) if x['pass']!=y['pass']]
   out['selections'][name]={'before_passed':old['passed'],'after_passed':new['passed'],'total':n,'changes':changes,'gained_passes':[x for x in changes if x['after']['pass']],'lost_passes':[x for x in changes if x['before']['pass']],'changed_named_observations':[{'index':i,'before':a,'after':b} for i,(a,b) in enumerate(zip(old['results'],new['results'])) if a!=b],'remaining_failures':[{'index':i,**x} for i,x in enumerate(new['results']) if not x['pass']]}
 else:
  old,new=[[json.loads(l) for l in (d/'run/runs.jsonl').read_text().splitlines()] for d in dirs];assert len(old)==len(new)==16;assert [r['sha256'] for r in old]==[r['sha256'] for r in new]
  summaries=[read(d/'run/summary.json') for d in dirs];assert summaries[0]['process_flags']==summaries[1]['process_flags'];assert summaries[0]['preference']==summaries[1]['preference']
  out['process_flags']=summaries[0]['process_flags'];out['cases']=[];out['changes']=[]
  keys=['name','sha256','category','outcome','signature','balance_style_observed','estimated_line_count']
  for x,y in zip(old,new):
   aa={k:x.get(k) for k in keys};bb={k:y.get(k) for k in keys};out['cases'].append({'before':aa,'after':bb})
   if aa!=bb:out['changes'].append({'before':aa,'after':bb})
  out['before_passed']=sum(x['outcome']=='OK' for x in old);out['after_passed']=sum(x['outcome']=='OK' for x in new);out['lost_passes']=[p for p in out['cases'] if p['before']['outcome']=='OK' and p['after']['outcome']!='OK']
 result['suites'][suite]=out
out=R.parent/'supplemental-runs-corrected/comparison-vs-baseline.json';out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'path':str(out),'select':{n:(v['before_passed'],v['after_passed'],v['total'],len(v['lost_passes'])) for n,v in result['suites']['select']['selections'].items()},'relayout':{k:result['suites']['relayout'][k] for k in ['before_passed','after_passed','changes','lost_passes']}}))
