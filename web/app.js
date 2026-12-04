import {GibsonScene} from '/scene.js';
import {OperatorDesk} from '/review-desk.js';
import {EnhanceWindows} from '/enhance.js';
const $=id=>document.getElementById(id);
const esc=v=>String(v??'').replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
const get=async path=>{const r=await fetch(path,{cache:'no-store'});if(!r.ok)throw Error(`HTTP ${r.status}`);return r.json()};
const post=async(path,data)=>{const headers={'Content-Type':'application/json'};if(authState.csrf)headers['X-CCA-CSRF']=authState.csrf;const r=await fetch(path,{method:'POST',headers,body:JSON.stringify(data)});const result=await r.json();if(!r.ok)throw Error(result.error||`HTTP ${r.status}`);return result};
function safeLink(url){try{const u=new URL(url);if(['http:','https:'].includes(u.protocol))return `<a href="${esc(u.href)}" target="_blank" rel="noopener noreferrer">VIEW PUBLIC SOURCE ↗</a>`}catch{}return '<span class="muted">No valid source URL</span>'}
function hash(s){let h=2166136261;for(const c of s){h=Math.imul(h^c.charCodeAt(0),16777619)}return h>>>0}
const prng=s=>(hash(s)%99991)/99991;
const fakeWords=['ALCYON','MARGINALIA','SPECTRUM','PARALLAX','KITE','VESPER','NORTHLIGHT','ORBITAL','MONAD','UMBRA','TESSERA','OBLIQUE','AEON','MERIDIAN','HALCYON','CELADON','SIGNAL','ESTUARY','LIMINAL','VESICA','RADIANT','CIPHER','ARC','CYGNUS','LANTERN','ION','QUARTZ','POLARIS','HELIX','LYRA','CITADEL','ASTRA','EMBER','THRESHOLD','MORPHIC','KINETIC'];
const suffix=['RESEARCH','SYSTEMS','HOLDINGS','WORKS','COLLECTIVE','INDUSTRIES'];
const sampleDims=['environment','governance','people','finance','transparency','innovation'];
const labels={environment:'Environmental conduct',governance:'Governance',people:'Labor & people',finance:'Financial priorities',transparency:'Transparency',innovation:'Innovation'};
function simulatedCity(){return Array.from({length:36},(_,i)=>{const id='demo-'+String(i+1).padStart(2,'0');const features={};for(const d of sampleDims)features[d]=Math.max(-1,Math.min(1,(prng(id+d)-.5)*2));const name='SIM · '+fakeWords[i]+' '+suffix[i%6];return {id,name,ticker:'SIM',jurisdiction:'Synthetic',stage:'synthetic',synthetic:true,group:i%6,scale:.22+prng(id+'scale')*.75,demoGeo:[prng(id+'lat')*2-1,prng(id+'lon')*2-1],features,declaration_count:8+Math.floor(prng(id+'claims')*70),observation_count:4+Math.floor(prng(id+'acts')*34),assessments:{hypocrisy:null,corruption:null,capture:null},facades:[[
  'SIMULATED PRINCIPLE: HUMAN WELFARE','SIMULATED VALUE: ECOLOGICAL STEWARDSHIP','SIMULATED VALUE: TRANSPARENT GOVERNANCE'],['SIMULATED GOAL: REDUCE EMISSIONS','SIMULATED COMMITMENT: REPORT PROGRESS','SIMULATED STRATEGIC TARGET'],['SYNTHETIC EVENT STREAM: DEMONSTRATION ONLY','SIMULATED PROCUREMENT EVENT','SIMULATED ANNUAL REPORT'],['NO REAL FINDING OR ALLEGATION','SIMULATED VECTOR DIFFERENCE','EXAMPLE ONLY / NOT A SCORE']]}})}
const LOCAL_VIEW_KEY='cca:view:v08';
let authState={signed_in:false,csrf:null,user:null,login_available:false};
let cloudView=null,sessionReady=false,cloudSaveTimer=null;
function loadViewSettings(){try{return cloudView||JSON.parse(localStorage.getItem(LOCAL_VIEW_KEY)||localStorage.getItem('cca:view:v071')||localStorage.getItem('cca:view:v06')||localStorage.getItem('cca:view:v051')||localStorage.getItem('cca:view:v05')||'{}')}catch{return {}}}
function saveViewSettings(){try{localStorage.setItem(LOCAL_VIEW_KEY,JSON.stringify({
  mode,layout:$('layout').value,x:$('axisX').value,y:$('axisY').value,z:$('axisZ').value,
  nameLabels:$('nameLabels').value,heightMode:$('heightMode').value,hiddenDemo:[...hiddenOrgIds.demo],hiddenReal:[...hiddenOrgIds.real],
  spatialCollapsed:cockpit.spatialCollapsed,trackpadScroll:$('trackpadScroll').value,navigationFeel:$('navigationFeel').value,
}));
  if(sessionReady&&authState.signed_in){
    clearTimeout(cloudSaveTimer);
    cloudSaveTimer=setTimeout(()=>{const settings=loadLocalViewOnly();post('/api/me/view',{settings})
      .then(()=>{$('cloudViewStatus').textContent='Saved view synchronized to your account.'})
      .catch(e=>{$('cloudViewStatus').textContent='Unable to sync view: '+e.message})},850);
  }
}catch{}}
function loadLocalViewOnly(){try{return JSON.parse(localStorage.getItem(LOCAL_VIEW_KEY)||'{}')}catch{return {}}}
let operatorDesk=null,enhanced=null;
let dataset=null,scene=null,mode='demo',selected=null,selectedPoint=null,details=new Map(),inspectorTab='evidence',archiveItems=[],remoteArchiveResults=null,archiveSearchEpoch=0,archiveShown=100,catnapActive=false,worker=null,workerBusy=false,lastActivity=Date.now(),lastTask=0,completed=0,completedTasks=new Set(),workerResult=null,appView='city',claimedTask=null,workEpoch=0,refreshing=false,investigateMatches=[],investigateCompanyId='',investigateLastQuery='';
const MAX_CITY_ORGS=1800;
const sample=simulatedCity();
const hiddenOrgIds={demo:new Set(),real:new Set()};
const cockpit={investigationOpen:false,investigationPinned:false,step:'find',spatialCollapsed:false,inspectorExpanded:false,explore:false,contextOrg:null,toastTimer:null};
const visibleOrganizations=()=>(mode==='demo'?sample:(dataset?.organizations||[]));

function canonicalOrganizationQuery(raw){
  const input=String(raw||'').trim();
  if(!input)return '';
  try{
    const u=new URL(input);
    const host=u.hostname.replace(/^www\./i,'').split('.')[0]||u.hostname;
    return host.replace(/[-_]+/g,' ');
  }catch{return input.replace(/^nyse:|^nasdaq:/i,'').trim()}
}
function currentInvestigateCompany(){
  const all=dataset?.organizations||[];
  return all.find(o=>o.id===investigateCompanyId)||all.find(o=>o.id===selected)||null;
}
function setInvestigateCompany(id){
  investigateCompanyId=id||'';
  renderInvestigateResults();
}
function applyVisibility({render=true}={}){
  const organizations=visibleOrganizations(),ids=new Set(organizations.map(o=>o.id));
  scene?.setVisibility(hiddenOrgIds[mode]);
  if(selected&&(!ids.has(selected)||hiddenOrgIds[mode].has(selected))){selected=null;selectedPoint=null;renderInspector()}
  if(render)renderVisibilityMenu();
  saveViewSettings();
}
function renderVisibilityMenu(){
  const all=visibleOrganizations(),hidden=hiddenOrgIds[mode],shown=all.length-all.filter(o=>hidden.has(o.id)).length;
  $('orgVisibleCount').textContent=`${shown} / ${all.length}`;
  $('orgVisibilitySummary').textContent=`DISPLAY ${shown} OF ${all.length} ORGANIZATIONS`;
  const filter=$('orgFilter').value.trim().toLowerCase();
  const entries=all.filter(o=>(o.name+' '+(o.ticker||'')).toLowerCase().includes(filter));
  $('orgList').innerHTML=entries.length?entries.map(o=>`<div class="visibility-row">
    <label class="visibility-choice"><input type="checkbox" data-visibility-id="${esc(o.id)}" ${hidden.has(o.id)?'':'checked'} aria-label="Show ${esc(o.name)}"><span title="${esc(o.name)}">${esc(o.name)}</span></label>
    <button class="visibility-focus" type="button" data-focus-id="${esc(o.id)}" title="Show and inspect ${esc(o.name)}" aria-label="Show and inspect ${esc(o.name)}">◎</button>
  </div>`).join(''):'<div class="muted small">No matching organizations in this city mode.</div>';
  $('orgVisibilityMessage').textContent=filter?`${entries.length} matches · ${shown} of ${all.length} visible`:'';
  for(const input of $('orgList').querySelectorAll('[data-visibility-id]'))input.onchange=()=>{
    const ids=hiddenOrgIds[mode];if(input.checked)ids.delete(input.dataset.visibilityId);else ids.add(input.dataset.visibilityId);
    applyVisibility();
  };
  for(const btn of $('orgList').querySelectorAll('[data-focus-id]'))btn.onclick=()=>{
    hiddenOrgIds[mode].delete(btn.dataset.focusId);applyVisibility();
    const org=visibleOrganizations().find(o=>o.id===btn.dataset.focusId);
    if(org){scene?.select(org.id,true);selectOrganization(org,null)}
  };
}

const getSelectedOrg=()=>selected?(mode==='demo'?sample:dataset?.organizations||[]).find(x=>x.id===selected):null;
function dimensions(){if(mode==='demo')return sampleDims.map(d=>({value:d,label:labels[d]}));const domains=Array.from(new Set((dataset?.organizations||[]).flatMap(o=>Object.keys(o.domains||{})))).sort();return [{value:'svd:0',label:'Lexical SVD 1'},{value:'svd:1',label:'Lexical SVD 2'},{value:'svd:2',label:'Lexical SVD 3'},...domains.map(d=>({value:'domain:'+d,label:'Domain: '+d}))]}
function axisValue(which){return $(which).value}
function axisSettings(){return {x:axisValue('axisX'),y:axisValue('axisY'),z:axisValue('axisZ')}}
function updateAxisControls(){const options=dimensions();for(const [id,index] of [['axisX',0],['axisY',1],['axisZ',2]]){const node=$(id),previous=node.value;node.innerHTML=options.map(o=>`<option value="${esc(o.value)}">${esc(o.label)}</option>`).join('');node.value=options.some(o=>o.value===previous)?previous:options[index%options.length]?.value||''}}
function setMode(next,preserve=false){
  mode=next;
  $('demoMode').classList.toggle('active',mode==='demo');$('realMode').classList.toggle('active',mode==='real');
  $('sceneBadge').textContent=mode==='demo'?'SIMULATED / NO REAL-WORLD ASSESSMENTS':'SHARED SOURCE-BACKED / UNASSESSED';
  $('sceneBadge').classList.toggle('source-backed',mode==='real');
  $('timeline').disabled=mode==='real';
  if(mode==='real'){$('timeline').value='2026';$('yearText').textContent='2026'}
  $('timelineInfo').textContent=mode==='demo'?'Synthetic demonstration — historical changes are simulated.':'Historical comparison unavailable: no verified behavioral snapshots.';
  updateAxisControls();
  const available=(mode==='demo'?sample:(dataset?.organizations||[]));
  if(scene){scene.setData(available,mode,preserve);scene.setLayout($('layout').value,axisSettings(),true);scene.setNameLabels($('nameLabels').value);scene.setHeightMode($('heightMode').value);scene.setVisibility(hiddenOrgIds[mode])}
  if(!preserve){selected=null;selectedPoint=null;}
  else if(!available.some(o=>o.id===selected)||hiddenOrgIds[mode].has(selected)){selected=null;selectedPoint=null;}
  if(preserve&&selected&&scene){scene.select(selected,false);if(selectedPoint)scene.focusPoint(selectedPoint)}
  renderInspector();updateInspectorVisibility();updateLayoutHelp();updateStats();applyVisibility();
}
function updateLayoutHelp(){const layout=$('layout').value;
  $('layoutHelp').textContent=mode==='real'?{
    semantic:'Source-text lexical similarity across organizations; provisional material is unverified. Unresearched organizations stay on a holding ring.',
    geographic:'Grouped by declared jurisdiction, NOT mapped to verified headquarters coordinates.',
    relational:'Only separately verified organizational links form clusters; unconnected firms are isolated nodes.'
  }[layout]:{
    semantic:'Fictional characteristics drive the simulated skyline.',
    geographic:'Synthetic coordinates simulate geographic clustering.',
    relational:'A seeded fictional graph clusters demonstration organizations.'
  }[layout];
}
function updateStats(){const arr=mode==='demo'?sample:dataset?.organizations||[];const total=dataset?.total??arr.length;const suff=total>arr.length?` / ${total} IN SHARED ARCHIVE`:'';$('footerCount').textContent=mode==='demo'?`${arr.length} FICTIONAL STRUCTURES · DEMONSTRATION`:`${arr.length} REAL RECORDS${suff} · 0 BEHAVIORAL ASSESSMENTS`;$('renderStatus').textContent=mode==='demo'?`GIBSON ENGINE / ${arr.length} SYNTHETIC ORGANIZATIONS`:`SHARED ARCHIVE / ${arr.length} OF ${total} ORGANIZATIONS`;}
function switchView(view){if(view!=='city')closeGeometryHud();appView=view;for(const btn of document.querySelectorAll('[data-view]'))btn.classList.toggle('active',btn.dataset.view===view);for(const section of document.querySelectorAll('main>.view'))section.classList.toggle('active',section.id===view+'View');if(view==='archive')renderArchive();if(view==='commons'){refreshQueue();refreshSubmissions()};if(view==='city'){scene.resize();refreshCameraInset()}if(view==='review')operatorDesk?.open();if(view==='account'){refreshMyQueue();refreshTelemetry()}}
async function enhanceOrganization(org,options={}){
  if(!org||!enhanced)return;
  const active=visibleOrganizations().find(o=>o.id===org.id)||org;
  const panel=enhanced.open(active,details.get(active.id),facadeFor(active),options);
  if(!active.synthetic&&!details.has(active.id)){
    try{
      const record=await get('/api/company/'+encodeURIComponent(active.id));
      details.set(active.id,record);
      if(enhanced.windows.has(active.id))enhanced.update(active,record,facadeFor(active));
    }catch(e){console.warn('Enhanced source detail unavailable',e)}
  }
  return panel;
}
function geometryTiers(org){
  if(org?.synthetic)return [['synthetic','Fictional demonstration']];
  return [['reviewed','Reviewed declarations',org?.projection],
    ['provisional','Provisional declarations',org?.provisional_projection],
    ['reported','Unverified publisher reports',org?.observed_projection]]
    .filter(([id,label,p])=>p?.points?.length);
}
function showGeometryHud(org,tier){
  const hud=$('geometryHud'),tiers=geometryTiers(org);
  if(!hud||!tiers.length){if(hud)hud.hidden=true;return}
  hud.hidden=false;
  $('geometryHudName').textContent=org.name;
  $('geometryModelTier').innerHTML=tiers.map(([value,label])=>`<option value="${value}">${esc(label)}</option>`).join('');
  $('geometryModelTier').value=tiers.some(([id])=>id===tier)?tier:tiers[0][0];
  const info=scene?.geometryInfo(scene?.selected,$('geometryModelTier').value);
  $('geometryHudStatus').textContent=`${info?.pointCount||0} points · ${info?.faceCount||0} facets · ${org.synthetic?'FICTIONAL':'NO BEHAVIORAL ASSESSMENT'}`;
  $('geometryHudAxes').textContent=info?`X: ${info.axis.x}  /  Y: ${info.axis.y}  /  Z: ${info.axis.z}`:'';
  $('geometryAxisButtons').querySelectorAll('[data-geo-view]').forEach(btn=>btn.classList.toggle('active',btn.dataset.geoView==='free'));
}
function closeGeometryHud(){const hud=$('geometryHud');if(hud)hud.hidden=true;}
async function selectOrganization(org,pointId){
  const changed=selected!==org.id;
  selected=org.id;selectedPoint=pointId;
  if(scene?.focusMode!=='geometry')closeGeometryHud();
  if(changed)setInspectorExpanded(false);
  if(pointId)setInspectorExpanded(true);
  if(mode==='real'&&!org.synthetic)investigateCompanyId=org.id;
  inspectorTab=pointId?.startsWith('NEWS-')?'reports':'evidence';
  if(mode==='real'&&!details.has(org.id)){try{details.set(org.id,await get('/api/company/'+encodeURIComponent(org.id)))}catch(e){console.error(e)}}
  renderInspector();renderInvestigateResults();updateInspectorVisibility();
}
function facadeFor(org){if(org.synthetic||org.facades)return org.facades;const props=details.get(org.id)?.propositions||[];const values=props.filter(p=>['value','obligation','prohibition'].includes(p.modality)).map(p=>p.text);const plans=props.filter(p=>['aspiration','target','strategy','commitment'].includes(p.modality)).map(p=>p.text);return [values.length?values:['NO VERIFIED VALUE DECLARATIONS'],plans.length?plans:['NO STATED OBJECTIVES'],['NO INDEPENDENT ACTIONS INGESTED','OBSERVED BEHAVIOR IS UNKNOWN'],['UNASSESSED: CONTRADICTION','UNASSESSED: OMISSION','UNASSESSED: DISPLACEMENT','UNASSESSED: CORRUPTION / CAPTURE']]}
function renderInspector(){const org=getSelectedOrg();$('inspectIdentifier').textContent=org?(org.synthetic?'SYNTHETIC / '+org.id.toUpperCase():org.ticker||org.id.toUpperCase()):'SELECT A STRUCTURE';$('inspectName').textContent=org?org.name:'The Gibson City';$('inspectStatus').textContent=org?(org.synthetic?'Illustrative, fictional demonstration. No real evidence.':org.stage.replaceAll('_',' ')+' · '+org.declaration_count+' declarations · '+(org.provisional_count||0)+' provisional excerpts · 0 observed actions · '+org.publication_status.replaceAll('_',' ')):'Explore structures and their evidence.';
  for(const btn of document.querySelectorAll('[data-inspector]'))btn.classList.toggle('active',btn.dataset.inspector===inspectorTab);
  if(!org){updateInspectorVisibility();$('inspectorBody').innerHTML='<p class="muted">Click a skyscraper to inspect its façades, source evidence and floating geometry. Use <strong>Investigate an organization</strong> above the city to search, nominate, or prioritize new structures.</p><div class="legend"><span class="swatch cyan"></span> Declared</div><div class="legend"><span class="swatch violet"></span> Provisional source excerpts (not verified)</div><div class="legend"><span class="swatch amber"></span> Observed (synthetic only)</div><div class="legend"><span class="swatch blue"></span> Relationships (synthetic only)</div><p class="caption">No scores are inferred from building height, position or color.</p>';return}
  const d=details.get(org.id);let html='';if(org.synthetic)html='<div class="warning">FICTIONAL EXAMPLE. All claims, observations, histories and shapes in this mode are synthetic design fixtures.</div>';
  if(inspectorTab==='evidence'){
    if(!org.synthetic)html+=researchCoverageHtml(org);
    if(org.synthetic){html+=['PRINCIPLES','INTENTIONS','OBSERVATIONS','ANALYSIS'].map((label,i)=>`<div class="evidence-item"><header>${label} / FACE ${String(i+1).padStart(2,'0')}</header><p>${esc(org.facades[i][0])}</p></div>`).join('')}
    else{html+=`<div class="factrow"><span>Published / baseline declarations</span><strong>${org.declaration_count}</strong></div><div class="factrow"><span>Operator-reviewed declarations</span><strong>${org.reviewed_declaration_count||0}</strong></div><div class="factrow"><span>Provisional source passages</span><strong>${org.provisional_count||0}</strong></div><div class="factrow"><span>Publisher-reported source passages</span><strong>${org.reported_action_count||0} UNVERIFIED</strong></div><div class="factrow"><span>News discovery leads</span><strong>${org.reported_lead_count||0}</strong></div><div class="factrow"><span>Assessment status</span><strong>UNASSESSED</strong></div><div class="factrow"><span>Publication status</span><strong>${esc(org.publication_status.replaceAll('_',' '))}</strong></div><div class="warning">Analyst paraphrases require exact-passage verification. No hypocrisy, corruption or capture finding exists.</div>`;
      const props=d?.propositions||[],one=selectedPoint?props.find(p=>p.proposition_id===selectedPoint):null;const shown=one?[one]:props.slice(0,4);
      if(one)html+=`<div class="tag">SELECTED LEXICAL POINT: ${esc(one.proposition_id)}</div>`;
      html+=shown.map(p=>`<div class="evidence-item"><header>${esc(p.proposition_id)} / ${esc(p.domain)} / ${esc(p.modality)}</header><p>${esc(p.text)}</p><p class="caption">${esc(p.provenance)}</p>${safeLink(p.source_url)}</div>`).join('')||'<p class="no-data">No sourced propositions yet.</p>';
      if(props.length>shown.length)html+=`<button id="openArchive" class="mini-button">OPEN ALL ${props.length} PROPOSITIONS ↗</button>`;
      const previews=d?.provisional_sources||org.provisional_previews||[];
      if(previews.length){
        html+=`<div class="warning">AUTOMATIC / PROVISIONAL. These are exact acquired source passages, not checked organizational declarations or behavioral evidence. Operator rejection removes them from the active provisional city layer.</div>`;
        const selectedPreview=selectedPoint?previews.find(p=>p.id===selectedPoint):null;
        for(const p of (selectedPreview?[selectedPreview]:previews.slice(0,4)))html+=`<div class="evidence-item"><header>UNREVIEWED SOURCE PASSAGE / ${esc(p.id)}</header><p>${esc(p.text)}</p>${safeLink(p.source_url)}</div>`;
      }
    }
  } else if(inspectorTab==='reports'){
    if(org.synthetic)html+='<p class="warning">All synthetic reporting is fictional and not public evidence.</p>';
    else{
      html+='<div class="warning">NEWS / SOURCE ATTRIBUTION ONLY. These are accounts by publishers, not established actions, verdicts, or proof of allegations. GDELT discovery time is not an event date.</div>';
      html+=`<div class="factrow"><span>News leads</span><strong>${org.reported_lead_count||0}</strong></div><div class="factrow"><span>Original publisher passages</span><strong>${org.reported_action_count||0}</strong></div><div class="factrow"><span>Operator-checked attribution</span><strong>${org.report_attribution_reviewed_count||0}</strong></div>`;
      if(org.context_links?.length){html+='<div class="caption">UNVERIFIED ENTITY CONTEXT (NOT ACTION EVIDENCE)</div>';for(const ctx of org.context_links)html+=`<div class="evidence-item"><header>${esc(ctx.source)}</header><p>${esc(ctx.label)}</p>${safeLink(ctx.url)}</div>`}
      const reportList=org.reported_previews||[];const focusedReport=selectedPoint?.startsWith('NEWS-')?reportList.find(r=>`NEWS-${String(r.id).padStart(8,'0')}`===selectedPoint):null;
      for(const report of (focusedReport?[focusedReport]:reportList)){
        html+=`<div class="evidence-item"><header>${esc(report.evidence_label)} / ${esc(report.status)}</header><p>${esc(report.title)}</p>${report.exact_passage?`<p>${esc(report.exact_passage)}</p>`:''}<div class="caption">${esc(report.publisher)} · ${esc(report.seen_at_label)}</div>${safeLink(report.article_url)}</div>`;
      }
      if(!org.reported_previews?.length)html+='<p class="muted">No reporting leads yet. Investigation → Direct → Discover Reported Actions.</p>';
      else html+='<button id="inspectMoreReports" type="button">LOAD COMPLETE REPORT INVENTORY</button><div id="inspectMoreReportsList"></div>'; 
    }
  } else if(inspectorTab==='geometry'){
    const p=org.projection,provisional=org.provisional_projection;html+=`<div class="factrow"><span>Reviewed declaration model (cyan)</span><strong>${p?'LEXICAL POINT CLOUD':org.synthetic?'DEMO GEOMETRY':'NOT YET AVAILABLE'}</strong></div><div class="factrow"><span>Provisional source model (violet)</span><strong>${provisional?'LEXICAL POINT CLOUD':'NOT YET AVAILABLE'}</strong></div><div class="factrow"><span>Provisional publisher-report model (amber)</span><strong>${org.observed_projection?'LEXICAL POINT CLOUD':org.synthetic?'SYNTHETIC':'NOT YET AVAILABLE'}</strong></div>`;
    if(p)html+=`<p class="caption">${esc(p.status)}</p><div class="factrow"><span>Points</span><strong>${p.points.length}</strong></div><div class="factrow"><span>Algorithm</span><strong>TF-IDF / SVD</strong></div><div class="factrow"><span>Variance (axes 1–3)</span><strong>${(p.explained_variance_ratio||[]).map(x=>(x*100).toFixed(1)+'%').join(' / ')}</strong></div><p class="caption">Change the X/Y/Z menus on the left to reproject this *actual* declaration point cloud. Click an individual glowing point for its sourced proposition. Very thin dimensions may receive a small display floor so the hull remains readable.</p>`;
    else html+='<p class="caption">No reviewed model available yet. Reviewed geometry is computed automatically after sufficient evidence is published.</p>';
    if(org.observed_projection)html+=`<p class="caption">AMBER: ${org.observed_projection.points.length} original-publisher passages. This is reporting similarity, not a verified observed-action shape or a misconduct finding.</p>`;
    if(provisional)html+=`<p class="caption">PROVISIONAL model: ${provisional.points.length} source-linked passages, automatically computed by the server. No operator verification or behavioral inference is implied.</p>`;
    if(!org.synthetic&&org.geometry_status){for(const [tier,info] of Object.entries(org.geometry_status))html+=`<div class="factrow"><span>${esc(tier.toUpperCase())} MODEL STATUS</span><strong>${esc(info.state.replaceAll('_',' '))}</strong></div>${info.state!=='ready'?`<p class="caption">${esc(info.reason||'Coordinator pending.')}</p>`:''}`}
    if(org.synthetic)html+='<p class="caption">Both glowing geometries are generated from seeded fictional parameters and do not represent a semantic embedding.</p>'
  } else if(inspectorTab==='history'){
    if(org.synthetic)html+='<p>Use the bottom timeline to animate simulated organizational histories. These are fictional visual effects.</p>';
    else{const vs=d?.versions||[];html+='<p class="caption">Publication versions are append-only; existing versions are not silently rewritten.</p>'+(vs.length?vs.map(v=>`<div class="evidence-item"><header>${esc(v.version)} / ${esc(v.stage)}</header><p>${esc(v.synopsis)}</p><span class="caption">${esc(v.published_at)} · ${v.reviewed?'OPERATOR REVIEWED / PUBLISHED':'PRELIMINARY / UNREVIEWED'}</span></div>`).join(''):'<div class="no-data">No published snapshot yet.</div>')}
  } else if(inspectorTab==='compute'){
    html+=`<p>Investigations are selected by research focus and queued separately from the compute authorization. Only source-collected organizations are eligible for local analysis.</p><div class="factrow"><span>Local browser task eligible</span><strong>${org.compute_eligible?'YES':org.synthetic?'DEMO ONLY':'NO SOURCES'}</strong></div><button id="inspectorCatnap" class="primary-btn">OPEN CATNAP COMMONS ↗</button>`}
  $('inspectorBody').innerHTML=html;
  if($('inspectMoreReports'))$('inspectMoreReports').onclick=async()=>{try{const data=await get('/api/observations?company_id='+encodeURIComponent(org.id));$('inspectMoreReportsList').innerHTML=(data.reports||[]).map(p=>`<div class="evidence-item"><header>${esc(p.evidence_label)} · ${esc(p.status)}</header><p>${esc(p.title)}</p>${p.exact_passage?`<p>${esc(p.exact_passage)}</p>`:''}${safeLink(p.article_url)}</div>`).join('')||'<p class="muted">No public reports yet.</p>'}catch(e){$('inspectMoreReportsList').textContent=e.message}};
  if($('openArchive'))$('openArchive').onclick=()=>{switchView('archive');loadArchiveDetail(org.id)};
  if($('inspectorCatnap'))$('inspectorCatnap').onclick=()=>{if(!org.synthetic)$('companySelect').value=org.id;switchView('commons')};
  if(scene?.selected)scene.selected.org.facades=facadeFor(org);
  updateInspectorVisibility();
}

function toastCity(message){
  const node=$('cityToast');
  if(!node)return;
  node.textContent=message;
  node.hidden=false;
  if(cockpit.toastTimer)clearTimeout(cockpit.toastTimer);
  cockpit.toastTimer=setTimeout(()=>{node.hidden=true;cockpit.toastTimer=null},3800);
}
function setInvestigationStep(step){
  if(!['find','direct','contribute'].includes(step))return;
  cockpit.step=step;
  for(const btn of document.querySelectorAll('[data-investigate-step]')){
    const active=btn.dataset.investigateStep===step;
    btn.classList.toggle('active',active);
    btn.setAttribute('aria-selected',String(active));
  }
  for(const panel of document.querySelectorAll('[data-step-panel]')){
    const active=panel.dataset.stepPanel===step;
    panel.classList.toggle('active',active);
    panel.hidden=!active;
  }
  const org=currentInvestigateCompany();
  $('investigateTarget').textContent=org?`${org.name} · ${String(org.stage).replaceAll('_',' ')}`:'No organization selected — use Find first.';
  const widget=$('investigateWidget');if(widget)widget.scrollTop=0;
}
function setInvestigationOpen(open,{focus=false,force=false}={}){
  if(!open&&cockpit.investigationPinned&&!force)return;
  cockpit.investigationOpen=!!open;
  const widget=$('investigateWidget'),dock=$('investigateDock');
  widget.classList.toggle('is-docked',!open);
  document.querySelector('.scene-wrap')?.classList.toggle('investigation-active',!!open);
  widget.setAttribute('aria-hidden',String(!open));
  dock.setAttribute('aria-expanded',String(!!open));
  $('toggleInvestigate').setAttribute('aria-expanded',String(!!open));
  dock.hidden=!!open;
  $('inspector').setAttribute('aria-hidden',String(!getSelectedOrg()||open||cockpit.explore));
  if(open&&cockpit.explore)setExploreMode(false);
  refreshCameraInset();
  if(open&&focus){
    const target=cockpit.step==='find'?'investigateQuery':cockpit.step==='contribute'?'investigateText':'investigateFocus';
    $(target).focus?.();
  }else if(!open&&focus)dock.focus?.();
}
function setSpatialCollapsed(collapsed){
  cockpit.spatialCollapsed=!!collapsed;
  $('spatialPanel').classList.toggle('is-collapsed',!!collapsed);
  const button=$('toggleSpatial');
  button.textContent=collapsed?'›':'‹';
  button.setAttribute('aria-expanded',String(!collapsed));
  button.setAttribute('aria-label',collapsed?'Expand spatial controls':'Collapse spatial controls');
  button.title=collapsed?'Expand spatial controls':'Collapse spatial controls';
  refreshCameraInset();
  saveViewSettings();
}
function setInspectorExpanded(expanded){
  cockpit.inspectorExpanded=!!expanded;
  $('inspector').classList.toggle('is-summary',!expanded);
  $('inspectorExpand').setAttribute('aria-expanded',String(!!expanded));
  $('inspectorCollapse').hidden=!expanded;
  refreshCameraInset();
}
function updateInspectorVisibility(){
  const visible=!!getSelectedOrg();
  $('inspector').classList.toggle('is-hidden',!visible);
  $('inspector').setAttribute('aria-hidden',String(!visible||cockpit.investigationOpen||cockpit.explore));
  refreshCameraInset();
}
function setExploreMode(active){
  cockpit.explore=!!active;
  const wrap=document.querySelector('.scene-wrap');
  wrap?.classList.toggle('explore-mode',!!active);
  $('exploreMode').setAttribute('aria-pressed',String(!!active));
  $('exploreMode').textContent=active?'◇ EXIT EXPLORE':'◇ EXPLORE';
  $('restoreWorkspace').hidden=!active;
  $('inspector').setAttribute('aria-hidden',String(active||cockpit.investigationOpen||!getSelectedOrg()));
  hideContextMenu();
  refreshCameraInset();
}
function refreshCameraInset(){
  if(!scene?.setFocusOffsetNdc)return;
  if(cockpit.explore||!scene.selected){scene.setFocusOffsetNdc(0);return;}
  const canvas=$('scene'),rect=canvas.getBoundingClientRect?.();
  if(!rect||!rect.width){scene.setFocusOffsetNdc(0);return;}
  const targetY=rect.top+rect.height*.48,blocked=[];
  for(const [id,visible] of [
    ['spatialPanel',true],['inspector',!!getSelectedOrg()&&!cockpit.investigationOpen],['investigateWidget',cockpit.investigationOpen]
  ]){
    if(!visible)continue;
    const box=$(id).getBoundingClientRect?.();
    if(!box||box.height<2||box.bottom<targetY||box.top>targetY)continue;
    const a=Math.max(0,box.left-rect.left-8),b=Math.min(rect.width,box.right-rect.left+8);
    if(b>a)blocked.push([a,b]);
  }
  blocked.sort((a,b)=>a[0]-b[0]);
  let cursor=0,best=[0,0];
  for(const [left,right] of blocked){
    if(left-cursor>best[1]-best[0])best=[cursor,left];
    cursor=Math.max(cursor,right);
  }
  if(rect.width-cursor>best[1]-best[0])best=[cursor,rect.width];
  if(best[1]-best[0]<120)best=[rect.width*.4,rect.width*.6];
  const center=(best[0]+best[1])/2,shift=(center-rect.width/2)*2/rect.width;
  scene.setFocusOffsetNdc(Math.max(-.8,Math.min(.8,shift)));
}
function hideContextMenu(){const menu=$('cityContextMenu');if(menu)menu.hidden=true;cockpit.contextOrg=null}
function openContextMenu(org,clientX,clientY){
  if(!org||cockpit.explore){return}
  cockpit.contextOrg=org;
  const menu=$('cityContextMenu'),r=$('scene').getBoundingClientRect?.();
  if(!r)return;
  $('contextName').textContent=org.name;
  menu.hidden=false;
  const x=Math.max(8,Math.min(r.width-224,clientX-r.left)),y=Math.max(55,Math.min(r.height-275,clientY-r.top));
  menu.style.left=`${x}px`;menu.style.top=`${y}px`;
  menu.querySelector('[data-context-action]')?.focus?.();
}
function beginOrgInvestigation(org,step='direct'){
  hideContextMenu();
  if(org?.synthetic){
    setInvestigationStep('find');
    $('investigateMessage').textContent='This is a fictional demo organization. Switch to Source-backed to investigate real organizations.';
  }else if(org){
    investigateCompanyId=org.id;
    renderInvestigateResults();
    setInvestigationStep(step);
  }else setInvestigationStep('find');
  setInvestigationOpen(true,{focus:!org});
}
function isolateOrg(org){
  if(!org)return;
  hiddenOrgIds[mode]=new Set(visibleOrganizations().filter(o=>o.id!==org.id).map(o=>o.id));
  applyVisibility();
  if(scene?.select)scene.select(org.id,true);
  toastCity(`Showing ${org.name} only. Use Organization Visibility → ALL to restore.`);
  refreshCameraInset();
}
function contextAction(action,org){
  hideContextMenu();
  if(!org)return;
  if(action==='inspect'){setInspectorExpanded(true)}
  else if(action==='enhance')enhanceOrganization(org);
  else if(action==='history'){inspectorTab='history';setInspectorExpanded(true);renderInspector()}
  else if(action==='investigate')beginOrgInvestigation(org,'direct');
  else if(action==='source')beginOrgInvestigation(org,'contribute');
  else if(action==='isolate')isolateOrg(org);
}
function bindCockpit(){
  $('investigateDock').onclick=()=>setInvestigationOpen(true,{focus:true});
  $('toggleInvestigate').onclick=()=>setInvestigationOpen(false,{force:true,focus:true});
  $('pinInvestigate').onclick=()=>{
    cockpit.investigationPinned=!cockpit.investigationPinned;
    $('pinInvestigate').setAttribute('aria-pressed',String(cockpit.investigationPinned));
    $('pinInvestigate').title=cockpit.investigationPinned?'Unpin this panel':'Pin this panel open';
  };
  document.querySelectorAll('[data-investigate-step]').forEach(button=>button.onclick=()=>{setInvestigationStep(button.dataset.investigateStep);if(button.dataset.investigateStep==='direct'){refreshAcquisitionStatus();refreshObservedStatus()}});
  $('toggleSpatial').onclick=()=>setSpatialCollapsed(!cockpit.spatialCollapsed);
  $('exploreMode').onclick=()=>setExploreMode(!cockpit.explore);
  $('restoreWorkspace').onclick=()=>setExploreMode(false);
  $('inspectorExpand').onclick=()=>setInspectorExpanded(true);
  $('inspectorCollapse').onclick=()=>setInspectorExpanded(false);
  $('inspectorInvestigate').onclick=()=>beginOrgInvestigation(getSelectedOrg(),'direct');
  $('inspectorSource').onclick=()=>beginOrgInvestigation(getSelectedOrg(),'contribute');
  $('inspectorIsolate').onclick=()=>isolateOrg(getSelectedOrg());
  $('investigateContributeCatnap').onclick=investigateCatnap;
  document.querySelectorAll('[data-context-action]').forEach(button=>button.onclick=()=>contextAction(button.dataset.contextAction,cockpit.contextOrg));
  $('scene').addEventListener('pointerdown',()=>{hideContextMenu();setInvestigationOpen(false)});
  $('scene').addEventListener('wheel',()=>setInvestigationOpen(false),{passive:true});
  document.addEventListener('pointerdown',e=>{
    if(!$('cityContextMenu').hidden&&!$('cityContextMenu').contains(e.target))hideContextMenu();
    if(cockpit.investigationOpen&&!cockpit.investigationPinned&&!$('investigateWidget').contains(e.target)&&!$('investigateDock').contains(e.target))setInvestigationOpen(false);
  });
  document.addEventListener('keydown',e=>{
    const typing=['INPUT','TEXTAREA','SELECT'].includes(e.target?.tagName)||e.target?.isContentEditable;
    if(e.key==='Escape'){
      if(!$('cityContextMenu').hidden){hideContextMenu();return}
      if(cockpit.investigationOpen){setInvestigationOpen(false,{force:true});return}
      if(cockpit.explore){setExploreMode(false);return}
      if(cockpit.inspectorExpanded){setInspectorExpanded(false);return}
    }
    if(!typing&&e.key.toLowerCase()==='g'&&!e.ctrlKey&&!e.metaKey&&!e.altKey){setExploreMode(!cockpit.explore)}
  });
  if(typeof window!=='undefined')window.addEventListener('resize',refreshCameraInset);
  setInvestigationStep('find');
  setInvestigationOpen(false,{force:true});
  updateInspectorVisibility();
}
async function focusOrganizationInCity(companyId){
  const org=(dataset?.organizations||[]).find(o=>o.id===companyId);
  if(!org){$('investigateMessage').textContent='Select or create an organization first.';return}
  investigateCompanyId=companyId;
  switchView('city');
  if(mode!=='real')setMode('real',true);
  hiddenOrgIds.real.delete(companyId);applyVisibility();
  scene?.select(companyId,true);
  await selectOrganization(org,null);
  setInvestigationOpen(false);
  $('investigateMessage').textContent=`Focused ${org.name} in the shared source-backed city.`;
}
function researchCoverageHtml(org){
  if(!org||org.synthetic||!org.research_coverage)return '';
  const c=org.research_coverage,r=c.reference;
  return `<div class="evidence-item"><header>RESEARCH COVERAGE / VAISALA PILOT COMPARISON</header>
  <div class="factrow"><span>Distinct source URLs</span><strong>${c.source_urls} / ${r.source_urls} pilot reference</strong></div>
  <div class="factrow"><span>Classified propositions</span><strong>${c.classified_propositions} / ${r.propositions} pilot reference</strong></div>
  <div class="factrow"><span>Review-approved propositions</span><strong>${c.reviewed_propositions}</strong></div>
  <div class="factrow"><span>Provisional exact excerpts</span><strong>${c.candidate_excerpts}</strong></div>
  <div class="factrow"><span>Classified domains</span><strong>${c.classified_domains} / ${r.domains} pilot reference</strong></div>
  <p class="caption">Coverage is not quality. Vaisala's pilot contains 50 analyst paraphrases from seven links and requires exact-passage verification.</p></div>`;
}

function renderInvestigateResults(){
  const node=$('investigateResults');
  if(!node)return;
  const selectedOrg=currentInvestigateCompany();
  let html='';
  if(selectedOrg)html+=`<div class="investigate-selected-card"><div class="eyebrow">CURRENT INVESTIGATION TARGET</div><strong>${esc(selectedOrg.name)}</strong><div class="muted small">${esc((selectedOrg.ticker||'NO TICKER')+' / '+(selectedOrg.jurisdiction||'UNKNOWN'))}</div><div class="muted small">${esc(String(selectedOrg.stage).replaceAll('_',' '))} · ${selectedOrg.declaration_count||0} declarations · ${selectedOrg.publication_status?selectedOrg.publication_status.replaceAll('_',' '):'not published'}</div></div>`;
  if(investigateMatches.length)html+=investigateMatches.map(o=>`<div class="investigate-hit ${o.id===investigateCompanyId?'active':''}"><div><strong>${esc(o.name)}</strong><small>${esc(o.ticker||'NO TICKER')} · ${esc(o.jurisdiction||'UNKNOWN JURISDICTION')} · ${o.declaration_count} DECLARATIONS · ${esc(String(o.stage).replaceAll('_',' '))}</small></div><div class="investigate-helper-links"><button type="button" class="mini-button" data-investigate-select="${esc(o.id)}">SELECT</button><button type="button" class="mini-button" data-investigate-focus="${esc(o.id)}">CITY</button></div></div>`).join('');
  else if(investigateLastQuery)html=`<div class="warning">No shared organization matched <strong>${esc(investigateLastQuery)}</strong>. You can create a construction-state skyscraper below and optionally seed its first source for review.</div>`+html;
  node.innerHTML=html;
  for(const btn of node.querySelectorAll('[data-investigate-select]'))btn.onclick=()=>{setInvestigateCompany(btn.dataset.investigateSelect);$('investigateMessage').textContent='Selected organization for investigation workflow.'};
  for(const btn of node.querySelectorAll('[data-investigate-focus]'))btn.onclick=()=>focusOrganizationInCity(btn.dataset.investigateFocus);
  if(investigateLastQuery&&!investigateMatches.length&&!$('investNomName').value)$('investNomName').value=investigateLastQuery;
  if($('investigateCoverage'))$('investigateCoverage').innerHTML=selectedOrg?researchCoverageHtml(selectedOrg):'Select an organization to see acquisition coverage compared with the Vaisala pilot.';
}
async function runInvestigateSearch(){
  const raw=$('investigateQuery').value,query=canonicalOrganizationQuery(raw);
  investigateLastQuery=query;
  $('investigateMessage').textContent=query?'Searching shared archive…':'Enter an organization name, ticker, or website.';
  investigateMatches=[];
  if(query.length<2){renderInvestigateResults();if(query)$('investNomName').value=query;return}
  try{
    const res=await get('/api/atlas?limit=12&offset=0&search='+encodeURIComponent(query));
    investigateMatches=res.organizations||[];
    if(investigateMatches.length){
      if(!investigateMatches.some(o=>o.id===investigateCompanyId))investigateCompanyId=investigateMatches[0].id;
      $('investigateMessage').textContent=`Found ${investigateMatches.length} matching shared organization${investigateMatches.length===1?'':'s'}.`;
    }else{
      investigateCompanyId='';
      $('investigateMessage').textContent='No shared match found. You may nominate a new organization below.';
      $('investNomName').value=query;
      $('investigateNomination').open=true;
    }
  }catch(e){$('investigateMessage').textContent='Search unavailable: '+e.message}
  renderInvestigateResults();
}
async function investigatePrioritize(){
  const org=currentInvestigateCompany();
  if(!org){$('investigateMessage').textContent='Select an existing organization first, or nominate a new one.';return}
  try{
    const result=await post('/api/preference',{company_id:org.id,focus:$('investigateFocus').value,priority:Number($('investigatePriority').value),requested_compute:false});
    $('investigateMessage').textContent=result.message;
    await refreshData({preserve:true});
    renderInvestigateResults();
  }catch(e){$('investigateMessage').textContent=e.message}
}
// Local UI actions: select the right organization and pane, never send a
// privileged token through a URL or ask the server to bypass review.
function openWorkflow(companyId,step,jobId=null){
  if(!companyId)return;
  if(step==='acquire'||step==='contribute'){
    switchView('city');setMode('real',true);
    investigateCompanyId=companyId;renderInvestigateResults();
    setInvestigationStep(step==='contribute'?'contribute':'direct');
    setInvestigationOpen(true);
    if(step==='acquire')$('acquisitionSeedUrl')?.focus?.();
  }else{
    operatorDesk?.navigate(companyId,step,jobId);
    switchView('review');
  }
}
function statusActionButton(companyId,action,label,jobId=null){
  return `<button class="mini-button workflow-action" type="button" data-cca-action="${esc(action)}" data-cca-company="${esc(companyId)}" ${jobId!==null?`data-cca-job="${Number(jobId)}"`:''}>${esc(label)}</button>`;
}
async function refreshAcquisitionStatus(){
  const org=currentInvestigateCompany();
  if(!org){$('acquisitionProgress').textContent='Select a real organization first.';return}
  try{
    const data=await get('/api/acquisition/jobs?company_id='+encodeURIComponent(org.id));
    const jobs=data.jobs||[];
    $('acquisitionProgress').innerHTML=`<div class="muted small">${data.coordinator_enabled?'ACQUISITION ENGINE ACTIVE':'ENGINE DISABLED — configure operator contact email'} · ${jobs.length} shared job(s) for this organization</div>`+
      jobs.slice(0,8).map(j=>{
        const needs=j.display_state==='needs_sources'||(j.state==='failed'&&(j.company_unique_passages||0)===0);
        let actions='';
        if((j.company_unique_passages||j.excerpts)>0)actions+=statusActionButton(org.id,'excerpts',j.excerpts?'REVIEW EXCERPTS':'REVIEW SHARED EXCERPTS',j.id);
        if(j.sources>0)actions+=statusActionButton(org.id,'sources',needs?'INSPECT EXTRACTION':'VIEW SOURCES',j.id);
        if(needs)actions+=statusActionButton(org.id,'acquire','PROVIDE ANOTHER SOURCE');
        if(j.state==='queued'||j.state==='running')actions+=statusActionButton(org.id,'sources','VIEW JOB DIAGNOSTICS',j.id);
        return `<div class="acquisition-job ${j.state==='failed'?'is-failed':''}"><strong>JOB #${j.id} · ${esc((j.display_state||j.state).toUpperCase().replaceAll('_',' '))}</strong><div>${esc(j.focus)} · ${j.sources} fetched source record(s) · ${j.excerpts} passages from this job · ${j.company_unique_passages||0} unique for this organization${j.visible_provisionally?' · LIVE / PROVISIONAL':''}</div><div class="muted small">${esc(j.summary||'Queued; awaiting an available coordinator.')}</div><div class="workflow-actions">${actions}</div></div>`
      }).join('');
  }catch(e){$('acquisitionProgress').textContent='Acquisition status unavailable: '+e.message}
}
async function investigateAcquire(){
  const org=currentInvestigateCompany();
  if(!org){$('acquisitionMessage').textContent='Find or nominate an organization first.';return}
  $('acquisitionMessage').textContent='Requesting deduplicated server acquisition…';
  try{
    const result=await post('/api/acquisition/start',{company_id:org.id,
      focus:$('investigateFocus').value,priority:Number($('investigatePriority').value),
      seed_url:$('acquisitionSeedUrl').value.trim()});
    $('acquisitionMessage').textContent=`Job #${result.job_id}: ${result.message}`;
    toastCity(`Research acquisition ${result.queued_new?'queued':'already queued'} for ${org.name}. No Catnap authorization needed.`);
    await refreshAcquisitionStatus();
  }catch(e){$('acquisitionMessage').textContent=e.message}
}

async function refreshObservedStatus(){
  const org=currentInvestigateCompany();
  if(!org){$('observedProgress').textContent='Select an organization first.';return}
  try{
    const data=await get('/api/observations/jobs?company_id='+encodeURIComponent(org.id));
    const jobs=data.jobs||[];
    $('observedProgress').innerHTML=`<div class="muted small">${data.coordinator_enabled?'REPORTING DISCOVERY ACTIVE':'REPORTING COORDINATOR DISABLED'} · ${jobs.length} deduplicated cycle(s)</div>`+
      jobs.slice(0,6).map(j=>{
        const actions=[statusActionButton(org.id,'reports','INSPECT REPORTING LEADS')];
        if(j.source_passages>0)actions.push(statusActionButton(org.id,'reports','REVIEW ATTRIBUTION'));
        if(j.retry_exhausted){actions.push(statusActionButton(org.id,'contribute','CONTRIBUTE ALTERNATE SOURCE'))}
        else if(j.state==='partial'||j.state==='failed')actions.push(statusActionButton(org.id,'acquire','INVESTIGATE SOURCE OPTIONS'));
        const note=j.retry_exhausted?`<div class="retry-note">Retry limit reached for ${esc(j.cycle)}. Next routine cycle begins ${esc(j.next_cycle_date)} (UTC). Inspect the lead failures or supply a different source; another same-cycle retry will not run.</div>`:'';
        return `<div class="acquisition-job"><strong>NEWS #${j.id} · ${esc(j.state.toUpperCase())}</strong><div>${j.leads} news leads · ${j.source_passages} original publisher passages</div><div class="muted small">${esc(j.summary||'Queued; not yet processed')}</div>${note}<div class="workflow-actions">${actions.join('')}</div></div>`
      }).join('');
  }catch(e){$('observedProgress').textContent='Observed Actions status: '+e.message}
}
async function investigateObserved(){
  const org=currentInvestigateCompany();
  if(!org){$('observedProgress').textContent='Select an organization first.';return}
  try{
    const result=await post('/api/observations/start',{company_id:org.id,priority:Number($('investigatePriority').value),retry:true});
    $('observedProgress').textContent=result.message;
    await refreshObservedStatus();
  }catch(e){
    $('observedProgress').textContent=e.message;
    if(String(e.message).includes('retry limit')){
      $('observedProgress').innerHTML=`<div class="retry-note">${esc(e.message)}. See reporting leads for this organization; scheduled weekly discovery does not require a manual retry.</div><div class="workflow-actions">${statusActionButton(org.id,'reports','INSPECT FAILED LEADS')}${statusActionButton(org.id,'contribute','CONTRIBUTE A SOURCE')}</div>`;
    }
  }
}
function investigateCatnap(){
  const org=currentInvestigateCompany();
  if(!org){$('investigateMessage').textContent='Select or create an organization first.';return}
  $('companySelect').value=org.id;
  $('focus').value=$('investigateFocus').value;
  $('priority').value=$('investigatePriority').value;
  switchView('commons');
}
async function investigateNominate(){
  try{
    const name=$('investNomName').value.trim();
    if(!name)throw Error('Legal name is required.');
    const nomination=await post('/api/nominate',{name,ticker:$('investNomTicker').value,jurisdiction:$('investNomCountry').value});
    const pref=await post('/api/preference',{company_id:nomination.company_id,focus:$('investigateFocus').value,priority:Number($('investigatePriority').value),requested_compute:false});
    let acquisitionNotice='';
    try{
      const queued=await post('/api/acquisition/start',{company_id:nomination.company_id,focus:$('investigateFocus').value,priority:Number($('investigatePriority').value)});
      acquisitionNotice=` · Acquisition #${queued.job_id} ${queued.coordinator_enabled?'queued on server':'queued; coordinator not configured'}.`;
    }catch(error){acquisitionNotice=' · Automatic acquisition not queued: '+error.message}
    $('investigateNominationMessage').textContent='Construction site created. '+pref.message+acquisitionNotice;
    $('investigateDockStatus').textContent='CONSTRUCTION SITE · ACQUISITION QUEUED';
    toastCity(`${name} has entered the shared city as a construction site.`);
    investigateCompanyId=nomination.company_id;
    await refreshData({preserve:true});
    const org=(dataset?.organizations||[]).find(o=>o.id===nomination.company_id);
    if(org){hiddenOrgIds.real.delete(org.id);await focusOrganizationInCity(org.id)}
    $('companySelect').value=nomination.company_id;
    $('suggestCompany').value=nomination.company_id;
    renderInvestigateResults();
    setInvestigationOpen(false,{force:true});
  }catch(e){$('investigateNominationMessage').textContent=e.message}
}
async function investigateSeedEvidence(){
  const org=currentInvestigateCompany();
  if(!org){$('investigateSeedMessage').textContent='Select or create an organization first.';return}
  try{
    const text=$('investigateText').value.trim(),url=$('investigateUrl').value.trim();
    if(text.length<20)throw Error('Add a 20+ character source-based paraphrase.');
    if(!url)throw Error('A public HTTPS source URL is required.');
    const result=await post('/api/research/suggest',{company_id:org.id,domain:$('investigateDomain').value,modality:$('investigateModality').value,text,source_url:url});
    $('investigateSeedMessage').textContent=`Suggestion #${result.suggestion_id} sent to pending source review. It is not published yet.`;
    toastCity(`Source #${result.suggestion_id} sent for review; no public finding was published.`);
    $('investigateText').value='';
    await pollShared();
  }catch(e){$('investigateSeedMessage').textContent=e.message}
}

function renderArchive(){
  const q=$('archiveSearch').value.trim().toLowerCase(),filter=$('archiveFilter').value;
  const entries=(remoteArchiveResults??dataset?.organizations??[]).filter(o=>
    (o.name+' '+(o.ticker||'')).toLowerCase().includes(q)&&(filter==='all'||o.publication_status===filter));
  const subset=entries.slice(0,archiveShown);
  $('archiveList').innerHTML=subset.length?subset.map(o=>`<div class="archive-item"><div class="flex-between"><strong>${esc(o.name)}</strong><span class="pill">${esc(o.publication_status.replaceAll('_',' '))}</span></div><small>${esc(o.ticker||'NO TICKER')} / ${esc(o.jurisdiction||'UNKNOWN JURISDICTION')} / ${o.declaration_count} DECLARATIONS</small><p>${esc(o.synopsis)}</p><button data-open-company="${esc(o.id)}">INSPECT SOURCE RECORD →</button></div>`).join(''):'<div class="empty-state">No matching organization in the shared archive.</div>';
  $('archiveInfo').textContent=`DISPLAYING ${subset.length} OF ${entries.length} MATCHING ORGANIZATIONS${dataset?.partial?' · SHARED CITY LIMITED; USE SEARCH FOR THE REST':''}`;
  $('archiveLoadMore').hidden=entries.length<=subset.length;
  for(const btn of document.querySelectorAll('[data-open-company]'))btn.onclick=()=>loadArchiveDetail(btn.dataset.openCompany);
}
async function loadArchiveDetail(id){
  try{
    if(!details.has(id))details.set(id,await get('/api/company/'+encodeURIComponent(id)));
    const d=details.get(id),versions=d.versions||[],groups=Object.entries(d.domains||{}).sort((a,b)=>b[1]-a[1]);
    const propositions=d.propositions||[],previews=d.provisional_sources||[];
    let html=`<div class="eyebrow">${esc(d.ticker||d.id)} / PUBLIC SOURCE RECORD</div><h2>${esc(d.name)}</h2><p class="caption">${esc(d.jurisdiction||'Unknown jurisdiction')} · ${esc(d.stage.replaceAll('_',' '))} · ${propositions.length} classified propositions · ${previews.length} provisional source passages</p><div class="warning">Provisional passages are automatically acquired and unreviewed. They are not findings or classified commitments. No behavioral or adverse assessment has been established.</div><h2>Declared domains</h2>${groups.map(([domain,n])=>`<div class="factrow"><span>${esc(domain)}</span><strong>${n} propositions</strong></div>`).join('')}<h2 class="archive-subheading">Publication versions</h2>${versions.map(v=>`<div class="evidence-item"><header>${esc(v.version)} / ${esc(v.published_at)}</header><p>${esc(v.synopsis)}</p><p class="caption">SHA-256 source digest: ${esc(v.source_hash)} · ${v.reviewed?'OPERATOR REVIEWED / PUBLISHED':'PRELIMINARY / UNREVIEWED'}</p></div>`).join('')||'<p class="muted">No reviewed publication yet.</p>'}`;
    html+=`<details open><summary>SHOW ${propositions.length} CLASSIFIED PROPOSITIONS</summary>${propositions.map(p=>`<div class="proposition"><span class="tag">${esc(p.proposition_id)} / ${esc(p.domain)} / ${esc(p.modality)}</span><p>${esc(p.text)}</p><small>${esc(p.provenance)}</small>${safeLink(p.source_url)}</div>`).join('')}</details>`;
    if(previews.length)html+=`<details><summary>SHOW ${previews.length} UNREVIEWED ACQUIRED SOURCE PASSAGES</summary><p class="warning">Unclassified source excerpts, automatically acquired; operator review pending.</p>${previews.map(p=>`<div class="proposition"><span class="tag">PROVISIONAL / ${esc(p.id)}</span><p>${esc(p.text)}</p>${safeLink(p.source_url)}</div>`).join('')}</details>`;
    $('archiveDetail').innerHTML=html;
  }catch(e){$('archiveDetail').innerHTML=`<p class="warning">${esc(e.message)}</p>`}
}
async function loadPagedAtlas(){
  // One batch per HTTP response. Restart on concurrent revisions so a user
  // never mistakes a mixed snapshot for a consistent publication listing.
  for(let attempt=0;attempt<3;attempt++){
    const first=await get('/api/atlas?limit=150&offset=0');
    const results=[...first.organizations];let next=first.next_offset,mismatch=false;
    while(next!==null&&results.length<MAX_CITY_ORGS){
      const part=await get('/api/atlas?limit=150&offset='+next);
      if(part.revision!==first.revision){mismatch=true;break;}
      results.push(...part.organizations);next=part.next_offset;
    }
    if(!mismatch)return {...first,organizations:results,partial:next!==null};
  }
  throw Error('Shared archive changed during loading. Please retry.');
}
async function refreshData({preserve=false}={}){
  if(refreshing)return;
  refreshing=true;
  try{
    const next=await loadPagedAtlas();
    dataset=next;details.clear();
    remoteArchiveResults=null;
  $('databaseStatus').textContent=`SHARED ARCHIVE / REV ${next.revision}`;
    $('syncStatus').textContent=`${next.total} ORGANIZATIONS · ${next.partial?'PARTIAL CITY / USE ARCHIVE SEARCH':'ALL LOADED'} · AUTO-REFRESH 10s`;
    renderArchive();refreshCompanySelect();fillMyQueueCompany();operatorDesk?.populateCompanies();refreshQueue();renderInvestigateResults();
    if(scene)setMode(mode,preserve);
    if(enhanced)for(const [id] of enhanced.windows){
      const org=next.organizations.find(o=>o.id===id);
      if(org)enhanced.update(org,details.get(id),facadeFor(org));
    }
    if(preserve&&selected&&mode==='real'&&!details.has(selected)){try{details.set(selected,await get('/api/company/'+encodeURIComponent(selected)));renderInspector()}catch{}}
  }finally{refreshing=false}
}
async function pollShared(){if(refreshing)return;try{
  const status=await get('/api/status');
  $('researchStatus').textContent=`${status.operator_reviewed_publications} OPERATOR-REVIEWED · ${status.pending_evidence_review} SOURCE SUGGESTIONS · ${status.pending_research_review} IN REVIEW · ${status.unreviewed_compute_submissions} COMPUTE UNREVIEWED · ${status.reported_coverage_count||0} PROVISIONAL REPORTS`;
  if(dataset&&status.revision!==dataset.revision){await refreshData({preserve:true});if(appView==='commons')refreshSubmissions();if(cockpit.investigationOpen&&cockpit.step==='direct'){refreshAcquisitionStatus();refreshObservedStatus();}}
}catch(e){$('syncStatus').textContent='SHARED SERVER NOT REACHABLE · LAST DATA SHOWN';}}
async function searchArchive(){
  archiveShown=100;
  if(!dataset?.partial){remoteArchiveResults=null;renderArchive();return;}
  const q=$('archiveSearch').value.trim(),epoch=++archiveSearchEpoch;
  if(!q){remoteArchiveResults=null;renderArchive();return;}
  try{
    // Server-side search extends beyond the capped WebGL city set.
    const query=encodeURIComponent(q);
    const res=await get('/api/atlas?limit=150&offset=0&search='+query);
    const matches=[...res.organizations];let offset=res.next_offset;
    while(offset!==null&&matches.length<900){const next=await get('/api/atlas?limit=150&offset='+offset+'&search='+query);if(next.revision!==res.revision)throw Error('Research changed during search; retry');matches.push(...next.organizations);offset=next.next_offset;}
    if(epoch!==archiveSearchEpoch)return;
    remoteArchiveResults=matches;renderArchive();
  }catch(e){$('archiveList').textContent='Search unavailable: '+e.message;}
}
function refreshCompanySelect(){
  for(const selectId of ['companySelect','suggestCompany']){
    const control=$(selectId),previous=control.value;
    control.innerHTML=(dataset?.organizations||[]).map(o=>`<option value="${esc(o.id)}">${esc(o.name)} ${o.compute_eligible?'· READY':'· PENDING SOURCES'}</option>`).join('');
    if((dataset?.organizations||[]).some(o=>o.id===previous))control.value=previous;
    else if(investigateCompanyId&&(dataset?.organizations||[]).some(o=>o.id===investigateCompanyId))control.value=investigateCompanyId;
  }
}
async function refreshSubmissions(){try{const data=await get('/api/catnap/submissions');$('submissionList').innerHTML=data.submissions.length?data.submissions.map(s=>`<div class="queue-item"><div><strong>#${s.id} / ${esc(s.company_id)}</strong><small>${esc(s.focus)} · ${esc(s.status)} · ${esc(s.submitted_at)}</small></div><span>UNREVIEWED</span></div>`).join(''):'<p class="muted">No compute results received by this local instance.</p>'}catch(error){$('submissionList').textContent=error.message}}
async function refreshQueue(){
  try{
    const entries=await get('/api/queue');
    $('queueList').innerHTML=entries.map((q,i)=>`<div class="queue-item"><div><strong>${i+1}. ${esc(q.name)}</strong><small>${esc(q.stage.replaceAll('_',' '))} · ${q.preference_count} preferences · ${q.compute_eligible?'Eligible for local analysis':'Awaiting sources'}</small></div><span>${q.priority_points} pts</span></div>`).join('')||'<p class="muted">No nominations yet.</p>';
    const [acquisition,observed]=await Promise.all([get('/api/acquisition/jobs'),get('/api/observations/jobs')]);
    const orgs=new Map((dataset?.organizations||[]).map(o=>[o.id,o.name]));
    const jobs=[...(acquisition.jobs||[]).map(j=>({...j,kind:'DECLARATIONS'})),
                ...(observed.jobs||[]).map(j=>({...j,kind:'REPORTING'}))];
    const priority={running:0,queued:1,failed:2,partial:3,needs_sources:4,awaiting_review:5,completed:6};
    jobs.sort((a,b)=>(priority[a.state]??5)-(priority[b.state]??5)||b.id-a.id);
    const live=jobs.filter(j=>j.state==='running'||j.state==='queued').length;
    $('researchPipeline').innerHTML=`<p class="caption">${live} active / queued task(s) · source coordinator ${acquisition.coordinator_enabled?'enabled':'disabled'} · reporting coordinator ${observed.coordinator_enabled?'enabled':'disabled'}. Jobs run on the server, not Catnap.</p>`+
      (jobs.slice(0,16).map(j=>{
        const step=j.kind==='REPORTING'?'reports':j.excerpts>0?'excerpts':j.sources>0?'sources':'acquire';
        const label=j.kind==='REPORTING'?'INSPECT REPORTS':j.excerpts>0?'REVIEW EXCERPTS':j.sources>0?'INSPECT SOURCES':'PROVIDE SOURCE';
        return `<div class="queue-item"><div><strong>${esc(orgs.get(j.company_id)||j.company_id)} · ${esc(j.kind)}</strong><small>${esc(j.summary||j.state)} · ${esc((j.display_state||j.state).replaceAll('_',' '))}</small>${statusActionButton(j.company_id,step,label,j.id)}</div><span>${esc(j.state.toUpperCase())}</span></div>`
      }).join('')||'<p class="muted">No server-side jobs yet.</p>');
  }catch(e){$('queueList').textContent='Research queue unavailable: '+e.message;
    if($('researchPipeline'))$('researchPipeline').textContent='Pipeline status unavailable: '+e.message;}
}

function activity(){lastActivity=Date.now();if(catnapActive&&workerBusy)stopWorker('Activity resumed. Local task halted; Catnap remains authorized.')}
function releaseTask(task){if(task?.task_id&&task?.lease_token)post('/api/catnap/release',{task_id:task.task_id,lease_token:task.lease_token}).catch(()=>{})}
function createWorker(){
  worker=new Worker('/catnap-worker.js',{type:'module'});
  worker.onmessage=e=>{
    if(e.data.type==='complete'){
      const lease=claimedTask;claimedTask=null;
      workerBusy=false;workerResult=e.data;completed++;
      completedTasks.add(e.data.company_id+'|'+e.data.focus);lastTask=Date.now();
      $('workerMessage').textContent=`Local task complete: ${e.data.n_propositions} propositions · ${e.data.comparisons} comparisons · ${e.data.elapsed_ms} ms. NOT PUBLISHED.`;
      $('lastWork').textContent=`${completed} session task(s) · ${e.data.company_id} / ${e.data.focus} · SHA-256 input ${e.data.checksum.slice(0,20)}… · no contribution credits claimed.`;
      if(catnapActive)$('catnapState').textContent='ARMED / IDLE';
      if($('shareResults').checked && catnapActive){
        const packet={...e.data};
        if(lease){packet.task_id=lease.task_id;packet.lease_token=lease.lease_token;}
        post('/api/catnap/submit',packet).then(response=>{
          $('workerMessage').textContent+=response.duplicate?' Existing validated task found; no duplicate stored.':` Shared coordinator accepted UNREVIEWED result #${response.submission_id}; NOT published.`;
          refreshSubmissions();
        }).catch(error=>{releaseTask(lease);$('workerMessage').textContent+=' Submission rejected: '+error.message});
      }else releaseTask(lease);
    }else if(e.data.type==='error'){workerBusy=false;releaseTask(claimedTask);claimedTask=null;lastTask=Date.now();$('workerMessage').textContent='Local task failed: '+e.data.message;}
  };
  worker.onerror=e=>{workerBusy=false;releaseTask(claimedTask);claimedTask=null;$('workerMessage').textContent='Worker error: '+e.message};
}
function stopWorker(message='Local worker stopped.'){
  workEpoch++;
  if(worker){worker.terminate();worker=null;}
  releaseTask(claimedTask);claimedTask=null;
  workerBusy=false;$('workerMessage').textContent=message;
  if(catnapActive)createWorker();
}
function revoke(){catnapActive=false;stopWorker('Catnap revoked. No computation is running.');$('catnapState').textContent='NOT AUTHORIZED';$('startCatnap').disabled=false;$('stopCatnap').disabled=true;$('runNow').disabled=true;$('catnapConsent').checked=false;}
function chooseCompany(){
  const choice=document.querySelector('input[name="catnapMode"]:checked')?.value||'directed';
  const all=(dataset?.organizations||[]).filter(o=>o.compute_eligible&&o.declaration_count>=3&&!completedTasks.has(o.id+'|'+$('focus').value));
  if(choice==='directed')return all.find(o=>o.id===$('companySelect').value);
  if(choice==='hybrid'){const direct=all.find(o=>o.id===$('companySelect').value);if(direct&&completed===0)return direct;}
  return all.sort((a,b)=>b.queue_points-a.queue_points||a.id.localeCompare(b.id))[0];
}
async function runWork(manual=false){
  if(!catnapActive||workerBusy)return;
  if(document.hidden){$('workerMessage').textContent='Catnap suspended: browser tab is not visible.';return;}
  const focus=$('focus').value;
  const localCompany=chooseCompany();
  const sharing=$('shareResults').checked;
  if(!sharing&&!localCompany){$('workerMessage').textContent='No new eligible local task. Select another organization or focus.';return;}
  workerBusy=true;const epoch=++workEpoch;
  try{
    let propositions,org,task;
    if(sharing){
      const selection=document.querySelector('input[name="catnapMode"]:checked')?.value||'directed';
      $('workerMessage').textContent='Requesting exclusive source-backed task lease from shared coordinator…';
      const response=await post('/api/catnap/claim',{mode:selection,company_id:$('companySelect').value,focus});
      task=response.task;
      if(!catnapActive||epoch!==workEpoch){releaseTask(task);return;}
      if(!task){workerBusy=false;lastTask=Date.now();$('workerMessage').textContent=response.message;return;}
      claimedTask=task;
      propositions=task.propositions;
      org=(dataset?.organizations||[]).find(o=>o.id===task.company_id)||{name:task.company_id};
    }else{
      org=localCompany;
      const d=details.get(org.id)||await get('/api/company/'+encodeURIComponent(org.id));
      if(!catnapActive||epoch!==workEpoch)return;
      details.set(org.id,d);
      const domainMap={climate:['Environment','Purpose','Society'],people:['People'],governance:['Integrity','Governance'],customer:['Customer'],innovation:['Innovation'],finance:['Growth'],quality:['Quality']};
      propositions=d.propositions.filter(p=>!domainMap[focus]||domainMap[focus].includes(p.domain));
      if(propositions.length<3)propositions=d.propositions;
    }
    if(propositions.length<3)throw Error('At least three source-linked propositions are required');
    if(!worker)createWorker();
    lastTask=Date.now();$('catnapState').textContent='COMPUTING';
    $('workerMessage').textContent=`Analyzing ${propositions.length} source-linked declarations for ${org.name} locally…${task?' Shared lease #'+task.task_id:''}`;
    worker.postMessage({type:'analyze',company_id:task?.company_id||org.id,focus,propositions});
  }catch(e){if(epoch===workEpoch){workerBusy=false;releaseTask(claimedTask);claimedTask=null;$('workerMessage').textContent=e.message;}}
}
function idleTick(){if(!catnapActive||workerBusy||document.hidden)return;const waited=Date.now()-lastActivity,threshold=Number($('idleMinutes').value)*60_000,pacing=Number($('workerDuty').value)*1000;if(waited>=threshold&&(lastTask===0||pacing>0&&Date.now()-lastTask>=pacing))runWork();}
async function loadLedger(){try{const data=await get('/api/ledger');$('ledgerBody').innerHTML=`<p class="${data.verification.valid?'status-good':'status-warn'}">${data.verification.valid?'LOCAL HASH CHAIN VALID':'LOCAL HASH CHAIN INVALID'} · ${data.verification.checked} checked · INDEPENDENTLY WITNESSED: NO</p><p class="caption">Local hashes provide tamper evidence against accidental mutation, not independent witnessing, signed contributor identities, or production PPIP compliance.</p>`+data.events.map(e=>`<div class="ledger-item"><span>#${e.id} / ${esc(e.kind)}</span> · ${esc(e.occurred_at)}<br>SHA-256 ${esc(e.event_hash)}</div>`).join('')}catch(e){$('ledgerBody').textContent=e.message}}

async function initializeUserState(){
  try{
    authState=await get('/api/me');
    if(authState.signed_in){
      const view=await get('/api/me/view');cloudView=view.settings||null;
    }
  }catch(e){authState={signed_in:false,csrf:null,user:null,login_available:false}}
  renderUserStatus();
}
function renderUserStatus(){
  const user=authState.user;
  $('authStatus').textContent=user?`Signed in as ${user.name||user.email||'Atlas contributor'}. Your saved views and research queue sync across browsers.`:
    authState.login_available?'Guest session. Sign in with Google to save views and a personal research queue.':
    'Guest session. Google sign-in is not configured on this server; your local settings are still saved in this browser.';
  $('signInGoogle').hidden=!authState.login_available||!!user;
  $('signOutGoogle').hidden=!user;
  $('addToMyQueue').disabled=!user;
}
function fillMyQueueCompany(){
  const node=$('myQueueCompany'),previous=node.value;
  node.innerHTML=(dataset?.organizations||[]).map(o=>`<option value="${esc(o.id)}">${esc(o.name)}</option>`).join('');
  if((dataset?.organizations||[]).some(o=>o.id===previous))node.value=previous;
}
async function refreshMyQueue(){
  const node=$('myQueueRows');
  if(!authState.signed_in){node.innerHTML='<p class="muted small">Sign in to maintain a persistent personal queue.</p>';return}
  try{
    const res=await get('/api/me/queue');
    node.innerHTML=res.queue.length?res.queue.map(q=>`<div class="queue-item"><div><strong>${esc(q.name)}</strong><small>${esc(q.focus)} · priority ${q.priority}</small></div><button type="button" data-my-queue-remove="${esc(q.company_id)}" data-my-queue-focus="${esc(q.focus)}">REMOVE</button></div>`).join(''):'<p class="muted small">No saved investigations yet.</p>';
    for(const btn of node.querySelectorAll('[data-my-queue-remove]'))btn.onclick=async()=>{
      try{await post('/api/me/queue',{company_id:btn.dataset.myQueueRemove,focus:btn.dataset.myQueueFocus,priority:3,remove:true});await refreshMyQueue()}
      catch(e){$('myQueueStatus').textContent=e.message}
    };
  }catch(e){node.textContent=e.message}
}
function humanBytes(n){if(!Number.isFinite(Number(n)))return '—';const x=Number(n);return x>=1073741824?(x/1073741824).toFixed(2)+' GiB':x>=1048576?(x/1048576).toFixed(2)+' MiB':x>=1024?(x/1024).toFixed(1)+' KiB':x+' B'}
async function refreshTelemetry(){
  try{
    const data=await get('/api/telemetry'),v=data.storage;
    const metrics=[['Total research storage',humanBytes(data.total_disk_bytes)],['SQLite database',humanBytes(v.sqlite_bytes)],
       ['WAL',humanBytes(v.wal_bytes)],['Source blobs',humanBytes(v.acquisition_bytes+v.observation_bytes)],
       ['Unique downloaded documents',v.unique_documents],['Sourced excerpts',v.excerpts],
       ['Outbound this minute',data.outbound_last_minute],['Outbound past hour',data.outbound_60m]];
    $('telemetrySummary').innerHTML=metrics.map(([label,value])=>`<div class="metric-card"><strong>${esc(value)}</strong><small>${esc(label)}</small></div>`).join('');
    $('telemetryNetwork').innerHTML=data.network_minute.length?data.network_minute.slice(0,40).map(n=>`<div class="queue-item"><div><strong>${esc(n.host)} · ${esc(n.pipeline)}</strong><small>${esc(n.minute)} · ${esc(n.outcome)} · ${humanBytes(n.bytes)}</small></div><span>${n.requests} req</span></div>`).join(''):'<p class="muted">No outbound activity measured yet; existing historical network calls cannot be reconstructed.</p>';
    $('telemetryHistory').innerHTML=data.storage_history.length?data.storage_history.slice(0,20).map(v=>`<div class="queue-item"><small>${esc(v.minute)}</small><strong>${humanBytes(v.sqlite_bytes+v.wal_bytes+v.acquisition_bytes+v.observation_bytes)}</strong></div>`).join(''):'<p class="muted">First snapshot will appear after the server samples storage.</p>';
    $('myOutboundMetrics').textContent='Sign in to see per-user outbound attribution.';
    if(authState.signed_in){const mine=await get('/api/me/telemetry');
      $('myOutboundMetrics').textContent=`${mine.outbound_60m} HTTPS requests attributed to jobs you started in the last hour (${mine.outbound_last_minute} this minute). System scheduled work is not attributed to you.`;
    }
  }catch(e){$('telemetrySummary').textContent='Metrics unavailable: '+e.message}
}
async function init(){
  enhanced=new EnhanceWindows($('enhanceLayer'));
  operatorDesk=new OperatorDesk({
    getCompanies:()=>dataset?.organizations||[],
    onArchiveChanged:async()=>{await refreshData({preserve:true});pollShared()},
    onAcquire:companyId=>{investigateCompanyId=companyId;switchView('city');setMode('real',true);setInvestigationOpen(true);setInvestigationStep('direct')}
  });
  await initializeUserState();
  try{scene=new GibsonScene($('scene'),(org,point)=>selectOrganization(org,point));$('renderStatus').textContent='WEBGL INITIALIZED';const saved=loadViewSettings();cockpit.spatialCollapsed=typeof saved.spatialCollapsed==='boolean'?saved.spatialCollapsed:(typeof window!=='undefined'&&window.innerWidth<=600);await refreshData();if(['semantic','geographic','relational'].includes(saved.layout))$('layout').value=saved.layout;
  if(['hover','always','off'].includes(saved.nameLabels))$('nameLabels').value=saved.nameLabels;
  if(['equal','evidence'].includes(saved.heightMode))$('heightMode').value=saved.heightMode;
  if(['pan','zoom'].includes(saved.trackpadScroll))$('trackpadScroll').value=saved.trackpadScroll;
  scene?.setTrackpadScroll($('trackpadScroll').value);
  if(['precise','balanced','responsive'].includes(saved.navigationFeel))$('navigationFeel').value=saved.navigationFeel;
  scene?.setNavigationFeel?.($('navigationFeel').value);
  for(const [kind,key] of [['demo','hiddenDemo'],['real','hiddenReal']]){
    if(Array.isArray(saved[key]))hiddenOrgIds[kind]=new Set(saved[key].filter(id=>typeof id==='string'&&id.length<=128).slice(0,5000));
  }
  setMode(saved.mode==='real'?'real':'demo');for(const k of ['x','y','z']){const node=$('axis'+k.toUpperCase());if([...node.options].some(o=>o.value===saved[k]))node.value=saved[k];}scene?.setLayout($('layout').value,axisSettings(),true);renderInvestigateResults();pollShared();}catch(err){console.error(err);$('renderStatus').textContent='VIEW ERROR';$('sceneBadge').textContent='3D VIEW UNAVAILABLE — ARCHIVE STILL ACCESSIBLE';$('databaseStatus').textContent='LOCAL';try{await refreshData();updateStats()}catch(e){$('archiveList').textContent='Server connection failed: '+e.message}}
  document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>switchView(b.dataset.view));$('demoMode').onclick=()=>setMode('demo');$('realMode').onclick=()=>setMode('real');$('layout').onchange=()=>{scene?.setLayout($('layout').value,axisSettings());updateLayoutHelp();saveViewSettings()};for(const id of ['axisX','axisY','axisZ'])$(id).onchange=()=>{scene?.setLayout($('layout').value,axisSettings());saveViewSettings()};for(const id of ['showDeclared','showProvisional','showObserved','showConnections','showFacades'])$(id).onchange=()=>scene?.setOptions({[id]:$(id).checked});$('nameLabels').onchange=()=>{scene?.setNameLabels($('nameLabels').value);saveViewSettings()};$('heightMode').onchange=()=>{scene?.setHeightMode($('heightMode').value);saveViewSettings()};
  $('trackpadScroll').onchange=()=>{scene?.setTrackpadScroll($('trackpadScroll').value);saveViewSettings()};
  $('navigationFeel').onchange=()=>{scene?.setNavigationFeel?.($('navigationFeel').value);saveViewSettings()};
  $('geometryHudClose').onclick=()=>{closeGeometryHud();if(scene?.selected){scene.focusMode='tower';scene.frameObject(scene.selected,'tower')}};
  $('geometryTower').onclick=()=>{closeGeometryHud();if(scene?.selected){scene.focusMode='tower';scene.frameObject(scene.selected,'tower')}};
  $('geometryAnalyze').onclick=()=>{const org=getSelectedOrg();if(org)enhanced?.openGeometry(org,scene?.geometryInfo())};
  $('geometryModelTier').onchange=()=>{const tier=$('geometryModelTier').value;if(scene?.focusGeometry(tier))showGeometryHud(scene.selected.org,tier)};
  $('geometryAlpha').oninput=()=>{scene?.setGeometryOpacity($('geometryAlpha').value);$('geometryAlphaValue').textContent=$('geometryAlpha').value+'%'};
  $('geometryAxisButtons').querySelectorAll('[data-geo-view]').forEach(btn=>btn.onclick=()=>{
    if(scene?.viewGeometryAxis(btn.dataset.geoView)){
      $('geometryAxisButtons').querySelectorAll('[data-geo-view]').forEach(x=>x.classList.toggle('active',x===btn));
    }
  });
  $('inspectorEnhance').onclick=()=>enhanceOrganization(getSelectedOrg());$('investigateSearchBtn').onclick=runInvestigateSearch;$('investigateQuery').onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();runInvestigateSearch()}};$('investigatePrioritize').onclick=investigatePrioritize;$('investigateAcquire').onclick=investigateAcquire;$('investigateRefreshAcquisition').onclick=refreshAcquisitionStatus;$('investigateObserved').onclick=investigateObserved;$('investigateRefreshObserved').onclick=refreshObservedStatus;$('investigateCatnap').onclick=investigateCatnap;$('investigateOpenSelected').onclick=()=>{const org=currentInvestigateCompany();if(org)focusOrganizationInCity(org.id);else $('investigateMessage').textContent='Select or create an organization first.'};$('investigateNominate').onclick=investigateNominate;$('investigateSeedEvidence').onclick=investigateSeedEvidence;
  $('orgFilter').oninput=renderVisibilityMenu;
  $('orgShowAll').onclick=()=>{hiddenOrgIds[mode].clear();applyVisibility()};
  $('orgHideAll').onclick=()=>{for(const o of visibleOrganizations())hiddenOrgIds[mode].add(o.id);applyVisibility()};
  $('orgOnlySelected').onclick=()=>{
    if(!selected||!visibleOrganizations().some(o=>o.id===selected)){$('orgVisibilityMessage').textContent='Select a skyscraper or use ◎ to inspect an organization first.';return}
    hiddenOrgIds[mode]=new Set(visibleOrganizations().filter(o=>o.id!==selected).map(o=>o.id));applyVisibility();
  };
  $('resetCamera').onclick=()=>{closeGeometryHud();scene?.resetCamera();selected=null;selectedPoint=null;renderInspector()};$('toggleMotion').onclick=()=>{scene?.setMotion(!scene.motion);$('toggleMotion').textContent=scene?.motion?'Ⅱ PAUSE MOTION':'▶ RESUME MOTION';$('toggleMotion').setAttribute('aria-pressed',String(scene?.motion))};$('timeline').oninput=e=>{const year=Number(e.target.value);$('yearText').textContent=year;scene?.setYear(year)};$('closeInspector').onclick=()=>{closeGeometryHud();selected=null;selectedPoint=null;scene?.resetCamera();setInspectorExpanded(false);renderInspector();updateInspectorVisibility()};document.querySelectorAll('[data-inspector]').forEach(b=>b.onclick=()=>{inspectorTab=b.dataset.inspector;renderInspector()});$('archiveSearch').oninput=searchArchive;$('archiveFilter').onchange=()=>{archiveShown=100;renderArchive()};$('archiveLoadMore').onclick=()=>{archiveShown+=100;renderArchive()};
  $('savePriority').onclick=async()=>{try{const obj={company_id:$('companySelect').value,focus:$('focus').value,priority:Number($('priority').value),requested_compute:false};const result=await post('/api/preference',obj);$('priorityMessage').textContent=result.message;await refreshData()}catch(e){$('priorityMessage').textContent=e.message}};
  $('nominate').onclick=async()=>{try{const result=await post('/api/nominate',{name:$('nomName').value,ticker:$('nomTicker').value,jurisdiction:$('nomCountry').value});$('nomMessage').textContent=result.message;await refreshData();$('companySelect').value=result.company_id}catch(e){$('nomMessage').textContent=e.message}};
  $('suggestEvidence').onclick=async()=>{try{const result=await post('/api/research/suggest',{company_id:$('suggestCompany').value,domain:$('suggestDomain').value,modality:$('suggestModality').value,text:$('suggestText').value,source_url:$('suggestUrl').value});$('suggestMessage').textContent=`Suggestion #${result.suggestion_id}: PENDING REVIEW. Not published or visible as a corporate claim.`;$('suggestText').value='';await pollShared()}catch(e){$('suggestMessage').textContent=e.message}};
  $('refreshQueue').onclick=refreshQueue;$('refreshSubmissions').onclick=refreshSubmissions;$('loadLedger').onclick=loadLedger;
  $('signInGoogle').onclick=()=>{window.location.href='/auth/google/start'};
  $('signOutGoogle').onclick=async()=>{try{await post('/auth/logout',{});authState={signed_in:false,csrf:null,user:null,login_available:true};cloudView=null;renderUserStatus();refreshMyQueue();}catch(e){$('cloudViewStatus').textContent=e.message}};
  $('refreshMyQueue').onclick=refreshMyQueue;
  $('refreshTelemetry').onclick=refreshTelemetry;
  $('addToMyQueue').onclick=async()=>{try{await post('/api/me/queue',{company_id:$('myQueueCompany').value,focus:$('myQueueFocus').value,priority:Number($('myQueuePriority').value)});$('myQueueStatus').textContent='Saved personal research priority.';await refreshMyQueue()}catch(e){$('myQueueStatus').textContent=e.message}};

  document.addEventListener('click',event=>{
    const button=event.target?.closest?.('[data-cca-action]');
    if(!button)return;
    event.preventDefault();
    openWorkflow(button.dataset.ccaCompany,button.dataset.ccaAction,
                 button.dataset.ccaJob?Number(button.dataset.ccaJob):null);
  });
  bindCockpit();
  sessionReady=true;
  if(appView==='account'){refreshMyQueue();refreshTelemetry()}
  setSpatialCollapsed(cockpit.spatialCollapsed);
  if(scene){scene.onContext=(org,x,y)=>{if(org){selectOrganization(org,null);openContextMenu(org,x,y)}else{beginOrgInvestigation(null,'find')}};
    scene.onInspect=(org,origin)=>{if(org){enhanceOrganization(org,origin)}};
    scene.onGeometry=(org,tier)=>{showGeometryHud(org,tier);inspectorTab='geometry'};
    scene.onGeometryAnalyze=(org,info)=>{enhanced?.openGeometry(org,info)};
    scene.onClear=()=>{selected=null;selectedPoint=null;closeGeometryHud();renderInspector()};
  }
  $('startCatnap').onclick=()=>{if(!$('catnapConsent').checked){$('workerMessage').textContent='Explicit checkbox consent is required.';return}catnapActive=true;completed=0;completedTasks.clear();lastActivity=Date.now();lastTask=0;createWorker();$('catnapState').textContent='ARMED / IDLE';$('workerMessage').textContent='Authorized. Worker will start when this visible page has been idle for the selected interval, or when you click Run Once Now.';$('startCatnap').disabled=true;$('stopCatnap').disabled=false;$('runNow').disabled=false};$('stopCatnap').onclick=revoke;$('runNow').onclick=()=>runWork(true);$('catnapConsent').onchange=()=>{if(catnapActive&&!$('catnapConsent').checked)revoke()};for(const event of ['pointerdown','keydown','touchstart'])document.addEventListener(event,activity,{passive:true});document.addEventListener('visibilitychange',()=>{if(document.hidden){if(catnapActive&&workerBusy)stopWorker('Page hidden: local task terminated.');lastActivity=Date.now()}else {lastActivity=Date.now();pollShared()}});setInterval(idleTick,1000);setInterval(pollShared,10000)
}
init();
