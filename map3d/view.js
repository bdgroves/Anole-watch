// needs: npm i playwright, and the page served with: python3 -m http.server 8872 --directory docs
// node view.js W H out.jpg cols 'expr|expr|...'   expr: t=12 | x=3 | intro | js:...
const {chromium}=require('playwright');const {execSync}=require('child_process');
(async()=>{const [W,H,out,cols,ex]=[+process.argv[2],+process.argv[3],process.argv[4],+process.argv[5],process.argv[6].split('|')];
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const c=await b.newContext({viewport:{width:W,height:H}});const FONTCSS=["Fraunces","Figtree"].map(n=>{const d='/tmp/fo/fontsource-variable-'+n.toLowerCase()+'-';const g=require('fs').readdirSync('/tmp/fo').find(x=>x.startsWith('fontsource-variable-'+n.toLowerCase())&&!x.endsWith('.tgz'));const F='/tmp/fo/'+g+'/package/files/';const L=require('fs').readdirSync(F);const pick=i=>L.find(x=>x.includes(n==='Fraunces'?'latin-opsz-'+i:'latin-wght-'+i)&&!x.includes('ext'));return ['normal','italic'].map(i=>pick(i)?`@font-face{font-family:"${n}";font-style:${i};font-weight:100 900;src:url(data:font/woff2;base64,${require('fs').readFileSync(F+pick(i)).toString('base64')})}`:'').join('')}).join('');
await c.route(/^https:/,r=>r.request().url().includes('fonts.googleapis')?r.fulfill({contentType:'text/css',body:FONTCSS}):r.abort());const p=await c.newPage();
p.on('console',m=>{const t=m.text();if(m.type()==='error'&&!/ERR_FAILED/.test(t)||/THREE.*rror/.test(t))console.log(t.slice(0,1500))});p.on('pageerror',e=>console.log('ERR',e.message.slice(0,400)));
await p.addInitScript(()=>{const r=window.requestAnimationFrame;window.__q=[];window.requestAnimationFrame=f=>{window.__q.push(f);return 1;};});
await p.goto('http://localhost:8872/index.html');await p.waitForFunction(()=>window.__fly,null,{timeout:120000,polling:200});
const fs=[];for(let i=0;i<ex.length;i++){const t0=Date.now();const r=await p.evaluate(async e=>{const F=window.__fly;const wait=ms=>new Promise(r=>setTimeout(r,ms));
 if(e.startsWith('t='))F.set(+e.slice(2));else if(e.startsWith('x=')){F.explore(+e.slice(2));F.settle();}else if(e.startsWith('js:'))eval(e.slice(3));
 let calm=0;const RR=F.R&&F.R.render;if(RR)F.R.render=()=>{};for(let k=0;k<400;k++){F.step(.05);if(e.startsWith('x=')||F.hold)F.settle();const need=Object.values(F.areas).some(a=>a&&a.busy);calm=need?0:calm+1;if(calm>30)break;await wait(need?60:1);}if(RR)F.R.render=RR;if(F.after){F.after();F.after=null;}F.step(.05);
 return Object.keys(F.areas).filter(k=>F.areas[k]&&F.areas[k].on).join();},ex[i]);
 const f=`/tmp/v${i}.png`;await p.screenshot({path:f});fs.push(f);console.log(ex[i].slice(0,60),((Date.now()-t0)/1000).toFixed(0)+'s',r);}
await b.close();execSync(`montage ${fs.join(' ')} -tile ${cols}x -geometry +3+3 -quality 88 ${out}`);})();
