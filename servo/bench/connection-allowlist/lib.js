const out=[];const S="https://",P=":9143",D="web-platform.test";
const OAC=v=>v==null?"":"?h="+encodeURIComponent("Origin-Agent-Cluster:"+v);
function check(n,got,want){out.push((String(got)===String(want)?"ok   ":"FAIL ")+n+": "+got+(String(got)===String(want)?"":" (want "+want+")"))}
function frame(host,v,port=P,scheme=S){return new Promise(r=>{const f=document.createElement("iframe");f.src=scheme+host+port+"/frame.html"+OAC(v);f.onload=()=>r(f);document.body.append(f)})}
function limit(p){return Promise.race([p,new Promise(r=>setTimeout(()=>r("timeout"),4000))])}
function ask(w,m,extra=[]){return limit(new Promise(r=>{const c=new MessageChannel();c.port1.onmessage=e=>r(e.data);w.postMessage(m,"*",[c.port2,...extra])}))}
function wasm(w){return limit(new Promise(r=>{const h=e=>{if(e.source===w||String(e.data).startsWith("messageerror")){removeEventListener("message",h);r(e.data)}};addEventListener("message",h);w.postMessage(new WebAssembly.Module(new Uint8Array([0,97,115,109,1,0,0,0])),"*")}))}
function read(w){try{return "access:"+w.document.location.pathname}catch(x){return x.name}}
async function done(){await fetch("/result",{method:"POST",body:out.join("\n")});window.close()}
function run(f){onload=()=>f().catch(x=>out.push("FAIL exception "+x+" "+x.stack)).then(done)}
