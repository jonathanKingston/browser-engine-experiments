oninstall=()=>skipWaiting(); onactivate=e=>e.waitUntil(clients.claim());
onmessage=e=>e.waitUntil((async()=>{let r;try{const c=await clients.get(e.source.id);const w=await c.navigate(e.data.to);r=w?'client '+w.url:'null'}catch(x){r=x.name}
 await fetch('https://web-platform.test:9143/result?id='+e.data.id+'&r='+encodeURIComponent(r)).catch(()=>{});})());
