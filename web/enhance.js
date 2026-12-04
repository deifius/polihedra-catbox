/* Gibson Enhance: modeless, movable 2-D copies of skyscraper façades.
 * All external/company text is escaped; HTML is our own trusted template.
 * No scripts or remote document markup are ever executed in the viewer.
 */
export const htmlEscape=value=>String(value??'').replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
export const faceNames=['PRINCIPLES','INTENTIONS','OBSERVATIONS','ANALYSIS'];
export function sourceAnchor(url){
  try{const p=new URL(String(url));if(p.protocol==='https:'||p.protocol==='http:')return `<a href="${htmlEscape(p.href)}" target="_blank" rel="noopener noreferrer">ORIGINAL PUBLIC SOURCE ↗</a>`}catch{}
  return '';
}
const textItem=(kind,text,metadata='',url='')=>`<article class="enhance-entry" tabindex="-1"><div class="enhance-entry-label">${htmlEscape(kind)}${metadata?' / '+htmlEscape(metadata):''}</div><p>${htmlEscape(text)}</p>${sourceAnchor(url)}</article>`;
export function buildFaceHtml(org,detail,facades,face){
  const propositions=detail?.propositions||[],provisional=detail?.provisional_sources||org.provisional_previews||[];
  const synthetic=!!org.synthetic,reportPreviews=org.reported_previews||[];
  const warning=synthetic?'SYNTHETIC / ALL DISPLAYED CONTENT IS FICTIONAL':face===2?'INDEPENDENT REPORTING IS NOT A VERIFIED ACTION OR ADVERSE FINDING':face===3?'NO CONTRADICTION, OMISSION, CORRUPTION OR CAPTURE FINDING IS INFERRED':'SOURCE PROVENANCE AND OPERATOR REVIEW STATUS MUST BE CONSIDERED';
  let content=`<p class="enhance-caution">${htmlEscape(warning)}</p>`;
  const entries=Array.isArray(facades?.[face])?facades[face]:[];
  content+=`<div class="enhance-subheading">FAÇADE ${String(face+1).padStart(2,'0')} / ${faceNames[face]} · ${entries.length} DISPLAY LINES</div>`;
  content+=entries.map(t=>textItem('FAÇADE DISPLAY',t)).join('')||'<p class="enhance-empty">No façade data available.</p>';
  if(!synthetic&&(face===0||face===1)){
    const matches=propositions.filter(p=>face===0?['value','obligation','prohibition'].includes(p.modality):['aspiration','target','strategy','commitment'].includes(p.modality));
    content+=`<div class="enhance-subheading">CLASSIFIED SOURCE RECORDS · ${matches.length}</div>`;
    content+=matches.map(p=>textItem(p.proposition_id||'DECLARATION',p.text,`${p.domain||'UNCLASSIFIED'} · ${p.modality||''} · ${p.provenance||'SOURCE ATTRIBUTION UNVERIFIED'}`,p.source_url)).join('')||'<p class="enhance-empty">No classified records for this façade.</p>';
    if(face===0){content+=`<div class="enhance-subheading">PROVISIONAL EXACT PASSAGES · ${provisional.length}</div>`;
      content+=provisional.map(p=>textItem(`UNREVIEWED / ${p.id||'SOURCE'}`,p.text,'NOT A REVIEWED DECLARATION',p.source_url)).join('')||'<p class="enhance-empty">No provisional passages yet.</p>';
    }
  }
  if(!synthetic&&face===2){
    content+=`<div class="enhance-subheading">PUBLISHER REPORTING / PROVISIONAL · ${reportPreviews.length}</div>`;
    content+=reportPreviews.map(p=>textItem(p.evidence_label||'UNVERIFIED REPORT',p.exact_passage||p.title,`${p.publisher||'PUBLISHER UNKNOWN'} · ${p.status||'UNREVIEWED'} · ${p.seen_at_label||'DATE UNKNOWN'}`,p.article_url)).join('')||'<p class="enhance-empty">No publisher passages available. Absence is not evidence of conduct.</p>';
  }
  if(!synthetic&&face===3)content+='<p class="enhance-empty">Assessment remains unperformed until independently corroborated evidence and an explicit assessment method are available.</p>';
  return content;
}
export class EnhanceWindows{
  constructor(container){
    this.container=container;this.windows=new Map();this.z=10;this.spawn=0;this.suppressOutsideClickUntil=0;
    // An outside click dismisses only the foremost window, without also
    // selecting a building underneath it. Native controls inside stay usable.
    document.addEventListener('pointerdown',e=>{
      if(!this.windows.size||!this.container.isConnected)return;
      if(e.target.closest?.('.enhance-window'))return;
      const window=[...this.windows.values()].sort((a,b)=>Number(b.style.zIndex)-Number(a.style.zIndex))[0];
      if(window){this.suppressOutsideClickUntil=performance.now()+600;this.close(window._data.windowKey,{x:e.clientX,y:e.clientY},true);
        e.preventDefault?.();e.stopPropagation?.();}
    },true);
    document.addEventListener('click',e=>{
      if(performance.now()<this.suppressOutsideClickUntil){
        this.suppressOutsideClickUntil=0;e.preventDefault?.();e.stopPropagation?.();
      }
    },true);
  }
  open(org,detail,facades,options={}){
    if(!org)return;
    const kind=options.kind==='geometry'?'geometry':'facade',key=kind==='geometry'?org.id+':geometry':org.id;
    const existing=this.windows.get(key);
    if(existing){Object.assign(existing._data,{org,detail,facades,geometry:options.geometry||existing._data.geometry,
        face:Number.isInteger(options.face)?options.face:existing._data.face});this.draw(existing);this.raise(existing);existing.focus();return existing}
    if(this.windows.size>=5)this.close(this.windows.keys().next().value);
    const el=document.createElement('section');el.className='enhance-window';el.setAttribute('role','region');el.setAttribute('aria-label','Enhanced façades for '+org.name);el.tabIndex=0;
    const offset=(this.spawn++%4)*26;el.style.left=`calc(26% + ${offset}px)`;el.style.top=`${Math.min(130+offset,200)}px`;
    el.innerHTML=`<header class="enhance-titlebar"><span class="enhance-title">◈ ENHANCE / <span class="enhance-org"></span></span><span class="enhance-title-actions"><button type="button" data-enhance="maximize" title="Maximize / restore">□</button><button type="button" data-enhance="close" aria-label="Close enhanced façade">×</button></span></header><div class="enhance-toolbar" role="tablist" aria-label="Skyscraper façades"></div><div class="enhance-scroll" tabindex="0" role="tabpanel"></div><div class="enhance-search" hidden><label>SEARCH <input type="search" aria-label="Search this façade" placeholder="/ search source text"></label><span class="enhance-search-status"></span><button type="button" data-enhance="search-close" aria-label="Close search">×</button></div><footer class="enhance-footer"><span class="enhance-position">FACE 1 / 4</span><span>j/k scroll · gg/G ends · / find · n/N next · h/l face · ? help · q close</span></footer>`;
    el._data={org,detail,facades,face:Number.isInteger(options.face)?options.face:0,
      kind,windowKey:key,geometry:options.geometry||null,origin:options.quad||null,
      find:'',matches:[],matchIndex:-1,help:false,lastG:0};
    this.container.appendChild(el);this.windows.set(key,el);this.raise(el);
    el.querySelector('[data-enhance="close"]').onclick=()=>this.close(key);
    el.querySelector('[data-enhance="maximize"]').onclick=()=>{el.classList.toggle('is-maximized');this.raise(el)};
    el.querySelector('[data-enhance="search-close"]').onclick=()=>{el.querySelector('.enhance-search').hidden=true;el.querySelector('.enhance-scroll').focus()};
    el.addEventListener('pointerdown',()=>this.raise(el));
    this.setupDrag(el);
    el.addEventListener('keydown',e=>this.onKey(el,e));
    const search=el.querySelector('.enhance-search input');
    search.addEventListener('input',()=>this.search(el,search.value));
    this.draw(el);this.animateOpen(el,options.quad);el.focus();return el;
  }
  openGeometry(org,info,quad){return this.open(org,null,null,{kind:'geometry',geometry:info,quad})}
  prefersReducedMotion(){return typeof window!=='undefined'&&window.matchMedia?.('(prefers-reduced-motion: reduce)')?.matches}
  // Convert the projected, sometimes trapezoidal 3-D façade polygon into a
  // rectangular HTML reading surface. Animations are decorative and safely
  // skipped in environments without Web Animations support.
  animateOpen(el,quad){
    if(this.prefersReducedMotion()||!el.animate)return;
    const rect=el.getBoundingClientRect();
    if(Array.isArray(quad)&&quad.length===4){
      const xs=quad.map(p=>p.x+this.container.getBoundingClientRect().left),
        ys=quad.map(p=>p.y+this.container.getBoundingClientRect().top);
      const minX=Math.min(...xs),minY=Math.min(...ys),maxX=Math.max(...xs),maxY=Math.max(...ys),
        w=Math.max(3,maxX-minX),h=Math.max(3,maxY-minY),
        sx=Math.max(.025,Math.min(2,w/rect.width)),sy=Math.max(.025,Math.min(2,h/rect.height)),
        dx=(minX+maxX-rect.left-rect.right)/2,dy=(minY+maxY-rect.top-rect.bottom)/2;
      const poly=quad.map((p,i)=>`${((xs[i]-minX)/w*100).toFixed(2)}% ${((ys[i]-minY)/h*100).toFixed(2)}%`).join(',');
      el.animate([{transform:`translate(${dx}px,${dy}px) scale(${sx},${sy})`,clipPath:`polygon(${poly})`,opacity:.25,filter:'brightness(2) contrast(2)'},
        {transform:'none',clipPath:'polygon(0 0,100% 0,100% 100%,0 100%)',opacity:1,filter:'none'}],
        {duration:255,easing:'steps(12,end)'});
    }else el.animate([{opacity:0,transform:'scale(.86)',filter:'brightness(2)'},{opacity:1,transform:'scale(1)',filter:'none'}],{duration:180,easing:'steps(9,end)'});
  }
  update(org,detail,facades){const el=this.windows.get(org.id);if(!el)return;Object.assign(el._data,{org,detail,facades});this.draw(el)}
  close(id,pointer=null,animated=true){
    const el=this.windows.get(id);if(!el)return;
    this.windows.delete(id);
    if(!animated||!el.animate||this.prefersReducedMotion()){el.remove();return}
    const rect=el.getBoundingClientRect(),origin=el._data.origin;
    const px=pointer?.x??rect.left+rect.width/2,py=pointer?.y??rect.top+rect.height/2;
    const side=Math.abs(px-(rect.left+rect.width/2))>Math.abs(py-(rect.top+rect.height/2))?
      (px<rect.left?'left':'right'):(py<rect.top?'top':'bottom');
    const exits={left:'polygon(0 0,0 0,0 100%,0 100%)',right:'polygon(100% 0,100% 0,100% 100%,100% 100%)',
      top:'polygon(0 0,100% 0,100% 0,0 0)',bottom:'polygon(0 100%,100% 100%,100% 100%,0 100%)'};
    let final={opacity:0,clipPath:exits[side],filter:'brightness(2) contrast(3)'};
    if(origin?.length===4){
      const a=this.container.getBoundingClientRect(),xs=origin.map(p=>p.x+a.left),ys=origin.map(p=>p.y+a.top),
        cx=(Math.min(...xs)+Math.max(...xs))/2,cy=(Math.min(...ys)+Math.max(...ys))/2;
      final={...final,transform:`translate(${cx-rect.left-rect.width/2}px,${cy-rect.top-rect.height/2}px) scale(.1,.08)`};
    }
    try{const animation=el.animate([{opacity:1,clipPath:'polygon(0 0,100% 0,100% 100%,0 100%)'},final],{duration:205,easing:'steps(10,end)'});
      animation.finished.then(()=>el.remove()).catch(()=>el.remove());
    }catch{el.remove()}
  }
  raise(el){el.style.zIndex=String(++this.z)}
  setupDrag(el){
    const header=el.querySelector('.enhance-titlebar');let drag=null;
    header.addEventListener('pointerdown',e=>{
      if(e.button!==0||e.target.closest('button')||el.classList.contains('is-maximized'))return;
      const bounds=el.getBoundingClientRect(),parent=this.container.getBoundingClientRect();
      drag={id:e.pointerId,x:e.clientX,y:e.clientY,left:bounds.left-parent.left,top:bounds.top-parent.top};header.setPointerCapture?.(e.pointerId);e.preventDefault();this.raise(el);
    });
    header.addEventListener('pointermove',e=>{
      if(!drag||e.pointerId!==drag.id)return;
      const limit=this.container.getBoundingClientRect();
      el.style.left=`${Math.max(0,Math.min(limit.width-80,drag.left+e.clientX-drag.x))}px`;
      el.style.top=`${Math.max(0,Math.min(limit.height-68,drag.top+e.clientY-drag.y))}px`;
    });
    const stop=e=>{if(drag?.id===e.pointerId)drag=null};header.addEventListener('pointerup',stop);header.addEventListener('pointercancel',stop);
  }
  draw(el){
    const {org,detail,facades,face,help,kind,geometry}=el._data;
    el.querySelector('.enhance-org').textContent=org.name+(kind==='geometry'?' / POLYHEDRON':'');
    el.dataset.face=kind==='geometry'?'geometry':String(face);
    el.style.setProperty('--face-accent',kind==='geometry'?'#c398ff':['#57e8d8','#79baff','#edb67b','#ba98f1'][face]);
    const bar=el.querySelector('.enhance-toolbar');
    bar.innerHTML=kind==='geometry'?'<span class="geometry-sheet-tabs">◇ MODEL INSPECTION · MATHEMATICAL AXES / SOURCE EVIDENCE</span>':
      faceNames.map((name,i)=>`<button type="button" role="tab" aria-selected="${i===face}" data-face="${i}" class="${i===face?'active':''}">${String(i+1).padStart(2,'0')} / ${name}</button>`).join('');
    for(const b of bar.querySelectorAll('[data-face]'))b.onclick=()=>{el._data.face=Number(b.dataset.face);el._data.help=false;this.draw(el);el.querySelector('.enhance-scroll').focus()};
    const body=el.querySelector('.enhance-scroll');
    body.innerHTML=kind==='geometry'?this.geometryHtml(geometry):help?'<div class="enhance-help"><h3>GIBSON / LESS CONTROL</h3><p>1–4: switch façade · h/l: previous/next façade · j/k or ↑/↓: scroll · space, f, b: page · gg/G: top/bottom · d/u or Ctrl+D/Ctrl+U: half-page · /: search · n/N: search next/previous · ?: this help · q or Esc: close · drag title to move · resize from lower right corner</p><p>Double-click another skyscraper to open a second window. Untrusted source material is rendered as escaped text and safe links only.</p></div>':buildFaceHtml(org,detail,facades,face);
    body.scrollTop=0;el.querySelector('.enhance-position').textContent=kind==='geometry'?`MODEL / ${geometry?.tier||'NO DATA'} / ${geometry?.pointCount||0} POINTS`:
      `${faceNames[face]} / FACE ${face+1} OF 4${org.synthetic?' / FICTIONAL':' / SOURCE STATUS UNASSESSED'}`;
    if(el._data.find)this.search(el,el._data.find);
  }
  geometryHtml(info){
    if(!info)return '<p class="enhance-empty">No geometry available.</p>';
    const rows=[['Projection',info.synthetic?'FICTIONAL EXAMPLE':'Lexical SVD / TF-IDF'],
      ['Evidence tier',info.tier],['Source-linked points',info.pointCount],['Hull facets',info.faceCount],
      ['Current X',info.axis?.x],['Current Y',info.axis?.y],['Current Z',info.axis?.z],
      ['Model status',info.status]];
    let body='<div class="enhance-subheading">◈ GEOMETRIC CHRONICLE / MODEL PROJECTION</div>';
    body+=rows.map(([name,val])=>textItem(name,val)).join('');
    if(info.variance?.length)body+=textItem('EXPLAINED VARIANCE (PROJECTED AXES)',info.variance.map(x=>(x*100).toFixed(2)+'%').join(' / '));
    body+='<p class="enhance-caution">The plotted axes are mathematical projection dimensions, not automatically ethics, corruption, or performance measurements. Choose XYZ and XY/XZ/YZ camera views in the Geometry HUD. Source-linked passages, where present, remain provisional until separately reviewed.</p>';
    return body;
  }
  search(el,term){
    const data=el._data;data.find=term;data.matches=[...el.querySelectorAll('.enhance-entry')].filter(node=>node.textContent.toLocaleLowerCase().includes(String(term).toLocaleLowerCase()));data.matchIndex=data.matches.length?0:-1;
    el.querySelector('.enhance-search-status').textContent=term?`${data.matches.length} matching passages`:'Type to find';
    if(term&&data.matches.length)data.matches[0].scrollIntoView({block:'nearest'});
  }
  nextMatch(el,step){const d=el._data;if(!d.matches.length)return;d.matchIndex=(d.matchIndex+step+d.matches.length)%d.matches.length;d.matches[d.matchIndex].scrollIntoView({block:'center'});el.querySelector('.enhance-search-status').textContent=`${d.matchIndex+1}/${d.matches.length} passages`}
  onKey(el,e){
    const target=e.target;
    if(target.closest?.('button,input,textarea,select')){
      if(e.key==='Escape'){
        if(el.querySelector('.enhance-search').hidden===false){el.querySelector('.enhance-search').hidden=true;el.querySelector('.enhance-scroll').focus()}
        else this.close(el._data.windowKey,null,true);
        e.preventDefault();
      }
      return;
    }
    if(e.altKey||e.metaKey||(e.ctrlKey&&!['d','u'].includes(e.key.toLowerCase())))return;
    const body=el.querySelector('.enhance-scroll'),key=e.key,lower=key.toLowerCase(),h=body.clientHeight||350;
    let handled=true;
    if(el._data.kind==='geometry'&&'1234hl'.includes(key)&&key.length===1){handled=false}
    else if('1234'.includes(key)&&key.length===1){el._data.face=Number(key)-1;el._data.help=false;this.draw(el)}
    else if(key==='h'||key==='l'){el._data.face=(el._data.face+(key==='h'?3:1))%4;el._data.help=false;this.draw(el)}
    else if(key==='j'||key==='ArrowDown')body.scrollBy({top:46,behavior:'instant'});
    else if(key==='k'||key==='ArrowUp')body.scrollBy({top:-46,behavior:'instant'});
    else if(key===' '||key==='f'||key==='PageDown')body.scrollBy({top:h*.85,behavior:'instant'});
    else if(key==='b'||key==='PageUp')body.scrollBy({top:-h*.85,behavior:'instant'});
    else if(lower==='d'||lower==='u')body.scrollBy({top:(lower==='d'?1:-1)*h*.5,behavior:'instant'});
    else if(key==='G')body.scrollTop=body.scrollHeight;
    else if(key==='g'){if(performance.now()-el._data.lastG<650){body.scrollTop=0;el._data.lastG=0}else el._data.lastG=performance.now()}
    else if(key==='/'){const bar=el.querySelector('.enhance-search');bar.hidden=false;const input=bar.querySelector('input');input.focus();input.select()}
    else if(key==='n'||key==='N')this.nextMatch(el,key==='n'?1:-1);
    else if(key==='?'){el._data.help=!el._data.help;this.draw(el)}
    else if(key==='q'||key==='Escape'){this.close(el._data.windowKey,null,true)}
    else handled=false;
    if(handled)e.preventDefault();
  }
}
