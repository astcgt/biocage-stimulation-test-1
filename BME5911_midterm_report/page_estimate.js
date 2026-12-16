// Usage: NODE_PATH=... node page_estimate.js <report dir> en|zh  (no renderer on the server; Carlito/Calibri metrics)
// rough page estimate for build15 output (Carlito metrics), simulates page breaks for unsplittable images
const path=require('path'),fs=require('fs');
const DIR=process.argv[2]; const lang=process.argv[3]||'en';
const blocks=require(path.join(DIR,'content15.js'));
const pngSize=f=>{const b=fs.readFileSync(f);return {w:b.readUInt32BE(16),h:b.readUInt32BE(20)}};
const L=o=>typeof o==='string'?o:(o[lang]||o.en||'');
const clean=s=>s.replace(/\*\*/g,'').replace(/\[\[([^|]*)\|[^\]]*\]\]/g,'$1').replace(/\{\{([^}]*)\}\}/g,'$1').replace(/<<[FT]:[^>]*>>/g,'99');
const cjk=s=>(s.match(/[　-鿿＀-￯]/g)||[]).length;
function lines(s,pt,widthPt){s=clean(s);const n=cjk(s);const wpx=(s.length-n)*pt*0.45+n*pt*1.0;return Math.max(1,Math.ceil(wpx/widthPt*1.0));}
const W=511,H=691,FW=504;let y=0,page=1,waste=0;const log=[];
const cat={};let cur="x";
function add(h,split=true){ cat[cur]=(cat[cur]||0)+h; if(!split&&y+h>H){waste+=H-y;page++;y=0;} y+=h; while(y>H){y-=H;page++;} }
let refs=null;
for(const b of blocks){
 cur=b.t; switch(b.t){
 case 'linkbox': add(14+Math.ceil(b.items.length/b.cols)*13+5);break;
 case 'h1': add(8+13*1.25+4,false);break;
 case 'h2': add(7+11*1.25+2.5,false);break;
 case 'h3': add(5+10*1.25+2,false);break;
 case 'p': add(lines(L(b),10,W)*12.2+3.5);break;
 case 'status': add(lines(L(b),9,W)*11.3+3);break;
 case 'bullets': for(const it of b.items) add(lines(L(it),10,W-18)*12.2+1.5);break;
 case 'figure':{const s=pngSize(path.join(DIR,b.files[0]));const w=FW*(b.width||1);const h=s.h*w/s.w;const cap=lines(L(b),8.5,W)*9.7+7;
   if(y+h+3+cap>H){waste+=H-y;page++;y=0;} log.push(`p${page} fig ${path.basename(b.files[0])} ${h.toFixed(0)}pt cap ${cap.toFixed(0)}`); add(h+4+cap);break;}
 case 'table':{const tot=b.widths.reduce((a,c)=>a+c,0);const cw=b.widths.map(x=>x*W/tot-6);
   let th=lines(L(b.title),9,W)*11+7; const rowh=r=>Math.max(...r.map((o,i)=>lines(L(o),8,cw[i])))*8.6+2.6;
   th+=rowh(b.header); add(th,false); for(const r of b.rows) add(rowh(r),false);
   if(b.note) add(lines(L(b.note),7.5,W)*8.1+6); else add(3); log.push(`p${page} table ${clean(L(b.title)).slice(0,30)}`);break;}
 case 'refshead': add(8+13*1.25+4,false); refs=true;break;
 case 'refs':{let t=0;for(const r of b.items) t+=lines(L(r),7.5,W/2-14)*8.75+1; add(t/2+10);break;}
 }
}
for(const k in cat) console.log(k,(cat[k]/H).toFixed(2));
console.log(log.join('\n')); console.log(`pages ~ ${page} + ${(y/H).toFixed(2)} (last page fill), waste ${(waste/H).toFixed(2)} pages`);
