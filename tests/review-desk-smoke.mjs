/* DOM/API mock test of the actual review desk: token handling, zero-excerpt
 * diagnosis, escaped untrusted text, rejection, and source-only boundaries. */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const html=readFileSync(new URL('../web/index.html',import.meta.url),'utf8');
const code=readFileSync(new URL('../web/review-desk.js',import.meta.url),'utf8').replace('export class OperatorDesk','class OperatorDesk');
class El{
  constructor(id){this.id=id;this.value='';this.textContent='';this._html='';this.hidden=false;this.disabled=false;this.attrs={};this.dataset={};this.listeners={};this._set=new Set();this.classList={add:x=>this._set.add(x),remove:x=>this._set.delete(x),toggle:(x,on)=>{if(on)this._set.add(x);else this._set.delete(x)}}}
  set innerHTML(v){this._html=v}get innerHTML(){return this._html}
  addEventListener(k,v){this.listeners[k]=v}setAttribute(k,v){this.attrs[k]=v}
}
const elements=Object.fromEntries([...html.matchAll(/\bid="([^"]+)"/g)].map(m=>[m[1],new El(m[1])]));
elements.reviewWorkspace.hidden=true;elements.reviewEmptyGuidance.hidden=true;
const steps=[...html.matchAll(/data-review-step="([^"]+)"/g)].map(m=>{const e=new El('step');e.dataset.reviewStep=m[1];return e});
const panels=[...html.matchAll(/data-review-panel="([^"]+)"/g)].map(m=>{const e=new El('panel');e.dataset.reviewPanel=m[1];return e});
let pending=[{id:11,source_id:1,company_id:'microsoft',status:'pending_review',exact_text:'Our mission is to <img src=x onerror=alert(1)> protect clients across the company.',url:'https://www.sec.gov/test',source_sha256:'a'.repeat(64),excerpt_sha256:'b'.repeat(64)}];
const sources=[{id:1,job_id:1,company_id:'microsoft',company_name:'Microsoft Corporation',url:'https://data.sec.gov/submissions/test.json',sha256:'c'.repeat(64),content_type:'application/json',bytes:1024,fetched_at:'2026-11-25',kind:'sec-filings-index',excerpt_count:0,pending_count:0}];
const jobs=[{id:1,company_id:'microsoft',state:'awaiting_review',sources:1,excerpts:0,summary:'Upstream document exceeded acquisition limit'}];
let reports=[{id:88,company_id:'microsoft',title:'<img src=x onerror=alert(1)> Microsoft reported plan',article_url:'https://publisher.org/test',publisher:'publisher.org',status:'unreviewed',exact_passage:'Microsoft announced a study of safety conditions, the publisher reported.',source_sha256:'a'.repeat(64),classification:'reported_action_candidate'}];
const headers=[];
const fetch=async(path,opts={})=>{
  const hdr=opts.headers||{};headers.push({path,auth:hdr.Authorization});
  if(path.startsWith('/api/admin/')&&hdr.Authorization!=='Bearer example-operator-key-0123456789')return {ok:false,status:401,json:async()=>({error:'Unauthorized'})};
  let value={};
  if(path==='/api/admin/session')value={operator_authorized:true};
  else if(path==='/api/admin/acquisition/sources')value={sources};
  else if(path==='/api/admin/acquisition/excerpts')value={excerpts:pending};
  else if(path==='/api/admin/research/suggestions')value={suggestions:[]};
  else if(path==='/api/admin/research/proposals')value={proposals:[]};
  else if(path==='/api/admin/observations')value={reports};
  else if(path==='/api/admin/observations/review'){const data=JSON.parse(opts.body);assert.equal(data.lead_id,88);assert.equal(data.decision,'rejected');reports=reports.map(r=>({...r,status:'rejected'}));value={lead_id:88,status:'rejected',action_verified:false};}
  else if(path==='/api/acquisition/jobs')value={jobs};
  else if(path==='/api/admin/acquisition/reject'){
    const payload=JSON.parse(opts.body);assert.equal(payload.excerpt_id,11);assert.equal(payload.note,'Document context is not suitable for this study.');
    pending=pending.map(e=>({...e,status:'rejected'}));value={excerpt_id:11,status:'rejected',published:false};
  }else throw Error(`Unexpected ${path}`);
  return {ok:true,status:200,json:async()=>value};
};
const document={getElementById:id=>elements[id],querySelectorAll:sel=>{
  if(sel==='[data-review-step]')return steps;
  if(sel==='[data-review-panel]')return panels;
  if(sel==='[data-report-review]')return [...elements.reviewReports.innerHTML.matchAll(/data-report-review="(\d+)" data-decision="([^"]+)"/g)].map(m=>{const e=new El('review');e.dataset.reportReview=m[1];e.dataset.decision=m[2];return e});
  if(sel==='[data-reject-excerpt]')return [...elements.reviewExcerpts.innerHTML.matchAll(/data-reject-excerpt="(\d+)"/g)].map(m=>{const e=new El('reject');e.dataset.rejectExcerpt=m[1];return e});
  return [];
}};
const window={listeners:{},addEventListener(name,callback){this.listeners[name]=callback},confirm:()=>false};
const ctx=vm.createContext({document,window,fetch,URL,console});
vm.runInContext(code+'\nthis.OperatorDesk=OperatorDesk;',ctx);
let acquireTarget='';
const desk=new ctx.OperatorDesk({getCompanies:()=>[{id:'microsoft',name:'Microsoft Corporation',verified_identity:false}],onAcquire:id=>{acquireTarget=id}});
assert.equal(elements.reviewWorkspace.hidden,true);
elements.reviewToken.value='invalid';await desk.unlock();assert.equal(desk.authorized,false);assert.equal(elements.reviewToken.value,'');
elements.reviewToken.value='example-operator-key-0123456789';await desk.unlock();
assert.equal(desk.authorized,true);assert.equal(elements.reviewToken.value,'');
assert.equal(elements.reviewWorkspace.hidden,false);assert.equal(elements.reviewEmptyGuidance.hidden,false);
assert.match(elements.reviewSources.innerHTML,/sec-filings-index/);
assert.match(elements.reviewJobs.innerHTML,/Upstream document exceeded acquisition limit/);
assert.match(elements.reviewExcerpts.innerHTML,/&lt;img src=x onerror=alert\(1\)&gt;/);
assert.match(elements.reviewReports.innerHTML,/&lt;img src=x onerror=alert\(1\)&gt;/);
assert.doesNotMatch(elements.reviewReports.innerHTML,/<img src=x/);
assert.doesNotMatch(elements.reviewExcerpts.innerHTML,/<img src=x/);
assert.equal(headers.find(x=>x.path==='/api/admin/acquisition/sources').auth,'Bearer example-operator-key-0123456789');
elements.reviewCompany.value='microsoft';elements.reviewCompany.onchange();
assert.match(elements.reviewCount.textContent,/1 pending excerpts/);
elements.reviewAcquireMore.onclick();assert.equal(acquireTarget,'microsoft');
await desk.perform('/api/admin/acquisition/reject',{excerpt_id:11,note:'Document context is not suitable for this study.'},'Rejected');
await desk.perform('/api/admin/observations/review',{lead_id:88,decision:'rejected',note:'The original publisher attribution is untrustworthy for this study.'},'Rejected report');
assert.match(elements.reviewReports.innerHTML,/rejected/);
assert.match(elements.reviewExcerpts.innerHTML,/REJECTED/);
window.listeners.pagehide();assert.equal(desk.authorized,false);assert.equal(elements.reviewWorkspace.hidden,true);
assert.equal(elements.reviewExcerpts.innerHTML,'');assert.equal(desk.token,'');
console.log('Operator Desk mock: OK, token hygiene, protected inventory, zero-excerpt diagnosis, safe rendering, rejection and lock');
