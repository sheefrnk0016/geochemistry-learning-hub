process.on('uncaughtException',error=>{console.error(error.name+': '+error.message);process.exit(1);});
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {createRequire} from 'node:module';
import * as M from '../docs/assets/models.mjs';
import {calculate} from '../docs/assets/lab.mjs';
import {CONCEPTS,GUIDES,matchConcepts} from '../docs/assets/knowledge.mjs';
const require=createRequire(import.meta.url),katex=require('../docs/assets/vendor/katex/katex.min.js');
let checks=0;
function close(a,b,tol=1e-9){assert.ok(Math.abs(a-b)<=tol*Math.max(1,Math.abs(b)),`${a} != ${b}`);checks++;}
close(M.decay(2,1).parent,25);close(M.decay(0,10).parent,100);close(M.decay(2,1).parent+M.decay(2,1).daughter,100);
for(const d of [.01,.1,1,2,5])for(const f of [.02,.1,.5,.99,1]){const r=M.rayleigh(f,d);close(f*r.liquid+(1-f)*r.solidMean,1);const m=M.batchMelt(f,d);close(f*m.liquid+(1-f)*m.residue,1);}
close(M.rayleigh(.5,.2).liquid,1.7411011265922482);close(M.batchMelt(.1,.1).liquid,1/.19);close(M.isotopeMix(0,10,.71,80,.704),.704);close(M.isotopeMix(1,10,.71,80,.704),.71);close(M.isotopeMix(.5,1,.71,1,.704),.707);
close(M.isochron(0,1000,.705),.705);close(M.isochron(5,0,.705),.705);close(M.acid(6,6).acid,.5);close(M.acid(6,6).base,.5);
for(const ph of [0,4,7,8.1,10,14]){const d=M.carbonate(ph);close(d.a0+d.a1+d.a2,1);close(d.co2+d.bicarbonate+d.carbonate,.002);}
close(M.saturation(-3,Math.log10(3.3e-6)).si,0);close(M.ionic(.01,.01),.04);close(M.davies(0),1);close(M.davies(.1,2),M.davies(.1,1)**4);
for(const k1 of [.01,.1,1])for(const k2 of [.01,.1,1])for(const t of [0,5,50]){const n=M.nitrogen(t,k1,k2);close(n.nh4+n.no2+n.no3,100);assert.ok(Math.min(n.nh4,n.no2,n.no3)>-1e-10);checks++;}
close(M.nitrogen(0,.2,.1).nh4,100);close(M.ageDepth(20,5),4);close(M.calibration(500,10,50),45);close(M.calibration(20,10,50),-3);close(M.luminescence(60,2),30);close(M.luminescence(60,2,10),25);assert.throws(()=>M.luminescence(5,2,10));checks++;
for(const c of [.2,.3,.4,.7,.8]){const l=M.lever(c);close(l.solid+l.liquid,1);close(l.solid*.2+l.liquid*.8,c);}assert.equal(M.lever(.1).outside,true);checks++;
close(M.optical(0).intensity,0);close(M.optical(90).intensity,0);close(M.optical(45,27.5,.01).intensity,1);close(M.optical(45,30,.01).retardation,300);
for(const lab of M.LABS){
 const base=Object.fromEntries(lab.controls.map(c=>[c[0],c[4]]));
 for(const which of [3,4,2]){const values=Object.fromEntries(lab.controls.map(c=>[c[0],c[which]])),result=calculate(lab.id,values);assert.ok(!/NaN|Infinity/.test(result.html+result.readout),lab.id);checks++;}
 katex.renderToString(lab.formula,{throwOnError:true,strict:'ignore'});checks++;
}
for(const c of CONCEPTS)if(c.formula){katex.renderToString(c.formula,{throwOnError:true,strict:'ignore'});checks++;}
const reviews=JSON.parse(fs.readFileSync(new URL('./content/reviews.json',import.meta.url)));
for(const r of Object.values(reviews)){for(const b of Object.values(r.blocks))if(b.latex){katex.renderToString(b.latex,{throwOnError:true,strict:'ignore'});checks++;}for(const e of r.explanation)if(e.latex){katex.renderToString(e.latex,{throwOnError:true,strict:'ignore'});checks++;}}
assert.equal(Object.keys(GUIDES).length,18);checks++;assert.ok(!matchConcepts('The solid and liquid phase are in equilibrium.').some(c=>c.id==='ph'));checks++;
console.log(JSON.stringify({passed:true,checks,models:M.LABS.length,concepts:CONCEPTS.length,guides:Object.keys(GUIDES).length,reviewedPages:Object.keys(reviews).length}));
