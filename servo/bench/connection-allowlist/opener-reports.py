#!/usr/bin/env python3
# opener-reports.py BINARY [Servo arguments]: opener policy reports, with leak.sh's server already running.
# A page opens a popup with an opener policy, which then goes to another page. Each navigation has a report.
import os,re,subprocess,sys
from urllib.parse import quote
P=os.path.dirname(os.path.abspath(__file__))+'/'
O='https://web-platform.test:9143';X='https://web-platform.test:9144'
ALLOW='h='+quote('Access-Control-Allow-Headers:content-type')
OWN='(response-origin)';BOTH=f'(response-origin "{X}/*")'
# 302, not 307: Servo cannot send the body of a report twice.
def ep(id,kind='x'):
    if kind=='x': return f'{X}/report/{id}?{ALLOW}'
    return f'{O}/hop/{id}?status=302&loc='+quote(f'{O}/report/{id}',safe='')
# name: popup's list, endpoint, list of the opener, list of the next page, expected reports, expected first hops
C={'no-list':(None,'x','','',2,0),'blocked':(OWN,'x','','',0,0),'allowed':(BOTH,'x','','',2,0),
 'same-origin':(OWN,'s','','',2,0),
 'redirect-blocked':(OWN,'r','','',0,2),'redirect-allowed':(OWN+';redirects=allow','r','','',2,2),'redirect-no-list':(None,'r','','',2,2),
 'opener-list':(None,'x',OWN,'',2,0),'next-page-list':(None,'x','','()',2,0)}
bad=0
for ro in ('','-Report-Only'):
  for name,(lst,kind,openl,nextl,want,hops) in C.items():
    if os.environ.get('ONLY','') not in name: continue
    id=name+ro
    e=f'{O}/report/{id}' if kind=='s' else ep(id,kind)
    h=[f'Cross-Origin-Opener-Policy{ro}:same-origin; report-to="a"',f'Reporting-Endpoints:a="{e}"']
    if lst: h.append('Connection-Allowlist:'+lst)
    nxt=f'{O}/opener-next.html?'+('h='+quote('Connection-Allowlist:'+nextl) if nextl else '')
    popup=f'{O}/opener-popup.html?next={quote(nxt,safe="")}&'+'&'.join('h='+quote(x,safe='') for x in h)
    start=f'{O}/opener-start.html?popup={quote(popup,safe="")}'+('&h='+quote('Connection-Allowlist:'+openl) if openl else '')
    subprocess.run(['bash',P+'run.sh',sys.argv[1],start,'--pref','network_connection_allowlist_enabled=true',*sys.argv[2:]],env={**os.environ,'T':os.environ.get('T','6')},stdout=subprocess.DEVNULL)
    L=open(P+'log').read().split('\n')
    any_=[l for l in L if re.match(r'\w+ \S+/report/'+re.escape(id)+r'(\?|\s|$)',l)]
    got=[l for l in any_ if l.startswith('GET' if kind=='r' else 'POST')]
    types=sorted(set(re.findall(r'"type":"(navigation-[a-z-]+)"',' '.join(got))))
    hop=[l for l in L if l.startswith('POST') and '/hop/'+id+'?' in l]
    nextseen=any('/opener-next.html' in l for l in L)
    ok=nextseen and (len(got)==want and len(hop)==hops and (want or not any_))
    bad+=not ok
    print('ok' if ok else 'WRONG',id,f'reports={len(got)}/{want} first-hops={len(hop)}/{hops} any-request={len(any_)}',types,'' if nextseen else 'NEXT PAGE NOT REACHED')
sys.exit(bad)
