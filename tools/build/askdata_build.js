// Rebuild functions/_lib/askdata.json (Ask + public API) with the page's own AskCore.makeBundle, after every view has rendered.
let chromium, LO={}; try{ ({chromium}=require('playwright')); }catch(e){ ({chromium}=require('playwright-core')); LO={executablePath:process.env.CHROME_PATH||'/usr/bin/google-chrome',args:['--no-sandbox']}; } const fs=require('fs');
(async()=>{ const [url,out,d3p]=process.argv.slice(2);
  const b=await chromium.launch(LO); const p=await b.newPage({viewport:{width:1300,height:900}});
  if(d3p) await p.route(/d3.*\.js/,r=>r.fulfill({path:d3p})); await p.route(/fonts\./,r=>r.abort());
  const errs=[]; p.on('pageerror',e=>errs.push(e.message));
  await p.goto(url); await p.waitForTimeout(8000);
  const views=await p.evaluate(()=>[...document.querySelectorAll('section.view')].map(s=>s.dataset.view));
  for(const v of views){ await p.evaluate(v=>{location.hash=v;},v); await p.waitForTimeout(1500); }
  await p.waitForTimeout(3000);
  await p.evaluate(()=>window.loadTeh?window.loadTeh():null);
  const B=await p.evaluate(()=>JSON.parse(JSON.stringify(AskCore.makeBundle({IND,D,GEO,REG,P,PROVKEY,DALIAS:FZ_DALIAS}))));
  fs.writeFileSync(out,JSON.stringify(B));
  console.log('indicators',B.ind.length,'layers',Object.keys(B.layers).length,'districts',B.dist.length,'tables',Object.keys(B.tables).length,'errors',errs.length,errs.slice(0,3));
  await b.close(); })();
