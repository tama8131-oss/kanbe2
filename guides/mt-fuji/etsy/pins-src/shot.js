const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1000,height:1500}});
for(const n of ['p2','p3','p4']){await p.goto('file://'+process.cwd()+'/'+n+'.html');await p.screenshot({path:n+'.png'});
const o=await p.evaluate(()=>{const w=document.querySelector('.wrap').getBoundingClientRect().bottom,c=document.querySelector('.cta').getBoundingClientRect().top;return [w,c]});console.log(n,o)}
await b.close()})();
