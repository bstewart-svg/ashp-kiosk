/* ASHP Midyear kiosk (central-fill) - offline cache.
 * index.html / sw.js: network first, falling back to cache.
 * video / posters / fonts: cache first. CACHE is a hash of the media, so replaced clips are picked up.
 * Video players ask for byte ranges; a cached clip answers them with a 206 slice so seeking works offline.
 */
var CACHE = 'ashp-central-fill-5bcbc75729';
self.addEventListener('install', function(e){
  self.skipWaiting();
  e.waitUntil(caches.open(CACHE).then(function(c){ return c.addAll(['./','./index.html']); }).catch(function(){}));
});
self.addEventListener('activate', function(e){
  e.waitUntil(caches.keys().then(function(keys){
    return Promise.all(keys.map(function(k){ return (k.indexOf('ashp-central-fill-')===0 && k!==CACHE) ? caches.delete(k) : null; }));
  }).then(function(){ return self.clients.claim(); }));
});
function isDoc(req){ if(req.mode==='navigate') return true; return /\/$|index\.html$|sw\.js$/.test(new URL(req.url).pathname); }
function put(req,res){ if(res && res.status===200 && res.type==='basic'){ var c=res.clone(); caches.open(CACHE).then(function(x){ x.put(req.url.split('#')[0],c); }); } return res; }
function ranged(req,res){
  var h=req.headers.get('range'); if(!h || !res || res.status!==200) return res;
  var m=/bytes=(\d*)-(\d*)/.exec(h); if(!m) return res;
  return res.arrayBuffer().then(function(buf){
    var size=buf.byteLength, a=m[1]===''?Math.max(0,size-(+m[2])):+m[1], b=(m[1]!==''&&m[2]!=='')?Math.min(+m[2],size-1):size-1;
    if(a>=size) return new Response(null,{status:416,headers:{'Content-Range':'bytes */'+size}});
    return new Response(buf.slice(a,b+1),{status:206,statusText:'Partial Content',headers:{
      'Content-Type':res.headers.get('Content-Type')||'video/mp4','Content-Length':String(b-a+1),
      'Content-Range':'bytes '+a+'-'+b+'/'+size,'Accept-Ranges':'bytes'}});
  });
}
self.addEventListener('fetch', function(e){
  if(e.request.method!=='GET' || new URL(e.request.url).origin!==self.location.origin) return;
  if(isDoc(e.request)){
    e.respondWith(fetch(e.request).then(function(r){ return put(e.request,r); }).catch(function(){
      return caches.match(e.request,{ignoreSearch:true}).then(function(h){ return h || caches.match('./index.html'); });
    }));
    return;
  }
  e.respondWith(caches.match(e.request.url,{ignoreSearch:true}).then(function(h){
    if(h) return ranged(e.request,h);
    return fetch(e.request).then(function(r){ return put(e.request,r); });
  }));
});
self.addEventListener('message', function(e){
  var m=e.data||{}; if(m.type!=='PRECACHE'||!m.urls) return;
  e.waitUntil(caches.open(CACHE).then(function(c){
    var urls=m.urls, i=0, stored=0;
    function report(done){ self.clients.matchAll().then(function(cs){ cs.forEach(function(cl){ cl.postMessage({type:'PRECACHE_PROGRESS',done:stored,total:urls.length,finished:!!done}); }); }); }
    function step(){
      if(i>=urls.length){ report(true); return Promise.resolve(); }
      var u=urls[i++];
      return c.match(u).then(function(h){
        if(h){ stored++; report(); return step(); }
        return fetch(u,{cache:'no-cache'}).then(function(r){ if(r && r.status===200) return c.put(u,r.clone()); })
          .then(function(){ stored++; report(); return step(); }).catch(function(){ return step(); });
      });
    }
    return step();
  }));
});
