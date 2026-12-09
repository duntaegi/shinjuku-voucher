// 신주쿠 상품권 가맹점 서비스 워커 — 앱 파일만 저장(오프라인 열기), 항상 새 파일부터 확인
const VERSION='sv-v10';
const FILES=['./','index.html','data.js','manifest.webmanifest','icon-192.png','icon-512.png','icon-180.png'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(VERSION).then(c=>c.addAll(FILES)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==VERSION).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{
  const u=new URL(e.request.url);
  if(e.request.method!=='GET')return;
  const own=u.origin===location.origin;
  const lib=/unpkg\.com|cdn\.jsdelivr\.net/.test(u.host);
  if(!own&&!lib)return; // 지도 타일 등은 그대로 인터넷에서
  e.respondWith(
    fetch(own?new Request(e.request,{cache:'no-cache'}):e.request).then(r=>{
      if(r&&r.ok){const c=r.clone();caches.open(VERSION).then(x=>x.put(e.request,c))}
      return r;
    }).catch(()=>caches.match(e.request,{ignoreSearch:true}))
  );
});
