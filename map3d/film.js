// needs: npm i playwright, and the page served with: python3 -m http.server 8872 --directory docs
// node film.js W H fps out-dir 't0,t1,seconds;t0,t1,seconds'   frames as jpg, controls hidden
const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const [W,H,fps,dir,segs]=[+process.argv[2],+process.argv[3],+process.argv[4],process.argv[5],process.argv[6].split(';').map(s=>s.split(',').map(Number))];fs.mkdirSync(dir,{recursive:true});
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const p=await b.newPage({viewport:{width:W,height:H}});await p.route(/^https:/,r=>r.abort());
await p.addInitScript(()=>{window.requestAnimationFrame=()=>1;});await p.goto('http://localhost:8872/index.html');await p.waitForFunction(()=>window.__fly,null,{timeout:120000,polling:200});await p.addStyleTag({content:'#top,#home,#bar,#cap,#labels,#shade,#sea{display:none!important}'});
let n=0;const T=Date.now();for(const [a,c,s] of segs){await p.evaluate(async a=>{const F=window.__fly,w=ms=>new Promise(r=>setTimeout(r,ms));F.set(a);F.fly(a);F.S.play=false;const r=F.R.render;F.R.render=()=>{};let calm=0;for(let k=0;k<500;k++){F.step(.05);const need=Object.values(F.areas).some(x=>x&&x.busy);calm=need?0:calm+1;if(calm>30)break;await w(need?60:1);}F.R.render=r;},a);
 const m=Math.round(s*fps);for(let i=0;i<m;i++){const d=await p.evaluate(([t,dt])=>{const F=window.__fly;F.S.t=t;F.step(dt);return F.R.domElement.toDataURL('image/jpeg',.93);},[a+(c-a)*i/m,1/fps]);fs.writeFileSync(`${dir}/${String(n++).padStart(4,'0')}.jpg`,Buffer.from(d.split(',')[1],'base64'));}}
console.log(n,'frames',((Date.now()-T)/1000).toFixed(0)+'s');await b.close();})();
