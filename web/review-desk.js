/* Operator Review Desk: explicit, authenticated stages for research governance.
 * Never persist the operator bearer token in storage or a URL. All fetched text
 * is escaped before insertion. No extracted content is auto-published.
 */
const el=id=>document.getElementById(id);
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const statuses={pending_review:'PENDING REVIEW',sent_to_source_review:'FORWARDED TO EVIDENCE REVIEW',approved:'APPROVED, NOT PUBLISHED',rejected:'REJECTED',published:'PUBLISHED'};
const domains=['Environment','Governance','People','Integrity','Customer','Innovation','Growth','Quality','Society'];
const modalities=[['value','Principle / value'],['commitment','Commitment'],['target','Target'],['strategy','Strategy'],['aspiration','Aspiration'],['obligation','Obligation'],['prohibition','Prohibition']];
function publicLink(url){
  try{const u=new URL(url);if(u.protocol==='https:'||u.protocol==='http:')return `<a href="${esc(u.href)}" target="_blank" rel="noopener noreferrer" title="Open original public source">${esc(u.href)}</a>`}
  catch{}return '<span>Invalid source URL</span>';
}
function options(items,selected){return items.map(([value,label])=>`<option value="${esc(value)}" ${value===selected?'selected':''}>${esc(label)}</option>`).join('')}

export class OperatorDesk {
  constructor({getCompanies=()=>[],onArchiveChanged=()=>{},onAcquire=()=>{}}={}){
    this.getCompanies=getCompanies;this.onArchiveChanged=onArchiveChanged;this.onAcquire=onAcquire;
    this.token='';this.authorized=false;this.companyId='';this.step='sources';this.focusJobId=null;
    this.sources=[];this.excerpts=[];this.suggestions=[];this.proposals=[];this.jobs=[];this.reports=[];
    el('reviewUnlock').onclick=()=>this.unlock();
    el('reviewToken').addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();this.unlock()}});
    el('reviewLock').onclick=()=>this.lock();
    el('reviewRefresh').onclick=()=>this.refresh();
    el('reviewAcquireMore').onclick=()=>{if(!this.companyId){this.message('Select the organization with the incomplete acquisition first.');return}this.onAcquire(this.companyId)};
    el('reviewCompany').onchange=()=>{this.companyId=el('reviewCompany').value;this.render()};
    document.querySelectorAll('[data-review-step]').forEach(button=>button.onclick=()=>this.selectStep(button.dataset.reviewStep));
    el('reviewVerifyIdentity').onclick=()=>this.verifyIdentity();
    el('reviewCreateProposal').onclick=()=>this.createProposal();
    this.selectStep('sources');this.populateCompanies();
    if(typeof window!=='undefined')window.addEventListener('pagehide',()=>this.lock());
  }
  async request(path,data=null,temporaryToken=null){
    const token=temporaryToken??this.token;
    if(!token)throw Error('Unlock the Operator Desk first.');
    const req={cache:'no-store',headers:{Authorization:'Bearer '+token}};
    if(data!==null){req.method='POST';req.headers['Content-Type']='application/json';req.body=JSON.stringify(data)}
    const response=await fetch(path,req);
    let payload={};try{payload=await response.json()}catch{}
    if(!response.ok){if(response.status===401&&temporaryToken===null)this.lock('Operator credential rejected. Unlock again.');throw Error(payload.error||`HTTP ${response.status}`)}
    return payload;
  }
  async unlock(){
    if(typeof location!=='undefined' && location.protocol==='http:' && !['localhost','127.0.0.1','::1','[::1]'].includes(location.hostname)){
      this.message('Operator credentials require HTTPS for remote access. Use localhost for local testing.','auth');
      el('reviewToken').value='';return;
    }
    const secret=el('reviewToken').value.trim();
    if(!secret){this.message('Paste the contents of ~/.cca-admin-token (not $admin-token or Google credentials).','auth');return}
    if(secret.length<24){el('reviewToken').value='';this.message('Operator token must be at least 24 characters. Copy the contents of ~/.cca-admin-token and restart the server if its file has changed.','auth');return}
    try{
      await this.request('/api/admin/session',null,secret);
      this.token=secret;this.authorized=true;el('reviewToken').value='';
      el('reviewAuth').classList.add('is-authorized');el('reviewWorkspace').hidden=false;
      el('reviewLock').hidden=false;el('reviewUnlock').hidden=true;
      this.message('Operator session unlocked for this tab only. Lock before leaving.','auth');
      await this.refresh();
    }catch(err){this.token='';this.authorized=false;el('reviewToken').value='';this.message('Unlock failed: '+err.message+'. Confirm this server was started with --admin-token-file ~/.cca-admin-token, and restart it if the file changed.','auth')}
  }
  lock(reason='Operator Desk locked. Private results cleared from the page.'){
    this.token='';this.authorized=false;this.sources=[];this.excerpts=[];this.suggestions=[];this.proposals=[];this.jobs=[];this.reports=[];
    el('reviewToken').value='';el('reviewWorkspace').hidden=true;el('reviewAuth').classList.remove('is-authorized');
    el('reviewLock').hidden=true;el('reviewUnlock').hidden=false;
    for(const id of ['reviewJobs','reviewSources','reviewExcerpts','reviewEvidence','reviewProposals','reviewIdentitySummary','reviewPublicationSummary','reviewReports'])el(id).innerHTML='';
    el('reviewCount').textContent='Private queues cleared';this.message(reason,'auth');
  }
  message(text,scope='review'){el(scope==='auth'?'reviewAuthMessage':'reviewMessage').textContent=text}
  navigate(companyId,step='sources',jobId=null){
    // Retain the target through authentication. Never expose bearer credentials
    // in a URL, storage, or a link query string.
    this.companyId=companyId||'';this.focusJobId=jobId;
    this.selectStep(step);
    if(this.authorized){this.populateCompanies();this.render();this.focusRecord()}
  }
  focusRecord(){
    if(this.focusJobId!==null){
      const element=el('review-job-'+this.focusJobId);
      element?.scrollIntoView?.({behavior:'smooth',block:'center'});
      this.focusJobId=null;
    }
  }
  open(){if(!this.authorized){this.message('Unlock the desk to view private acquisition content.','auth');return}return this.refresh()}
  populateCompanies(){
    const choices=new Map();
    for(const o of this.getCompanies())choices.set(o.id,o.name);
    for(const s of this.sources)choices.set(s.company_id,s.company_name||s.company_id);
    for(const j of this.jobs)if(!choices.has(j.company_id))choices.set(j.company_id,j.company_id);
    for(const e of this.excerpts)if(!choices.has(e.company_id))choices.set(e.company_id,e.company_id);
    for(const s of this.suggestions)if(!choices.has(s.company_id))choices.set(s.company_id,s.company_id);
    for(const p of this.proposals)if(!choices.has(p.company_id))choices.set(p.company_id,p.company_id);
    const control=el('reviewCompany');
    control.innerHTML='<option value="">All organizations</option>'+[...choices].sort((a,b)=>a[1].localeCompare(b[1])).map(([id,name])=>`<option value="${esc(id)}">${esc(name)}</option>`).join('');
    control.value=choices.has(this.companyId)?this.companyId:'';
    if(this.companyId&&!choices.has(this.companyId))this.companyId='';
  }
  selectStep(step){
    if(!['sources','excerpts','evidence','identity','publication','reports'].includes(step))return;
    this.step=step;
    document.querySelectorAll('[data-review-step]').forEach(b=>{
      const active=b.dataset.reviewStep===step;b.classList.toggle('active',active);b.setAttribute('aria-selected',String(active))
    });
    document.querySelectorAll('[data-review-panel]').forEach(p=>{p.hidden=p.dataset.reviewPanel!==step});
  }
  async refresh(){
    if(!this.authorized)return;
    this.message('Refreshing protected research queues…');
    try{
      const [src,ext,sug,prop,jobs,reports]=await Promise.all([
        this.request('/api/admin/acquisition/sources'),this.request('/api/admin/acquisition/excerpts'),
        this.request('/api/admin/research/suggestions'),this.request('/api/admin/research/proposals'),
        fetch('/api/acquisition/jobs',{cache:'no-store'}).then(async r=>{if(!r.ok)throw Error('Acquisition status unavailable');return r.json()}),
        this.request('/api/admin/observations')
      ]);
      if(!this.authorized)return;
      this.sources=src.sources||[];this.excerpts=ext.excerpts||[];
      this.suggestions=sug.suggestions||[];this.proposals=prop.proposals||[];this.jobs=jobs.jobs||[];this.reports=reports.reports||[];
      this.populateCompanies();this.render();this.focusRecord();this.message('Queues refreshed. All dispositions and publications require explicit operator actions.');
    }catch(err){this.message('Queue refresh failed: '+err.message)}
  }
  filtered(items){return this.companyId?items.filter(item=>item.company_id===this.companyId):items}
  sourceCard(s){return `<article class="review-record"><header><strong>DOC #${s.id} · ${esc(s.kind)}</strong><span class="pill">${s.excerpt_count} EXCERPTS</span></header>
    <div>${publicLink(s.url)}</div><div class="caption">${esc(s.content_type)} · ${(s.bytes/1024).toFixed(1)} KiB · fetched ${esc(s.fetched_at)} · company ${esc(s.company_name||s.company_id)}</div>
    <div class="review-digest">SHA-256: ${esc(s.sha256)}</div>${!s.excerpt_count?'<p class="muted small">No extractable declaration candidates in this stored document. Source metadata is not itself an organizational proposition.</p>':''}${s.extraction_diagnostics?`<details class="extract-diagnostics"><summary>EXTRACTION DIAGNOSTICS</summary><pre class="caption">${esc(s.extraction_diagnostics)}</pre></details>`:''}</article>`}
  render(){
    if(!this.authorized)return;
    const jobs=this.filtered(this.jobs),sources=this.filtered(this.sources),excerpts=this.filtered(this.excerpts),suggestions=this.filtered(this.suggestions),proposals=this.filtered(this.proposals),reports=this.filtered(this.reports);
    el('reviewCount').textContent=`${jobs.length} jobs · ${sources.length} documents · ${excerpts.filter(x=>x.status==='pending_review').length} pending excerpts · ${suggestions.filter(x=>x.status==='pending_review').length} pending propositions · ${reports.filter(x=>x.status==='unreviewed').length} provisional publisher reports`;
    el('reviewJobs').innerHTML=jobs.length?jobs.map(j=>`<article class="review-record" id="review-job-${Number(j.id)}"><header><strong>ACQUISITION #${j.id} · ${esc(j.company_id)}</strong><span class="pill">${esc((j.display_state||j.state).replaceAll('_',' '))}</span></header><div>${j.sources} fetched source records · ${j.excerpts} job-local excerpts · ${j.company_unique_passages||0} unique organization passages</div><p class="muted small">${esc(j.summary||'Queued')}</p><div class="workflow-actions"><button class="mini-button" data-desk-jump="${j.excerpts||j.company_unique_passages?'excerpts':'sources'}" data-desk-company="${esc(j.company_id)}">${j.excerpts||j.company_unique_passages?'REVIEW SOURCE PASSAGES':'INSPECT SOURCE DIAGNOSTICS'}</button></div></article>`).join(''):'<p class="muted">No acquisition jobs match the selected organization.</p>';
    el('reviewSources').innerHTML=sources.length?sources.map(s=>this.sourceCard(s)).join(''):'<div class="empty-state">No fetched source documents for this organization.</div>';
    el('reviewEmptyGuidance').hidden=!(jobs.some(j=>j.excerpts===0&&['awaiting_review','failed'].includes(j.state)));
    el('reviewExcerpts').innerHTML=excerpts.length?excerpts.map(e=>this.excerptCard(e)).join(''):'<div class="empty-state">No extracted candidate passages. Inspect source inventory and acquisition diagnostics; there is nothing to review yet.</div>';
    el('reviewEvidence').innerHTML=suggestions.length?suggestions.map(s=>this.suggestionCard(s)).join(''):'<div class="empty-state">No submitted evidence suggestions for this organization. Forward a reviewed excerpt from step 02, or contribute a permitted public source.</div>';
    const selected=this.getCompanies().find(o=>o.id===this.companyId);
    el('reviewIdentitySummary').innerHTML=this.companyId?`<strong>${esc(selected?.name||this.companyId)}</strong><div>${selected?.verified_identity?'Operator-verified identity already recorded.':'Identity not yet operator-verified.'}</div>`:'<p class="muted">Choose one organization in the selector above to verify its identity.</p>';
    el('reviewVerifyIdentity').disabled=!this.companyId||Boolean(selected?.verified_identity);
    el('reviewPublicationSummary').textContent=this.companyId?`Proposing for ${selected?.name||this.companyId}. Only reviewed source-linked declarations will qualify.`:'Select one organization above before creating a snapshot proposal.';
    el('reviewCreateProposal').disabled=!this.companyId;
    el('reviewProposals').innerHTML=proposals.length?proposals.map(p=>this.proposalCard(p)).join(''):'<div class="empty-state">No proposals for the selected organization. A verified identity and approved declarations are required to create one.</div>';
    el('reviewReports').innerHTML=reports.length?reports.map(r=>`<article class="review-record"><header><strong>MEDIA LEAD #${r.id} · ${esc(r.company_id)}</strong><span class="pill">${esc(r.status)}</span></header><p>${esc(r.title)}</p>${r.exact_passage?`<blockquote class="review-quote">${esc(r.exact_passage)}</blockquote>`:'<p class="muted small">Search lead only. Original publisher passage unavailable; this must NOT be treated as evidence of an organizational action.</p>'}<div>${publicLink(r.article_url)}</div><div class="caption">Publisher ${esc(r.publisher)} · indexed ${esc(r.seen_at||'unknown')} · ${esc(r.classification)} · not established behavior</div>${r.source_sha256?`<div class="review-digest">ORIGINAL DOCUMENT SHA-256 ${esc(r.source_sha256)}</div>`:''}${r.fetch_note?`<p class="warning">${esc(r.fetch_note)}</p>`:''}
      ${r.status==='unreviewed'?`<label for="reportNote${r.id}">ATTRIBUTION AND CONTEXT REVIEW (20–1500 CHARACTERS)</label><textarea id="reportNote${r.id}" rows="3" maxlength="1500" placeholder="Identify the publisher, verify the passage and its uncertainty; this does not verify that the event happened."></textarea><div class="buttonbar"><button data-report-review="${r.id}" data-decision="report_reviewed" type="button">VERIFY REPORT ATTRIBUTION</button><button data-report-review="${r.id}" data-decision="rejected" type="button">REJECT REPORT</button></div>`:''}</article>`).join(''):'<div class="empty-state">No news discovery leads for this organization. Start an Observed Actions search under Investigate → Direct.</div>';
    this.wireCards();
  }
  excerptCard(e){const pending=e.status==='pending_review';return `<article class="review-record" data-excerpt="${e.id}"><header><strong>EXCERPT #${e.id} · ${esc(e.company_id)}</strong><span class="pill">${esc(statuses[e.status]||e.status)}</span></header><blockquote class="review-quote">${esc(e.exact_text)}</blockquote><div>${publicLink(e.url)}</div><div class="review-digest">DOC SHA-256 ${esc(e.source_sha256)} · EXCERPT SHA-256 ${esc(e.excerpt_sha256)}</div>
    ${pending?`<div class="fields"><div><label for="excerptDomain${e.id}">DOMAIN</label><select id="excerptDomain${e.id}">${options(domains.map(x=>[x,x]),'Governance')}</select></div><div><label for="excerptModality${e.id}">STATEMENT TYPE</label><select id="excerptModality${e.id}">${options(modalities,'value')}</select></div></div><label for="excerptReason${e.id}">REJECTION REASON (REQUIRED ONLY TO REJECT)</label><textarea id="excerptReason${e.id}" rows="2" maxlength="1500" placeholder="Explain why this excerpt is misleading, irrelevant, or unsuitable."></textarea><div class="buttonbar"><button data-forward-excerpt="${e.id}" type="button">FORWARD TO EVIDENCE REVIEW</button><button data-reject-excerpt="${e.id}" type="button">REJECT EXCERPT</button></div>`:''}</article>`}
  suggestionCard(s){const pending=s.status==='pending_review';return `<article class="review-record"><header><strong>PROPOSITION #${s.id} · ${esc(s.company_id)}</strong><span class="pill">${esc(statuses[s.status]||s.status)}</span></header><div class="caption">${esc(s.domain)} / ${esc(s.modality)}</div><blockquote class="review-quote">${esc(s.text)}</blockquote><div>${publicLink(s.source_url)}</div>
    ${pending?`<label for="evidenceNote${s.id}">SOURCE VERIFICATION AND DECISION RATIONALE (10–1500 CHARACTERS)</label><textarea id="evidenceNote${s.id}" rows="3" maxlength="1500" placeholder="What did you verify in the original source, and why is the classification appropriate?"></textarea><div class="buttonbar"><button data-review-evidence="${s.id}" data-decision="approve" type="button">APPROVE FOR PROPOSAL</button><button data-review-evidence="${s.id}" data-decision="reject" type="button">REJECT</button></div>`:`<div class="muted small">${esc(s.review_note||'')} · ${esc(s.reviewed_at||'')}</div>`}</article>`}
  proposalCard(p){const pending=p.status==='pending_review',approved=p.status==='approved';return `<article class="review-record"><header><strong>PROPOSAL #${p.id} · ${esc(p.company_id)} / ${esc(p.version)}</strong><span class="pill">${esc(statuses[p.status]||p.status)}</span></header><p>${esc(p.synopsis)}</p><div class="review-digest">SOURCE DIGEST ${esc(p.source_digest)} · proposed ${esc(p.submitted_at)}</div>
    ${pending?`<label for="proposalNote${p.id}">REVIEW RATIONALE (10–1500 CHARACTERS)</label><textarea id="proposalNote${p.id}" rows="3" maxlength="1500" placeholder="Confirm scope, source links, limitations, and whether this snapshot is fit for publication."></textarea><div class="buttonbar"><button data-review-proposal="${p.id}" data-decision="approve" type="button">APPROVE PROPOSAL</button><button data-review-proposal="${p.id}" data-decision="reject" type="button">REJECT PROPOSAL</button></div>`:''}
    ${approved?`<div class="warning">Separate publication action. This publishes a declaration-only version, not findings of misconduct.</div><button data-publish-proposal="${p.id}" type="button" class="primary-btn">PUBLISH REVIEWED SNAPSHOT</button>`:''}
    ${!pending?`<div class="muted small">${esc(p.reviewer_note||'')} · ${esc(p.reviewed_at||'')}</div>`:''}</article>`}
  wireCards(){
    for(const b of document.querySelectorAll('[data-desk-jump]'))b.onclick=()=>this.navigate(b.dataset.deskCompany,b.dataset.deskJump);
    for(const b of document.querySelectorAll('[data-report-review]'))b.onclick=()=>this.perform('/api/admin/observations/review',{lead_id:Number(b.dataset.reportReview),decision:b.dataset.decision,note:el('reportNote'+b.dataset.reportReview).value},'Reporting attribution reviewed; no action, misconduct, or allegation has been established.');
    for(const b of document.querySelectorAll('[data-forward-excerpt]'))b.onclick=()=>this.perform('/api/admin/acquisition/forward',{excerpt_id:Number(b.dataset.forwardExcerpt),domain:el('excerptDomain'+b.dataset.forwardExcerpt).value,modality:el('excerptModality'+b.dataset.forwardExcerpt).value},'Excerpt forwarded to separate evidence review; not published.');
    for(const b of document.querySelectorAll('[data-reject-excerpt]'))b.onclick=()=>this.perform('/api/admin/acquisition/reject',{excerpt_id:Number(b.dataset.rejectExcerpt),note:el('excerptReason'+b.dataset.rejectExcerpt).value},'Excerpt rejected; event recorded in local ledger.');
    for(const b of document.querySelectorAll('[data-review-evidence]'))b.onclick=()=>this.perform('/api/admin/research/evidence-review',{suggestion_id:Number(b.dataset.reviewEvidence),decision:b.dataset.decision,note:el('evidenceNote'+b.dataset.reviewEvidence).value},'Evidence decision saved; no public publication.');
    for(const b of document.querySelectorAll('[data-review-proposal]'))b.onclick=()=>this.perform('/api/admin/research/review',{proposal_id:Number(b.dataset.reviewProposal),decision:b.dataset.decision,note:el('proposalNote'+b.dataset.reviewProposal).value},'Proposal decision saved. Publication is still a separate step.');
    for(const b of document.querySelectorAll('[data-publish-proposal]'))b.onclick=async()=>{
      if(!window.confirm('Publish this reviewed declaration-only snapshot to the SHARED public archive? This action creates a versioned record and cannot be silently undone.'))return;
      await this.perform('/api/admin/research/publish',{proposal_id:Number(b.dataset.publishProposal)},'Reviewed snapshot published to shared archive.');
      await this.onArchiveChanged();
    };
  }
  async perform(path,data,success){
    if(!this.authorized)return;
    try{const outcome=await this.request(path,data);await this.refresh();this.message(success);return outcome}
    catch(error){this.message('Action rejected: '+error.message);return null}
  }
  async verifyIdentity(){if(!this.companyId){this.message('Select an organization first.');return}
    const note=el('reviewIdentityNote').value;const ok=await this.perform('/api/admin/company/verify',{company_id:this.companyId,note},'Identity operator verification recorded; this is not independent certification.');
    if(ok){el('reviewIdentityNote').value='';await this.onArchiveChanged()}
  }
  async createProposal(){if(!this.companyId){this.message('Select one organization first.');return}
    const ok=await this.perform('/api/admin/research/propose',{company_id:this.companyId,version:el('reviewVersion').value,synopsis:el('reviewSynopsis').value},'Version proposal created; approval and publication remain separate.');
    if(ok){el('reviewVersion').value='';el('reviewSynopsis').value=''}
  }
}
