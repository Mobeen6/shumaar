// Run every question through the page's own quick router (askRoute + localHard + aiShouldAuto) and grade it.
// Usage: node tools/askeval/askeval.js http://localhost:8000/index.html tools/askeval/questions.tsv out.json   (needs playwright; D3=path/to/d3.min.js if d3 is not installed)
const {chromium}=require('playwright'); const fs=require('fs');
(async()=>{ const [url,tsv,out]=process.argv.slice(2);
  const qs=fs.readFileSync(tsv,'utf8').split('\n').filter(l=>l.trim()&&!l.startsWith('#')).map(l=>{const [q,e]=l.split('\t');return {q:q.trim(),e:(e||'').trim()};});
  const b=await chromium.launch(); const p=await b.newPage({viewport:{width:1300,height:900}});
  await p.route(/d3.*\.js/,r=>r.fulfill({path:process.env.D3||require.resolve('d3/dist/d3.min.js')})); await p.route(/fonts\./,r=>r.abort());
  const errs=[]; p.on('pageerror',e=>errs.push(e.message));
  await p.goto(url); await p.waitForTimeout(7000);
  const views=await p.evaluate(()=>[...document.querySelectorAll('section.view')].map(s=>s.dataset.view));
  if(!process.env.COLD){ for(const v of views){ await p.evaluate(v=>{location.hash=v;},v); await p.waitForTimeout(900); } }
  await p.waitForTimeout(2000);
  const res=await p.evaluate(qs=>qs.map(({q,e})=>{ const t0=performance.now(); let r,loc,s,ai;
    try{ r=askRoute(q); loc=localHard(q,r); ai=aiShouldAuto(q.toLowerCase(),r,loc);
      s=loc?"loc:"+loc.t:r.kind==="ind"?"ind:"+r.ind.id:r.kind==="dist"?"dist:"+GEO.features[r.dist.id].properties.n+"|"+r.code:r.kind==="map"?"map:"+r.code:r.kind==="profile"?"profile:"+GEO.features[r.dist.id].properties.n:r.kind==="indprov"?"indprov:"+r.ind.id:"none"; }catch(x){ s="ERR "+x.message; }
    const ms=performance.now()-t0;
    const ok=e==="AI"?ai:e.startsWith("AI|")?((ai&&!loc)||new RegExp(e.slice(3)).test(s)):new RegExp(e).test(s);
    return {q,e,s,conf:r&&r.conf!=null?Math.round(r.conf*10)/10:null,ai,ok,ms:Math.round(ms*10)/10}; }),qs);
  fs.writeFileSync(out,JSON.stringify(res,null,1));
  const bad=res.filter(r=>!r.ok); const ms=res.map(r=>r.ms).sort((a,b)=>a-b);
  console.log(`pass ${res.length-bad.length}/${res.length}; median ${ms[ms.length>>1]} ms, p95 ${ms[Math.floor(ms.length*.95)]} ms, max ${ms.at(-1)} ms; page errors ${errs.length}`);
  bad.forEach(r=>console.log(`✗ ${r.q}  →  ${r.s} (conf ${r.conf}, ai ${r.ai})   want ${r.e}`));
  await b.close(); })();
