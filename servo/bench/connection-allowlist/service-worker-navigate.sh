# WindowClient.navigate() with lists in the worker and the page. service-worker-navigate.sh BINARY [args]
cd $(dirname $0); B=$1; shift
python3 - > cases.txt <<'P'
import urllib.parse as u
o='https://web-platform.test:9143';x='https://web-platform.test:9144'
R='"%s/result*"'%o
C=[('both-allow','("%s/*" "%s/*")'%(x,o),'("%s/*" "%s/*")'%(o,x),x+'/hit',1),
('no-lists','','',x+'/hit',1),
('worker-blocks','(%s)'%R,'',x+'/hit',0),
('worker-blocks-same-origin','(%s)'%R,'',o+'/hit',0),
('page-blocks','','(response-origin)',x+'/hit',0),
('page-blocks-worker-allows','("%s/*" "%s/*")'%(x,o),'(response-origin)',x+'/hit',0),
('worker-blocks-page-allows','(response-origin)','("%s/*" "%s/*")'%(o,x),x+'/hit',0),
('worker-list-redirect','("%s/go*" %s)'%(o,R),'',o+'/go?status=302&loc='+u.quote(x+'/hit',safe=''),1),
('worker-blocks-redirecting-url','(%s)'%R,'',o+'/go?status=302&loc='+u.quote(x+'/hit',safe=''),0),
('redirect-blocked','','(response-origin)',o+'/go?status=302&loc='+u.quote(x+'/hit',safe=''),0),
('redirect-allowed','','(response-origin);redirects=allow',o+'/go?status=302&loc='+u.quote(x+'/hit',safe=''),1)]
for n,w,p,t,e in C:
    t+=('&' if '?' in t else '?')+'case='+n
    if 'loc=' in t: t=t.replace('hit','hit%3Fcase%3D'+n)
    q={'id':n,'to':t}
    if w:q['w']=w
    if p:q['h']='Connection-Allowlist:'+p
    print(e,n,f'{o}/{n}/nav.html?'+u.urlencode(q))
P
for top in 0 1; do while read e n url; do
 if [ $top = 1 ]; then page=$url; else echo "<!doctype html><iframe src=\"${url//&/&amp;}\"></iframe>" > navtop.html; page=https://web-platform.test:9143/navtop.html; fi
 T=6 bash run.sh $B "$page" --pref network_connection_allowlist_enabled=true --pref dom_serviceworker_enabled=true --pref dom_indexeddb_enabled=true "$@" >/dev/null </dev/null
 hits=$(grep -c "/hit?case" log); r=$(grep -o "result?id=[^ ]*" log | sed 's/.*&r=//;s/%3A/:/g;s/%2F/\//g' | cut -c1-60)
 [ $hits = $e ] && [ -n "$r" ] && v=ok || v=WRONG; echo "$v top=$top $n hits=$hits result=$r"
done < cases.txt; done
