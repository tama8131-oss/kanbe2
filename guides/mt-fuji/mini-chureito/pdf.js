const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file://'+process.argv[2]);await p.pdf({path:process.argv[3],preferCSSPageSize:true,printBackground:true});
const o=await p.evaluate(()=>[...document.querySelectorAll('.pg')].map((s,i)=>{const r=s.getBoundingClientRect();let m=0;s.querySelectorAll('.in > *').forEach(e=>{m=Math.max(m,e.getBoundingClientRect().bottom-r.top)});return [i+1,Math.round(m),Math.round(r.height)]}));
console.log(JSON.stringify(o));await b.close()})();