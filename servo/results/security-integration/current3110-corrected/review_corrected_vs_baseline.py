import hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parent;V=['current3110', 'current3110-corrected'];T=[json.loads((R/f'trees-{v}.json').read_text()) for v in V]
def read(p):return json.loads(p.read_text())
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def reference(p):return {'path':str(p),'sha256':digest(p)}
summaries=[]
for v,trees in zip(V,T):
 path=R/'runtime'/v/'custom/summary.json';x=read(path);assert x['finished_at_unix'];assert x['source_trees']==trees
 buildpath=path.parent/'build-record.json';b=read(buildpath);assert digest(buildpath)==x['build_record_sha256'];assert b['exit_code']==0 and b['source_postcheck']=='pass';assert b['source_trees']==trees;assert b['binary_sha256']==x['binary_sha256']==digest(Path(b['binary']))
 for file,snapshot in x['input_snapshots'].items():assert digest(path.parent/snapshot)==x['inputs_sha256'][file]
 for suite in x['suites']:
  for artifact,h in suite['artifacts_sha256'].items():assert digest(path.parent/suite['suite']/artifact)==h
 summaries.append(x)
a,b=summaries;assert a['inputs_sha256']==b['inputs_sha256'];assert a['python']==b['python'] and a['build_features']==b['build_features'];assert [r['suite'] for r in a['suites']]==[r['suite'] for r in b['suites']];assert len(a['suites'])==8
custom=[]
for old,new in zip(a['suites'],b['suites']):
 assert old['status'] in ['pass','assertion-failures'] and new['status'] in ['pass','assertion-failures']
 maps=[]
 for row in [old,new]:
  assert row['outcomes'] and all(isinstance(v['pass'],bool) for v in row['outcomes']);out={v['name']:v['pass'] for v in row['outcomes']};assert len(out)==len(row['outcomes']);assert row['exit_code']==int(not all(out.values()));maps.append(out)
 aa,bb=maps;assert set(aa)==set(bb)
 expected=[s.replace(str(R/'runtime'/V[0]/'custom'),str(R/'runtime'/V[1]/'custom')).replace(a['binary'],b['binary']).replace(T[0]['servo'],T[1]['servo']) for s in old['argv']];assert expected==new['argv'],old['suite']
 changes=[{'name':name,'before':aa[name],'after':bb[name]} for name in aa if aa[name]!=bb[name]]
 custom.append({'suite':old['suite'],'before_passed':sum(aa.values()),'after_passed':sum(bb.values()),'total':len(aa),'changes':changes,'gained_passes':[x for x in changes if x['after']],'lost_passes':[x for x in changes if x['before']],'remaining_failures':[name for name,value in bb.items() if not value],'missing_names':[]})
customproof={'scope':'Eight matched custom suites; pernamed outcomes and recorded input snapshots checked. No aggregate finding-resolution claim.','before':reference(R/'runtime'/V[0]/'custom/summary.json'),'after':reference(R/'runtime'/V[1]/'custom/summary.json'),'before_trees':T[0],'after_trees':T[1],'binary_sha256':dict(zip(V,[x['binary_sha256'] for x in summaries])),'input_hashes_identical':True,'raw_artifact_hashes_verified':True,'suites':custom};write(R/'current3110-corrected-vs-baseline-custom-review.json',customproof)
runs=[read(R/'runtime'/v/'lifecycle-supplement/run.json') for v in V];assert all(x['status']=='complete' and x['finished'] for x in runs);assert runs[0]['inputs_sha256']==runs[1]['inputs_sha256'];
for x in runs:
 for path,h in x['inputs_sha256'].items():assert digest(Path(path))==h
 assert len(x['runs'])==3 and all(r['exit_code']==0 for r in x['runs'])
life={}
for suite,n in [('lifecycle',16),('race',20),('identity',4)]:
 pair=[];proof={}
 for v,trees,summary in zip(V,T,summaries):
  path=R/'runtime'/v/'lifecycle-supplement'/suite/'comparison.json';d=read(path);assert len(d['variants'])==1;x=d['variants'][0];assert x['source_trees']==trees and x['binary_sha256']==summary['binary_sha256'];assert digest(Path(x['browser_args'][2]))==x['prefs_sha256'];cases={(c['name'],c['repetition']):c for c in x['cases']};assert len(cases)==len(x['cases'])==n;assert all(not c.get('error') for c in cases.values());proof[v]=reference(path);pair.append((d,x,cases))
 before,after=pair
 for key in ['harness_sha256','driver_sha256','official_helper_sha256']:assert before[0].get(key)==after[0].get(key)
 for key in ['prefs_sha256','observe_seconds','repetitions']:assert before[1][key]==after[1][key]
 assert set(before[2])==set(after[2]);entry={'cases':n,'artifacts':proof,'closed_state_matches':{v:sum(c['closed_matches'] for c in p[2].values()) for v,p in zip(V,pair)},'lost_closed_state_matches':[{'name':k[0],'repetition':k[1]} for k in before[2] if before[2][k]['closed_matches'] and not after[2][k]['closed_matches']],'observations':{}}
 for v,p in zip(V,pair):
  if suite=='identity':
   observations={}
   for (name,rep),case in p[2].items():
    rows=[x for x in case['fetch_milestones'] if x.get('stage')=='identity'];assert len(rows)==1;observations[name]=rows[0]
   entry['observations'][v]=observations
  else:
   official=[c for c in p[2].values() if c['name'].startswith('official-')];entry['observations'][v]={'official_cases':len(official),'completion_messages':sum(any(m.get('data')=='done' for m in c['messages']) for c in official)}
 life[suite]=entry
lifeproof={'scope':'Observed16 closure cases,20 repeated official opaque closes and4 cold-opener cases, with identical drivers/helpers/preferences. These measurements do not infer unobserved GC behavior or classify null equality as live identity.','runs':{v:reference(R/'runtime'/v/'lifecycle-supplement/run.json') for v in V},'suites':life};write(R/'current3110-corrected-vs-baseline-lifecycle-review.json',lifeproof)
assert not any(x['lost_passes'] or x['remaining_failures'] for x in custom)
assert all(life[k]['closed_state_matches'][v]==life[k]['cases'] for k in life for v in V)
assert all(life['lifecycle']['observations'][v]['completion_messages']==3 and life['race']['observations'][v]['completion_messages']==20 for v in V)
for name,obs in life['identity']['observations'][V[1]].items():
 if name=='opaque-disowned-identity':assert obs['beforeKind']==obs['afterKind']=='null'
 else:assert obs['beforeKind']==obs['afterKind']=='window' and all(obs[k] for k in ['beforeEqual','afterEqual','retainedEqual'])

print(json.dumps({'custom_counts':[(x['suite'],x['before_passed'],x['after_passed'],x['total'],len(x['lost_passes'])) for x in custom], 'lifecycle_closed':{k:v['closed_state_matches'] for k,v in life.items()}}))
