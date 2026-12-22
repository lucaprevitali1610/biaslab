// Rendering a fotogrammi dei video in site/video: node render.js file:///…/video.html cartella_uscita 30 → poi ffmpeg (vedi commit)
const {chromium}=require('playwright');(async()=>{
 const [,,url,outdir,fps,only]=process.argv;const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1});
 p.on('pageerror',e=>console.log('ERR',e.message));
 await p.goto(url+'#render');await p.evaluate(()=>window.ready);await p.addStyleTag({content:'canvas{width:1080px!important;height:1920px!important}'});
 const dur=await p.evaluate(()=>window.DUR);const F=+fps;const list=only?only.split(',').map(Number):[...Array(Math.round(dur*F)).keys()];
 const el=await p.$('canvas');
 for(const f of list){await p.evaluate(t=>render(t),f/F);await el.screenshot({path:`${outdir}/f${String(f).padStart(5,'0')}.png`});}
 await b.close()})();
