/* DOM/API integration smoke with stubbed 3D engine and fake HTML controls.
 * No browser pixel test: Chromium is blocked by this runner's policy.
 */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const html=readFileSync(new URL('../web/index.html',import.meta.url),'utf8');
const code=readFileSync(new URL('../web/app.js',import.meta.url),'utf8');
class FakeEl {
  constructor(id){this.id=id;this._html='';this._targets={};this.textContent='';this.value='';this.disabled=false;this.checked=false;this.hidden=false;this.options=[];this.style={};this.events={};this.scrollTop=0;this.tagName='DIV';this._classes=new Set();this.classList={toggle:(x,on)=>{if(on===undefined)on=!this._classes.has(x);if(on)this._classes.add(x);else this._classes.delete(x);return on},add:x=>this._classes.add(x),remove:x=>this._classes.delete(x),contains:x=>this._classes.has(x)};this.dataset={};this.attributes={};}
  addEventListener(name,fn){this.events[name]=fn}
  getBoundingClientRect(){if(this.id==='scene')return {left:0,top:0,right:1500,bottom:850,width:1500,height:850};if(this.id==='spatialPanel')return {left:20,top:80,right:this._classes.has('is-collapsed')?70:265,bottom:750,width:this._classes.has('is-collapsed')?50:245,height:670};if(this.id==='inspector')return {left:1160,top:80,right:1480,bottom:630,width:320,height:550};if(this.id==='investigateWidget')return {left:280,top:80,right:800,bottom:650,width:520,height:570};return {left:0,top:0,right:0,bottom:0,width:0,height:0}}
  contains(){return false}
  focus(){this.focused=true}
  setAttribute(k,v){this.attributes[k]=v} 
  set innerHTML(v){this._html=v;this._targets={};const items=[...v.matchAll(/<option value="([^"]+)"/g)].map(m=>({value:m[1]}));if(items.length){this.options=items;this.value=items[0].value;}}
  get innerHTML(){return this._html;}
  querySelector(selector){return this.querySelectorAll(selector)[0]||null}
  querySelectorAll(selector){
    if(this._targets[selector])return this._targets[selector];
    if(selector==='[data-visibility-id]')return this._targets[selector]=[...this._html.matchAll(/data-visibility-id="([^"]+)"([^>]*)>/g)]
      .map(m=>({dataset:{visibilityId:m[1]},checked:/\bchecked\b/.test(m[2]),onchange:null}));
    if(selector==='[data-focus-id]')return this._targets[selector]=[...this._html.matchAll(/data-focus-id="([^"]+)"/g)]
      .map(m=>({dataset:{focusId:m[1]},onclick:null}));
    return [];
  }
}
const ids=[...html.matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);
const elements=Object.fromEntries(ids.map(id=>[id,new FakeEl(id)]));
Object.assign(elements.layout,{value:'semantic'});
Object.assign(elements.nameLabels,{value:'hover'});
Object.assign(elements.focus,{value:'all'});
Object.assign(elements.priority,{value:'3'});
Object.assign(elements.archiveFilter,{value:'all'});
Object.assign(elements.idleMinutes,{value:'5'});
Object.assign(elements.workerDuty,{value:'30'});
const documentNodes=new Map();
const document={hidden:false,events:{},getElementById:id=>elements[id]||(elements[id]=new FakeEl(id)),
   querySelectorAll:(sel)=>{
     if(!documentNodes.has(sel)){
       const dataKey=sel.match(/^\[data-([\w-]+)\]$/)?.[1];
       const camel=dataKey?.replace(/-([a-z])/g,(_,c)=>c.toUpperCase());
       const regex=dataKey?new RegExp(`data-${dataKey}="([^"]+)"`,'g'):null;
       const entries=regex?[...html.matchAll(regex)].map((m,i)=>{const n=new FakeEl(`test-${dataKey}-${i}`);n.dataset[camel]=m[1];return n}):[];
       documentNodes.set(sel,entries);
     }
     return documentNodes.get(sel);
   },
   querySelector:sel=>sel==='.scene-wrap'?(elements.sceneWrap||(elements.sceneWrap=new FakeEl('sceneWrap'))):({value:'directed'}),
   addEventListener(name,fn){this.events[name]=fn}
};
const timers=[];const storage=new Map();
const localStorage={getItem:key=>storage.get(key)||null,setItem:(key,value)=>storage.set(key,value)};
let currentRevision=4,companyCount=2,sourceSuggestions=[];
const original={id:'vaisala',name:'Vaisala Oyj',ticker:'VAIAS',stage:'declarations_characterized',
    publication_status:'preliminary_unreviewed',declaration_count:50,observation_count:0,
    compute_eligible:true,queue_points:0,domains:{People:20},projection:null,synopsis:'Preliminary source-backed profile.'};
const second={...original,id:'test',name:'Test Organization',stage:'requested',declaration_count:0,
    publication_status:'not_published',compute_eligible:false,synopsis:'Awaiting sources.'};
const fresh={...second,id:'fresh',name:'Fresh Research Org',ticker:'FRESH'};
const response=value=>Promise.resolve({ok:true,json:async()=>value});
const fetch=async(url,opts={})=>{
  if(url.startsWith('/api/atlas')){
    const list=companyCount===2?[original,second]:[original,second,fresh];
    return response({schema_version:'0.6.2',revision:currentRevision,organizations:list,
      total:list.length,next_offset:null});
  }
  if(url==='/api/status')return response({revision:currentRevision,operator_reviewed_publications:0,
    pending_research_review:0,pending_evidence_review:sourceSuggestions.length,unreviewed_compute_submissions:0});
  if(url==='/api/queue')return response([]);
  if(url.startsWith('/api/acquisition/jobs'))return response({jobs:[],coordinator_enabled:true,requires_catnap:false});
  if(url==='/api/acquisition/start')return response({job_id:7,state:'queued',queued_new:true,coordinator_enabled:true,message:'Server-side acquisition queued'});
  if(url==='/api/catnap/submissions')return response({submissions:[]});
  if(url==='/api/research/suggest'){
    sourceSuggestions.push(JSON.parse(opts.body));return response({suggestion_id:1,status:'pending_review',public:false});
  }
  throw Error('Unexpected request '+url);
};
class GibsonScene {
  constructor(){this.mode='demo';this.motion=true;this.selected=null;this.towers=[];}
  setData(orgs,mode,preserve){this.towers=orgs;this.mode=mode;this.preserve=preserve;}
  setLayout(){}
  setNameLabels(mode){this.nameLabels=mode;}
  setHeightMode(mode){this.heightMode=mode;}
  setVisibility(hidden){this.hidden=new Set(hidden);}
  setFocusOffsetNdc(x){this.focusNdc=x;}
  resize(){}
  resetCamera(){}
  select(){}
  focusPoint(){}
  setMotion(v){this.motion=v;}
  setTrackpadScroll(v){this.trackpadScroll=v;}
}
const testCode=code.replace(/^import \{GibsonScene\} from '\/scene.js';/,'').replace(/^import \{OperatorDesk\} from '\/review-desk.js';/m,'').replace(/^import \{EnhanceWindows\} from '\/enhance.js';/m,'');
const context=vm.createContext({document,fetch,localStorage,GibsonScene,EnhanceWindows:class {constructor(){this.windows=new Map()} open(){} update(){}},OperatorDesk:class {constructor(){} populateCompanies(){} open(){} navigate(company,step,job){this.lastNavigation={company,step,job}}},console,
  Worker:class{},setInterval:(fn,ms)=>timers.push({fn,ms}),
  setTimeout:(fn)=>{return 12},clearTimeout:()=>{},
  Date,Math,Number,JSON,String,URL,Promise,Map,Set,Object,Array,Error,
});
vm.runInContext(testCode,context,{filename:'web/app.js'});
for(let i=0;i<5;i++)await new Promise(resolve=>setTimeout(resolve,0));
assert.equal(elements.databaseStatus.textContent,'SHARED ARCHIVE / REV 4');
assert.match(elements.archiveList.innerHTML,/Vaisala Oyj/);
assert.match(elements.archiveList.innerHTML,/Test Organization/);
assert.equal(elements.catnapState.textContent,''); // no consent was requested
// Cockpit defaults: investigation is docked, Observatory absent, no implicit compute.
assert.equal(elements.investigateWidget._classes.has('is-docked'),true);
assert.equal(elements.inspector._classes.has('is-hidden'),true);
assert.equal(elements.investigateDock.hidden,false);
elements.investigateDock.onclick();
assert.equal(elements.investigateWidget._classes.has('is-docked'),false);
assert.equal(elements.investigateDock.hidden,true);
const stepButtons=document.querySelectorAll('[data-investigate-step]');
const contributeStep=stepButtons.find(x=>x.dataset.investigateStep==='contribute');
contributeStep.onclick();
assert.equal(elements.investigateText.focused,undefined); // only the explicit dock request focuses
assert.equal(document.querySelectorAll('[data-step-panel]').find(x=>x.dataset.stepPanel==='contribute').hidden,false);
elements.toggleInvestigate.onclick();
assert.equal(elements.investigateWidget._classes.has('is-docked'),true);
// Pinning keeps the form visible when the user returns to the city.
elements.investigateDock.onclick();
elements.pinInvestigate.onclick();
elements.scene.events.pointerdown();
assert.equal(elements.investigateWidget._classes.has('is-docked'),false);
elements.pinInvestigate.onclick();
elements.scene.events.pointerdown();
assert.equal(elements.investigateWidget._classes.has('is-docked'),true);
// Both workspace and navigation shortcuts have explicit accessible buttons.
elements.toggleSpatial.onclick();
assert.equal(elements.spatialPanel._classes.has('is-collapsed'),true);
elements.toggleSpatial.onclick();
assert.equal(elements.spatialPanel._classes.has('is-collapsed'),false);
elements.exploreMode.onclick();
assert.equal(elements.sceneWrap._classes.has('explore-mode'),true);
elements.restoreWorkspace.onclick();
assert.equal(elements.sceneWrap._classes.has('explore-mode'),false);
assert.equal(elements.suggestCompany.options.length,2);
assert.equal(elements.orgVisibleCount.textContent,'36 / 36');
assert.match(elements.orgList.innerHTML,/SIM · ALCYON RESEARCH/);
// Visibility is local to this browser and does not touch the shared archive.
elements.orgHideAll.onclick();
assert.equal(elements.orgVisibleCount.textContent,'0 / 36');
assert.equal(elements.sceneBadge.textContent,'SIMULATED / NO REAL-WORLD ASSESSMENTS');
elements.orgShowAll.onclick();
assert.equal(elements.orgVisibleCount.textContent,'36 / 36');
const one=elements.orgList.querySelectorAll('[data-visibility-id]')[0];
one.checked=false;one.onchange();
assert.equal(elements.orgVisibleCount.textContent,'35 / 36');
assert.match(storage.get('cca:view:v08'),/demo-01/);
elements.nameLabels.value='off';elements.nameLabels.onchange();
assert.match(storage.get('cca:view:v08'),/"nameLabels":"off"/);
// Search changes only the menu list, not the number of city structures.
elements.orgFilter.value='LIMINAL';elements.orgFilter.oninput();
assert.match(elements.orgList.innerHTML,/LIMINAL/);
assert.equal(elements.orgVisibleCount.textContent,'35 / 36');
elements.orgFilter.value='';elements.orgFilter.oninput();
// A public source suggestion never appears as an archive proposition.
elements.suggestCompany.value='vaisala';elements.suggestDomain.value='Governance';
elements.suggestModality.value='commitment';elements.suggestText.value='An evidence-backed, public company commitment.';
elements.suggestUrl.value='https://example.org';
await elements.suggestEvidence.onclick();
assert.equal(sourceSuggestions.length,1);
assert.match(elements.suggestMessage.textContent,/PENDING REVIEW/);
// v0.7.2 status actions route to the right organization and review stage.
const deepLink={dataset:{ccaAction:'sources',ccaCompany:'test',ccaJob:'27'}};
document.events.click({target:{closest:()=>deepLink},preventDefault:()=>{}});
const routed=vm.runInContext('operatorDesk.lastNavigation',context);
assert.equal(routed.company,'test');
assert.equal(routed.step,'sources');
assert.equal(routed.job,27);
// Server revision changes cause automatic refresh without losing mode.
elements.realMode.onclick();
companyCount=3;currentRevision=5;
await timers.find(t=>t.ms===10000).fn();
for(let i=0;i<4;i++)await new Promise(resolve=>setTimeout(resolve,0));
assert.equal(elements.databaseStatus.textContent,'SHARED ARCHIVE / REV 5');
assert.match(elements.archiveList.innerHTML,/Fresh Research Org/);
assert.equal(elements.sceneBadge.textContent,'SHARED SOURCE-BACKED / UNASSESSED');
assert.equal(elements.orgVisibleCount.textContent,'3 / 3');
elements.orgHideAll.onclick();
assert.equal(elements.orgVisibleCount.textContent,'0 / 3');
elements.demoMode.onclick();
assert.equal(elements.orgVisibleCount.textContent,'35 / 36');
elements.realMode.onclick();
assert.equal(elements.orgVisibleCount.textContent,'0 / 3');
elements.orgShowAll.onclick();
const focusRow=elements.orgList.querySelectorAll('[data-focus-id]')[0];
// The focus button remains available even if the corresponding building was hidden.
assert.equal(focusRow.dataset.focusId,'vaisala');
assert.equal(elements.orgVisibleCount.textContent,'3 / 3');
elements.demoMode.onclick();
const demoFocus=elements.orgList.querySelectorAll('[data-focus-id]')[0];
demoFocus.onclick();
assert.match(elements.inspectName.textContent,/ALCYON/);
assert.equal(elements.inspector._classes.has('is-hidden'),false);
assert.equal(elements.inspector._classes.has('is-summary'),true);
elements.inspectorExpand.onclick();
assert.equal(elements.inspector._classes.has('is-summary'),false);
elements.inspectorCollapse.onclick();
assert.equal(elements.inspector._classes.has('is-summary'),true);
elements.orgOnlySelected.onclick();
assert.equal(elements.orgVisibleCount.textContent,'1 / 36');
elements.orgHideAll.onclick();
assert.equal(elements.orgVisibleCount.textContent,'0 / 36');
assert.equal(elements.inspectName.textContent,'The Gibson City');
// Acquisition command is explicit and needs no browser Catnap consent.
elements.realMode.onclick();
elements.investigateFocus.value='all';elements.investigatePriority.value='5';
vm.runInContext("investigateCompanyId='vaisala'",context);
await elements.investigateAcquire.onclick();
assert.match(elements.acquisitionMessage.textContent,/Job #7/);
assert.equal(elements.catnapConsent.checked,false);
console.log('Shared app DOM/API mock smoke: OK, shared refresh, visibility, labels, focus/solo, source suggestions');
