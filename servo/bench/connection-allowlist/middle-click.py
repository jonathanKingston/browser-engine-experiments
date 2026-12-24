# Middle-click a blocked and an allowed link through WebDriver, then read the server log.
import json,subprocess,sys,time,urllib.request,tempfile,os
P=os.path.dirname(os.path.abspath(__file__))+'/'; pref=sys.argv[2]
open(P+'log','w').close()
port=7055
s=subprocess.Popen([sys.argv[1],'--headless','--ignore-certificate-errors','--pref','network_http_proxy_uri=','--pref','network_https_proxy_uri=',*(['--pref','network_connection_allowlist_enabled='+pref] if pref!='none' else []),'--config-dir',tempfile.mkdtemp(),f'--webdriver={port}','about:blank'],env={**os.environ,'HOST_FILE':P+'hosts'},stdout=open(P+'mid.out','w'),stderr=subprocess.STDOUT)
o=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def c(m,p,b=None):
    r=urllib.request.Request(f'http://127.0.0.1:{port}{p}',method=m,data=None if b is None else json.dumps(b).encode(),headers={'Content-Type':'application/json'})
    try: return json.load(o.open(r,timeout=20))['value']
    except urllib.error.HTTPError as e: print(e.read()); raise
try:
    for _ in range(40):
        try: c('GET','/status'); break
        except Exception: time.sleep(.25)
    i=c('POST','/session',{'capabilities':{'alwaysMatch':{}}})['sessionId']; S=f'/session/{i}'
    c('POST',S+'/url',{'url':'https://web-platform.test:9143/middle-click.html?h=Connection-Allowlist:(response-origin)'})
    w=c('GET',S+'/window')
    for id in ('no','yes'):
        c('POST',S+'/window',{'handle':w})
        e=c('POST',S+'/element',{'using':'css selector','value':'#'+id})
        c('POST',S+'/actions',{'actions':[{'type':'pointer','id':'m','parameters':{'pointerType':'mouse'},'actions':[{'type':'pointerMove','duration':0,'x':0,'y':0,'origin':e},{'type':'pointerDown','button':1},{'type':'pointerUp','button':1}]}]})
        time.sleep(2)
    print('windows',len(c('GET',S+'/window/handles')))
finally: s.kill()
print(open(P+'log').read())
