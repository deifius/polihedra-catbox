/* 2-D façade source-safety and information architecture smoke. */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {buildFaceHtml,sourceAnchor,faceNames,htmlEscape,EnhanceWindows} from '../web/enhance.js';
const malicious='<img src=x onerror=alert(1)>';
const org={id:'test',name:'Test Organization',synthetic:false,facades:[[malicious],['A safe strategy'],['Publisher reported something'],['Unassessed']],
  reported_previews:[{id:1,title:'Publisher said '+malicious,article_url:'javascript:alert(1)',publisher:malicious,exact_passage:malicious,status:'unreviewed'}]};
const detail={propositions:[{proposition_id:'P1',text:malicious,domain:'Integrity',modality:'value',source_url:'https://example.com/a?a=1&b=2'}],
  provisional_sources:[{id:1,text:malicious,source_url:'https://example.com/a'}]};
const facets=org.facades;
const p=buildFaceHtml(org,detail,facets,0);
assert.ok(p.includes('&lt;img src=x onerror=alert(1)&gt;'));
assert.ok(!p.includes(malicious));
assert.ok(p.includes('PROVISIONAL EXACT PASSAGES'));
assert.ok(p.includes('CLASSIFIED SOURCE RECORDS'));
assert.ok(p.includes('https://example.com/a?a=1&amp;b=2'));
const n=buildFaceHtml(org,detail,facets,2);
assert.ok(n.includes('PUBLISHER REPORTING'));
assert.ok(n.includes('NOT A VERIFIED ACTION'));
assert.ok(!n.includes('javascript:'));
assert.equal(sourceAnchor('javascript:alert(1)'), '');
assert.equal(sourceAnchor('https://example.com/test').includes('noopener noreferrer'),true);
assert.equal(faceNames.length,4);
assert.equal(htmlEscape(malicious),'&lt;img src=x onerror=alert(1)&gt;');
assert.equal(typeof EnhanceWindows.prototype.open,'function');
assert.equal(typeof EnhanceWindows.prototype.onKey,'function');
const index=readFileSync(new URL('../web/index.html',import.meta.url),'utf8');
const server=readFileSync(new URL('../polyhedra/webapp.py',import.meta.url),'utf8');
assert.match(index,/id="enhanceLayer"/);
assert.match(index,/id="inspectorEnhance"/);
assert.match(index,/data-context-action="enhance"/);
assert.match(index,/id="trackpadScroll"/);
assert.match(server,/\/enhance.js/);
console.log('Enhance 2-D source safety and controls smoke: OK');
// v0.8.3: a window morph begins at the projected façade trapezoid and
// retracts with a directional wipe. The source is decorative; no untrusted
// publisher HTML gets executed.
const manager=Object.create(EnhanceWindows.prototype);
manager.container={getBoundingClientRect:()=>({left:0,top:0})};
manager.windows=new Map();
let openedFrames,closedFrames,removed=false;
const stubWindow={_data:{windowKey:'test',origin:[{x:120,y:120},{x:220,y:135},{x:240,y:300},{x:100,y:290}]},
  getBoundingClientRect:()=>({left:280,top:150,right:850,bottom:720,width:570,height:570}),
  animate:(frames)=>{if(!openedFrames)openedFrames=frames;else closedFrames=frames;return {finished:Promise.resolve()}},
  remove:()=>{removed=true}};
manager.animateOpen(stubWindow,stubWindow._data.origin);
assert.ok(openedFrames[0].clipPath.includes('polygon('),'source quadrilateral informs opening morph');
assert.ok(openedFrames[0].transform.includes('scale('),'window opens from the source size');
manager.windows.set('test',stubWindow);
manager.close('test',{x:40,y:500},true);
assert.equal(manager.windows.size,0,'outside-click close immediately leaves the active window registry');
assert.ok(closedFrames[1].clipPath.startsWith('polygon('),'close uses a directional wipe');
await Promise.resolve();
assert.equal(removed,true,'closing finishes by removing the DOM window');
const geometrySafe=manager.geometryHtml({tier:'reviewed',pointCount:3,faceCount:1,status:'<script>x</script>',axis:{x:'svd:0',y:'svd:1',z:'svd:2'}});
assert.ok(geometrySafe.includes('&lt;script&gt;'),'geometry metadata is HTML-escaped');
assert.ok(!geometrySafe.includes('<script>'));
assert.match(index,/id="geometryHud"/);
assert.match(index,/data-geo-view="xy"/);
assert.match(index,/id="geometryAlpha"/);
