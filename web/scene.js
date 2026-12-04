/* Gibson City rendering engine. WebGL 1+, no CDN, no external dependencies.
 * Geometry is an interface metaphor. Source-backed point clouds are lexical,
 * not confirmed ethical or organizational 'shapes'.
 */
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const hash=s=>{let h=2166136261;for(let i=0;i<String(s).length;i++){h^=String(s).charCodeAt(i);h=Math.imul(h,16777619)}return h>>>0};
const rand=(id,offset=0)=>((hash(id+':'+offset)%100000)/100000);
const rgba=(hex)=>{const n=parseInt(hex.replace('#',''),16);return [(n>>16&255)/255,(n>>8&255)/255,(n&255)/255]};
function perspective(fovy,aspect,near,far){const f=1/Math.tan(fovy/2),q=1/(near-far);return new Float32Array([f/aspect,0,0,0,0,f,0,0,0,0,(far+near)*q,-1,0,0,2*far*near*q,0])}
function lookAt(eye,target){let z=norm(sub(eye,target)),x=norm(cross([0,1,0],z)),y=cross(z,x);return new Float32Array([x[0],y[0],z[0],0,x[1],y[1],z[1],0,x[2],y[2],z[2],0,-dot(x,eye),-dot(y,eye),-dot(z,eye),1])}
function multiply(a,b){let o=new Float32Array(16);for(let c=0;c<4;c++)for(let r=0;r<4;r++)for(let k=0;k<4;k++)o[c*4+r]+=a[k*4+r]*b[c*4+k];return o}
function sub(a,b){return a.map((v,i)=>v-b[i])}
function dot(a,b){return a.reduce((acc,v,i)=>acc+v*b[i],0)}
function cross(a,b){return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]}
function norm(a){const d=Math.hypot(...a)||1;return a.map(v=>v/d)}
function shader(gl,type,src){const obj=gl.createShader(type);gl.shaderSource(obj,src);gl.compileShader(obj);if(!gl.getShaderParameter(obj,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(obj));return obj}
function program(gl,vs,fs){const p=gl.createProgram();gl.attachShader(p,shader(gl,gl.VERTEX_SHADER,vs));gl.attachShader(p,shader(gl,gl.FRAGMENT_SHADER,fs));gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));return p}
const VERT=`attribute vec3 aPos;attribute vec3 aColor;attribute vec2 aUV;uniform mat4 uVP;varying vec3 vColor;varying vec2 vUV;varying float vDist;void main(){vec4 p=uVP*vec4(aPos,1.0);gl_Position=p;vColor=aColor;vUV=aUV;vDist=p.w;}`;
const WALL=`precision mediump float;varying vec3 vColor;varying vec2 vUV;varying float vDist;uniform float uTime;uniform float uAlpha;uniform float uDim;uniform float uDimSeed;uniform float uDimVariant;void main(){float sx=fract(vUV.x*10.0);float sy=fract(vUV.y*24.0);float win=step(.2,sx)*step(.26,sy)*step(sx,.82)*step(sy,.82);float tw=.55+.45*sin(floor(vUV.x*10.0)*2.3+floor(vUV.y*24.0)*3.8+uTime*.65);vec3 col=mix(vColor*.13,vColor*(.24+.70*tw),win*.83);float bands=pow(max(0.,sin(vUV.y*98.0-uTime*1.2)),20.0);col+=vColor*bands*.25;float fog=clamp((vDist-65.0)/210.0,0.0,.78);float tile=fract(sin(dot(floor(vUV*vec2(9.0,32.0)),vec2(12.9898,78.233))+uDimSeed*27.17)*43758.545);
  float wipe=smoothstep(-.09,.14,uDim-(vUV.y*.68+tile*.23));
  float mosaic=smoothstep(-.09,.14,uDim-(floor(vUV.x*9.)/9.*.44+floor(vUV.y*16.)/16.*.43+tile*.13));
  float flick=step(.89,fract(sin(floor(uTime*19.)*5.29+tile*49.0+uDimSeed*16.)*93.));
  float pulse=flick*step(.12,uDim)*(1.-step(.95,uDim));
  float transition=uDimVariant<.5?wipe:uDimVariant<1.5?mosaic:(.50*wipe+.50*mosaic);
  float fragmentAlpha=1.-(.24+.12*step(.5,uDimVariant))*transition-.18*pulse*transition;
  gl_FragColor=vec4(mix(col,vec3(.012,.045,.076),fog),uAlpha*fragmentAlpha);}`;
const FLAT=`precision mediump float;varying vec3 vColor;varying vec2 vUV;varying float vDist;uniform float uAlpha;uniform float uDim;uniform float uDimSeed;uniform float uDimVariant;void main(){float fog=clamp((vDist-95.0)/280.0,0.0,.55);float h=fract(sin(dot(floor(vUV*vec2(13.,19.)),vec2(12.99,78.23))+uDimSeed*23.)*43758.5);
  float wipe=smoothstep(.0,.22,uDim-vUV.y*.63-h*.24);
  gl_FragColor=vec4(mix(vColor,vec3(.017,.06,.09),fog),uAlpha*(1.-.18*wipe));}`;
const TEXVERT=`attribute vec3 aPos;attribute vec2 aUV;uniform mat4 uVP;varying vec2 vUV;void main(){gl_Position=uVP*vec4(aPos,1.0);vUV=aUV;}`;
const TEXFRAG=`precision mediump float;varying vec2 vUV;uniform sampler2D uTexture;uniform float uScroll;uniform float uAlpha;void main(){vec2 uv=vec2(vUV.x,fract(vUV.y-uScroll));vec4 c=texture2D(uTexture,uv);gl_FragColor=vec4(c.rgb,c.a*.92*uAlpha);}`;
function createProgramState(gl,vs,fs,attrs){const p=program(gl,vs,fs),out={p,loc:{}};for(const a of attrs)out.loc[a]=gl.getAttribLocation(p,a);out.vp=gl.getUniformLocation(p,'uVP');out.alpha=gl.getUniformLocation(p,'uAlpha');out.time=gl.getUniformLocation(p,'uTime');out.dim=gl.getUniformLocation(p,'uDim');out.dimSeed=gl.getUniformLocation(p,'uDimSeed');out.dimVariant=gl.getUniformLocation(p,'uDimVariant');out.tex=gl.getUniformLocation(p,'uTexture');out.buf=gl.createBuffer();return out}
function addTri(buff,p1,p2,p3,col,uv1=[0,0],uv2=[1,0],uv3=[1,1]){for(const [pt,uv] of [[p1,uv1],[p2,uv2],[p3,uv3]])buff.push(...pt,...col,...uv)}
function addQuad(buff,a,b,c,d,color){addTri(buff,a,b,c,color,[0,0],[1,0],[1,1]);addTri(buff,a,c,d,color,[0,0],[1,1],[0,1])}
function line(buf,a,b,color){buf.push(...a,...color,0,0,...b,...color,0,0)}
// Low-albedo facet material: per-face diffuse shading, shadow, and a restrained
// view-dependent specular glint. This is visual geometry, never a moral score.
function shadedFacet(a,b,c,base,eye){
  const n=norm(cross(sub(b,a),sub(c,a))),center=centroid([a,b,c]);
  const light=norm([.42,.88,.31]),view=norm(sub(eye,center));
  const diffuse=Math.max(0,dot(n,light));
  const half=norm(light.map((v,i)=>v+view[i]));
  const specular=Math.pow(Math.max(0,dot(n,half)),24);
  const shade=.19+.48*diffuse+.20*Math.max(0,dot(n,view));
  return base.map(v=>clamp(v*shade+specular*.35,0,1));
}
function texturedQuad(buf,a,b,c,d){for(const [p,uv] of [[a,[0,0]],[b,[1,0]],[c,[1,1]],[a,[0,0]],[c,[1,1]],[d,[0,1]]])buf.push(...p,...uv)}

function centroid(points){const c=[0,0,0];for(const p of points){c[0]+=p[0];c[1]+=p[1];c[2]+=p[2]}return c.map(v=>v/Math.max(1,points.length))}
function hullFaces(points){
  if(points.length<4)return [];
  const eps=1e-4,faces=[],seen=new Set(),center=centroid(points);
  for(let i=0;i<points.length-2;i++)for(let j=i+1;j<points.length-1;j++)for(let k=j+1;k<points.length;k++){
    const a=points[i],b=points[j],c=points[k],n=cross(sub(b,a),sub(c,a));
    const mag=Math.hypot(...n);if(mag<eps)continue;
    let pos=0,neg=0;
    for(let m=0;m<points.length;m++)if(m!==i&&m!==j&&m!==k){const side=dot(n,sub(points[m],a));if(side>eps)pos++;else if(side<-eps)neg++;if(pos&&neg)break}
    if(pos&&neg)continue;
    let tri=[i,j,k];
    if(dot(n,sub(center,a))>0)tri=[i,k,j];
    const key=tri.slice().sort((x,y)=>x-y).join('-');
    if(seen.has(key))continue;
    seen.add(key);faces.push(tri);
  }
  return faces;
}
function edgeKey(a,b){return a<b?`${a}:${b}`:`${b}:${a}`}
// Enforce actual glyph width, including unusually long unbroken words.
function facadeLines(ctx,text,width,maxLines=5){
  const words=String(text).replace(/\s+/g,' ').trim().split(' '),lines=[];let current='';
  for(let word of words){
    while(ctx.measureText(word).width>width&&word.length>1){
      let n=word.length-1;while(n>1&&ctx.measureText(word.slice(0,n)+'-').width>width)n--;
      if(current){lines.push(current);current=''}
      lines.push(word.slice(0,n)+'-');word=word.slice(n);
    }
    const next=current?current+' '+word:word;
    if(current&&ctx.measureText(next).width>width){lines.push(current);current=word}else current=next;
    if(lines.length>=maxLines)break;
  }
  if(current&&lines.length<maxLines)lines.push(current);
  if(lines.length>maxLines)lines.length=maxLines;
  return lines;
}
const MAX_TEXTURED_TOWERS=40;
const hashJitter=(id,i)=>((hash(id+':layout:'+i)%10000)/10000-.5);
// Lexical position is cross-company text similarity, NOT organizational merit.
export function sourcePositions(organizations,layout){
  const n=organizations.length, positions=new Map();
  if(!n)return positions;
  if(layout==='geographic'){
    // A *categorical jurisdiction grouping*, not invented HQ latitudes/longitudes.
    const groups=new Map();for(const o of organizations){const key=(o.jurisdiction||'Unspecified jurisdiction').trim()||'Unspecified jurisdiction';if(!groups.has(key))groups.set(key,[]);groups.get(key).push(o)}
    const names=[...groups.keys()].sort();
    names.forEach((name,i)=>{const angle=2*Math.PI*i/names.length,group=groups.get(name).sort((a,b)=>a.id.localeCompare(b.id));
      const dist=names.length===1?0:Math.min(66,Math.max(28,names.length*9));
      group.forEach((o,j)=>{const a=j*2.4,r=group.length===1?0:6+5*Math.sqrt(j);positions.set(o.id,[Math.cos(angle)*dist+Math.cos(a)*r,Math.sin(angle)*dist+Math.sin(a)*r])})});
    return positions;
  }
  if(layout==='relational'){
    // Verified network edges only. Unconnected organizations are isolated.
    const byId=new Map(organizations.map(o=>[o.id,o]));
    const parents=new Map(organizations.map(o=>[o.id,o.id]));
    const root=id=>{while(parents.get(id)!==id)id=parents.get(id);return id};
    for(const o of organizations)for(const e of (o.relationships||[])){
      if(e?.verified!==true||!byId.has(e.target_id))continue;
      const a=root(o.id),b=root(e.target_id);if(a!==b)parents.set(b,a);
    }
    const groups=new Map();for(const o of organizations){const k=root(o.id);if(!groups.has(k))groups.set(k,[]);groups.get(k).push(o)}
    const clusters=[...groups.values()].sort((a,b)=>a[0].id.localeCompare(b[0].id));
    clusters.forEach((group,i)=>{const angle=2*Math.PI*i/clusters.length,dist=clusters.length===1?0:Math.min(74,Math.max(27,clusters.length*8));
      group.forEach((o,j)=>{const a=2*Math.PI*j/group.length,r=group.length===1?0:8+group.length;positions.set(o.id,[Math.cos(angle)*dist+Math.cos(a)*r,Math.sin(angle)*dist+Math.sin(a)*r])})});
    return positions;
  }
  // Transparent, deterministic lexical MDS from the shared vocabulary of
  // available sourced declarations. Uncharacterized records stay on a ring.
  const ready=organizations.filter(o=>Array.isArray(o.semantic_terms)&&o.semantic_terms.length>=3).sort((a,b)=>a.id.localeCompare(b.id));
  const pending=organizations.filter(o=>!ready.includes(o)).sort((a,b)=>a.id.localeCompare(b.id));
  if(ready.length===1){positions.set(ready[0].id,[0,0])}
  else if(ready.length>1){
    const docs=ready.map(o=>new Set(o.semantic_terms)),df=new Map();
    for(const d of docs)for(const term of d)df.set(term,(df.get(term)||0)+1);
    const vectors=docs.map(d=>{const v=new Map();let magnitude=0;for(const w of d){const x=1+Math.log((ready.length+1)/((df.get(w)||1)+1));v.set(w,x);magnitude+=x*x}const m=Math.sqrt(magnitude)||1;for(const [w,x] of v)v.set(w,x/m);return v});
    const cosine=(i,j)=>{const a=vectors[i],b=vectors[j];let total=0;for(const [w,x] of a)total+=x*(b.get(w)||0);return Math.max(-1,Math.min(1,total))};
    const distance=(i,j)=>Math.sqrt(Math.max(0,2-2*cosine(i,j)));
    let first=0,second=1,best=-1;
    for(let j=1;j<ready.length;j++){const d=distance(first,j);if(d>best){best=d;second=j}}
    const D=Math.max(.15,distance(first,second));
    const coords=ready.map((o,i)=>{const da=distance(i,first),db=distance(i,second);
      const x=(da*da + D*D - db*db)/(2*D),y=Math.sqrt(Math.max(0,da*da-x*x));return [x,y]});
    let third=-1;for(let j=0;j<ready.length;j++)if(j!==first&&j!==second&&(third<0||coords[j][1]>coords[third][1]))third=j;
    if(third>=0){const anchor=coords[third];for(let j=0;j<ready.length;j++)if(j!==third&&coords[j][1]>0){
      const actual=distance(j,third),positive=Math.hypot(coords[j][0]-anchor[0],coords[j][1]-anchor[1]),negative=Math.hypot(coords[j][0]-anchor[0],-coords[j][1]-anchor[1]);
      if(Math.abs(negative-actual)<Math.abs(positive-actual))coords[j][1]*=-1;
    }}
    let minX=Math.min(...coords.map(p=>p[0])),maxX=Math.max(...coords.map(p=>p[0]));
    let minY=Math.min(...coords.map(p=>p[1])),maxY=Math.max(...coords.map(p=>p[1]));
    const range=Math.max(maxX-minX,maxY-minY,.15),mx=(minX+maxX)/2,my=(minY+maxY)/2;
    ready.forEach((o,i)=>positions.set(o.id,[(coords[i][0]-mx)*95/range+hashJitter(o.id,1)*2,(coords[i][1]-my)*95/range+hashJitter(o.id,2)*2]));
  }
  pending.forEach((o,i)=>{const a=2*Math.PI*i/Math.max(1,pending.length),r=ready.length?77:(pending.length===1?0:Math.max(9,pending.length*6));positions.set(o.id,[r*Math.cos(a),r*Math.sin(a)])});
  return positions;
}
export class GibsonScene{
  constructor(canvas,onPick){this.canvas=canvas;this.onPick=onPick;this.gl=canvas.getContext('webgl2',{antialias:true,alpha:false,preserveDrawingBuffer:true})||canvas.getContext('webgl',{antialias:true,alpha:false,preserveDrawingBuffer:true});if(!this.gl)throw Error('WebGL is unavailable in this browser.');const gl=this.gl;
    this.wall=createProgramState(gl,VERT,WALL,['aPos','aColor','aUV']);this.flat=createProgramState(gl,VERT,FLAT,['aPos','aColor','aUV']);this.textureShader=createProgramState(gl,TEXVERT,TEXFRAG,['aPos','aUV']);
    this.labelLayer=document.createElement('canvas');this.labelLayer.className='scene-label-canvas';this.labelLayer.setAttribute('aria-hidden','true');canvas.parentNode.insertBefore(this.labelLayer,canvas.nextSibling);this.ctx=this.labelLayer.getContext('2d');
    this.organizations=[];this.towers=[];this.selected=null;this.selectedPoint=null;this.focusMode='city';this.geometryTier='reviewed';this.hover=null;this.hiddenIds=new Set();this.nameLabels='hover';this.heightMode='evidence';this.mode='demo';this.layout='semantic';this.axis={x:'environment',y:'governance',z:'people'};this.year=2026;this.motion=true;this.geometryOpacity=.30;this.options={showDeclared:true,showProvisional:true,showObserved:true,showConnections:true,showFacades:true};this.yaw=.67;this.pitch=.53;this.distance=140;this.target=[0,13,0];this.targetGoal=[0,13,0];this.cameraGoal=140;this.vp=new Float32Array(16);this.facadeCache=new Map();this.geometryCache=new Map();this.focusOffsetNdc=0;this.focusOffsetNdcGoal=0;this.onContext=null;this.onInspect=null;this.onGeometry=null;this.onGeometryAnalyze=null;this.onClear=null;this.suppressContextUntil=0;this.textureShader.scroll=gl.getUniformLocation(this.textureShader.p,'uScroll');this.drag=null;this.pointers=new Map();this.touchGesture=null;this.trackpadScroll='zoom';this.navigationFeel='balanced';this.gestureScale=1;this.orbitCarry={yaw:0,pitch:0};this.hoverVertex=null;this.lastTouchTap=null;this.lastPicked=null;this.lastEnhanceAt=0;this.time=0;this.last=performance.now();this.boundFrame=this.frame.bind(this);
    gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);
    this.setupInput();requestAnimationFrame(this.boundFrame);
  }
  setData(organizations,mode,preserve=false){
    const oldId=preserve?this.selected?.org.id:null,oldPoint=preserve?this.selectedPoint:null,oldFocus=this.focusMode,oldTier=this.geometryTier;
    const prior=preserve?new Map(this.towers.map(t=>[t.org.id,t])):new Map();
    this.clearFacadeCache();this.geometryCache.clear();this.mode=mode;this.organizations=organizations;
    this.selected=null;this.selectedPoint=null;this.focusMode='city';this.hover=null;
    this.towers=organizations.map((org,i)=>{const before=prior.get(org.id);return {org,i,x:before?.x??0,z:before?.z??0,y:before?.y??0,tx:0,tz:0,ty:0,h:before?.h??20,th:20,w:5.6,d:5.6,dimProgress:before?.dimProgress??(this.selected?1:0)}});
    this.setLayout(this.layout,this.axis,true);
    if(!preserve)this.resetCamera();
    else if(oldId&&!this.hiddenIds.has(oldId)){
      this.selected=this.towers.find(t=>t.org.id===oldId)||null;
      this.selectedPoint=this.selected?oldPoint:null;
      if(this.selected){this.focusMode=oldFocus;this.geometryTier=oldTier;}
    }
  }
  clearFacadeCache(){for(const item of this.facadeCache.values())for(const tex of item.textures)this.gl.deleteTexture?.(tex);this.facadeCache.clear()}
  setVisibility(hidden){this.hiddenIds=new Set(hidden);if(this.selected&&this.hiddenIds.has(this.selected.org.id)){this.selected=null;this.selectedPoint=null;this.focusMode='city'}if(this.hover&&this.hiddenIds.has(this.hover.org.id))this.hover=null;this.hoverVertex=null}
  isVisible(t){return !this.hiddenIds.has(t.org.id)}
  setNameLabels(mode){if(['off','hover','always'].includes(mode))this.nameLabels=mode}
  setHeightMode(mode){if(['equal','evidence'].includes(mode)){this.heightMode=mode;this.setLayout(this.layout,this.axis,true)}}
  setLayout(layout,axis=this.axis,instant=false){this.layout=layout;this.axis={...axis};this.geometryCache.clear();const n=this.towers.length;const loc=this.mode==='real'?sourcePositions(this.organizations,layout):null;for(let i=0;i<n;i++){const t=this.towers[i],o=t.org,seed=rand(o.id,3);let x,z,y=0;if(this.mode==='demo'){
       const f=k=>Number(o.features?.[k]??0);
       if(layout==='semantic'){x=f(axis.x)*52+(rand(o.id,1)-.5)*11;z=f(axis.y)*48+(rand(o.id,2)-.5)*11;y=f(axis.z)*4+4}
       else if(layout==='geographic'){x=(o.demoGeo?.[0]??0)*63;z=(o.demoGeo?.[1]??0)*55;y=0}
       else {const category=o.group??0;const cluster=category*2*Math.PI/6,local=Math.floor(i/6),angle=local*2.39996;const radius=3+local*3.7;x=Math.sin(cluster)*47+Math.cos(angle)*radius;z=Math.cos(cluster)*47+Math.sin(angle)*radius;y=0}
     }else{ // Evidence-derived lexical or categorical arrangement, never implied moral rankings.
       [x,z]=loc.get(o.id)||[0,0];y=0;
     }
     const stage=o.stage||'requested';
     // Research activity, not corporate size, ethics or influence. One unique
     // substantive source makes a visible difference; repeated SEC indexes do not.
     const c=o.research_coverage||{};
     const units=(c.substantive_sources||0)*2.1+Math.min(24,c.candidate_excerpts||0)*.33+
       Math.min(50,c.reviewed_propositions||0)*.18+Math.min(15,o.reported_action_count||0)*.25;
     const towerGrowth=16+51*(1-Math.exp(-Math.max(0,units)/5.2));
     t.tx=x;t.tz=z;t.ty=y;
     t.th=this.mode==='demo'?17+Math.round((o.scale??.5)*38):this.heightMode==='equal'?37:towerGrowth;
     t.w=this.mode==='demo'?5.2+rand(o.id,7)*2.8:(stage==='requested'&&units===0?7.8:9);
     t.d=t.w;if(instant||!Number.isFinite(t.x)){t.x=x;t.z=z;t.y=y}
     if(!Number.isFinite(t.h))t.h=t.th;
  }
  }
  setYear(year){this.year=year;if(this.mode==='demo'){for(const t of this.towers){const delta=Math.sin((year-2017)*.7+rand(t.org.id,9)*8)*2;t.tx+=0;t.h=17+Math.round((t.org.scale??.5)*38)+delta*2}}}
  setOptions(o){Object.assign(this.options,o)}
  setMotion(motion){this.motion=motion}
  setFocusOffsetNdc(value){this.focusOffsetNdcGoal=clamp(Number(value)||0,-.8,.8)}
  resetCamera(){this.targetGoal=[0,15,0];this.cameraGoal=this.mode==='real'&&this.towers.length<4?75:140;this.yaw=.67;this.pitch=.53;this.selected=null;this.selectedPoint=null;this.focusMode='city';this.hover=null;this.hoverVertex=null;this.orbitCarry={yaw:0,pitch:0}}
  // All camera framing is computed from actual world-space bounds. It is not a
  // company size or quality metric, and does not modify source geometry.
  framingPoints(t,kind='tower',tier=this.geometryTier){
    const rise=Math.max(0,t.th-t.h);
    if(kind==='geometry'){
      if(t.org.synthetic){return [[t.x-5,t.y+t.h+rise+5,t.z-5],[t.x+5,t.y+t.h+rise+16,t.z+5]]}
      const coords=this.realPointCoords(t,tier).map(p=>[p.world[0],p.world[1]+rise,p.world[2]]);
      return coords.length?coords:[];
    }
    const points=[];
    for(const dx of [-t.w/2,t.w/2])for(const dz of [-t.d/2,t.d/2])for(const y of [t.y-1,t.y+Math.max(t.h,t.th)])points.push([t.x+dx,y,t.z+dz]);
    if(t.org.synthetic){points.push([t.x,t.y+Math.max(t.h,t.th)+16,t.z]);}
    else for(const tier of ['reviewed','provisional','reported']){
      const enabled=tier==='reviewed'?this.options.showDeclared:tier==='provisional'?this.options.showProvisional:this.options.showObserved;
      if(enabled)points.push(...this.realPointCoords(t,tier).map(x=>[x.world[0],x.world[1]+rise,x.world[2]]));
    }
    return points;
  }
  projectionOf(point,target,distance){
    const {forward,right,up}=this.cameraBasis(),rel=sub(point,target),depth=distance+dot(rel,forward);
    if(depth<=.1)return null;
    const t=Math.tan(.88/2),aspect=(this.width||1000)/(this.height||700);
    return {x:.5+(dot(rel,right)/depth/t/aspect+(this.selected?this.focusOffsetNdcGoal:0))*.5,
      y:.5-dot(rel,up)/depth/t*.5};
  }
  frameObject(t,kind='tower',tier='reviewed'){
    const points=this.framingPoints(t,kind,tier);
    if(!points.length)return false;
    const center=centroid(points),target=[t.x,center[1],t.z];
    const top=kind==='tower'?.085:.15,bottom=kind==='tower'?.84:.85;
    const bounds=(d)=>{const screen=points.map(p=>this.projectionOf(p,target,d)).filter(Boolean);
      return {min:Math.min(...screen.map(p=>p.y)),max:Math.max(...screen.map(p=>p.y)),
        minX:Math.min(...screen.map(p=>p.x)),maxX:Math.max(...screen.map(p=>p.x))};};
    let d=90;
    // Solve zoom and vertical placement together: a shifted camera target
    // changes perspective depths, so one distance solve is insufficient.
    for(let outer=0;outer<14;outer++){
      let lo=12,hi=800;
      for(let n=0;n<34;n++){
        const mid=(lo+hi)/2,b=bounds(mid);
        if(b.max-b.min>bottom-top||b.maxX-b.minX>(kind==='geometry'?.48:.62))lo=mid;else hi=mid;
      }
      d=hi*1.024;
      const b=bounds(d),error=(b.min+b.max)/2-(top+bottom)/2;
      if(Math.abs(error)<.0001)break;
      target[1]-=error*2*d*Math.tan(.88/2)/Math.max(.15,Math.cos(this.pitch));
    }
    // Final fit after the last centering step; leave a little breathing room.
    let lo=d,hi=Math.max(d,800);
    if(lo<hi)for(let n=0;n<28;n++){
      const mid=(lo+hi)/2,b=bounds(mid);
      if(b.max-b.min>bottom-top||b.maxX-b.minX>(kind==='geometry'?.48:.62))lo=mid;else hi=mid;
    }
    d=Math.max(d,lo);
    this.targetGoal=target;this.cameraGoal=d;
    return true;
  }
  select(id,focus=true){
    const tower=this.towers.find(x=>x.org.id===id&&this.isVisible(x));
    this.selected=tower||null;this.selectedPoint=null;
    if(tower){if(focus){this.focusMode='tower';this.frameObject(tower,'tower');}}
    else this.focusMode='city';
    return tower?.org||null;
  }
  focusGeometry(tier='reviewed',tower=this.selected){
    if(!tower)return false;
    const available=tower.org.synthetic||this.realPointCoords(tower,tier).length>0;
    if(!available)return false;
    this.selected=tower;this.selectedPoint=null;this.hoverVertex=null;this.focusMode='geometry';this.geometryTier=tier;
    this.frameObject(tower,'geometry',tier);this.onGeometry?.(tower.org,tier);return true;
  }
  viewGeometryAxis(view){
    if(!this.selected||this.focusMode!=='geometry')return false;
    const axes={x:[Math.PI/2,.015],y:[this.yaw,1.54],z:[0,.015],xy:[0,.015],xz:[this.yaw,1.54],yz:[Math.PI/2,.015]};
    if(view==='free'){this.yaw=.67;this.pitch=.53;}
    else if(axes[view]){[this.yaw,this.pitch]=axes[view];}
    else return false;
    this.frameObject(this.selected,'geometry',this.geometryTier);return true;
  }
  geometryInfo(t=this.selected,tier=this.geometryTier){
    if(!t)return null;
    const p=tier==='provisional'?t.org.provisional_projection:tier==='reported'?t.org.observed_projection:t.org.projection;
    const data=t.org.synthetic?null:this.realPolyData(t,tier);
    return {name:t.org.name,tier,pointCount:data?.coords.length||(t.org.synthetic?6:0),
      faceCount:data?.faces.length||0,axis:{...this.axis},synthetic:!!t.org.synthetic,
      status:p?.status||'UNREVIEWED / NO ASSESSMENT',variance:p?.explained_variance_ratio||[]};
  }
  focusPoint(id){this.selectedPoint=id}
  setGeometryOpacity(percent){this.geometryOpacity=clamp(Number(percent)/100,.08,.8)}
  setTrackpadScroll(mode){if(['pan','zoom'].includes(mode))this.trackpadScroll=mode}
  setNavigationFeel(mode){
    const choices={precise:.70,balanced:1,responsive:1.3};
    if(Object.prototype.hasOwnProperty.call(choices,mode)){
      this.navigationFeel=mode;this.gestureScale=choices[mode];
    }
  }
  // Keep a focused polyhedron from filling and clipping the entire viewport.
  minimumZoom(){
    if(this.focusMode!=='geometry'||!this.selected)return 13;
    const points=this.framingPoints(this.selected,'geometry',this.geometryTier);
    if(!points.length)return 24;
    const center=centroid(points),r=Math.max(1,...points.map(p=>Math.hypot(...sub(p,center))));
    return Math.max(24,r*1.30/Math.tan(.88/2));
  }
  dimAmount(t){
    if(t===this.selected)return 0;
    const phase=clamp(((t.dimProgress||0)-rand(t.org.id,24)*.13)/.87,0,1);
    return phase*phase*(3-2*phase);
  }
  // Procedural dimming derives from stable organization IDs, not random
  // numbers generated each frame. Motion-reduced mode applies a static fade.
  dimStyle(t){const f=this.dimAmount(t);return {progress:f,seed:rand(t.org.id,22),variant:Math.floor(rand(t.org.id,23)*3)};}
  findHoverVertex(x,y){
    if(this.focusMode!=='geometry'||!this.selected)return null;
    let best=null,distance=19;
    for(const p of this.realPointCoords(this.selected,this.geometryTier)){
      const xy=this.project(p.world);if(!xy||xy.z<0||xy.z>1)continue;
      const d=Math.hypot(x-xy.x,y-xy.y);
      if(d<distance){best={...p,tier:this.geometryTier};distance=d;}
    }
    return best;
  }
  panByScreen(dx,dy){
    const units=2*Math.max(13,this.cameraGoal)*Math.tan(.88/2)/Math.max(180,this.height||this.canvas.clientHeight||600);
    const right=[Math.cos(this.yaw),0,-Math.sin(this.yaw)];
    const up=[-Math.sin(this.yaw)*Math.sin(this.pitch),Math.cos(this.pitch),-Math.cos(this.yaw)*Math.sin(this.pitch)];
    this.targetGoal=this.targetGoal.map((v,i)=>v-right[i]*dx*units+up[i]*dy*units);
  }
  facadeQuad(t,index){
    const x=t.x,z=t.z,y=t.y+1.1,h=t.h-2,w=t.w/2-.13,d=t.d/2-.13;
    const faces=[[[x-w,y,z+d],[x+w,y,z+d],[x+w,y+h,z+d],[x-w,y+h,z+d]],
      [[x+w,y,z+d],[x+w,y,z-d],[x+w,y+h,z-d],[x+w,y+h,z+d]],
      [[x+w,y,z-d],[x-w,y,z-d],[x-w,y+h,z-d],[x+w,y+h,z-d]],
      [[x-w,y,z-d],[x-w,y,z+d],[x-w,y+h,z+d],[x-w,y+h,z-d]]];
    return faces[index].map(p=>this.project(p)).filter(Boolean);
  }
  facadeAt(t,x,y){
    const {origin,direction}=this.screenRay(x,y),mins=[t.x-t.w/2,t.y,t.z-t.d/2],maxs=[t.x+t.w/2,t.y+t.h,t.z+t.d/2];
    let near=-Infinity,far=Infinity,face=0;
    for(let a=0;a<3;a++){
      if(Math.abs(direction[a])<1e-8){if(origin[a]<mins[a]||origin[a]>maxs[a])return null;continue}
      const d1=(mins[a]-origin[a])/direction[a],d2=(maxs[a]-origin[a])/direction[a];
      const entry=Math.min(d1,d2),exit=Math.max(d1,d2);
      if(entry>near){near=entry;face=a===0?(d1<d2?3:1):a===2?(d1<d2?2:0):0;}
      far=Math.min(far,exit);
    }
    return far>=Math.max(0,near)?face:null;
  }
  enhanceAt(point){
    const previous=this.lastPicked;
    const remembered=previous&&performance.now()-previous.at<550&&
      Math.hypot(previous.x-point[0],previous.y-point[1])<35&&this.isVisible(previous.t)?previous:null;
    const poly=remembered?.kind==='poly'?remembered:this.polyhedronAt(...point);
    if(poly){this.select(poly.t.org.id,false);this.focusGeometry(poly.tier,poly.t);this.onPick(poly.t.org,null);this.onGeometryAnalyze?.(poly.t.org,this.geometryInfo(poly.t,poly.tier));this.lastEnhanceAt=performance.now();return true}
    const tower=remembered?.kind==='tower'?remembered.t:this.towerAt(...point);if(!tower)return false;
    const face=remembered?.kind==='tower'?remembered.face:this.facadeAt(tower,...point)??0,
      quad=remembered?.kind==='tower'?remembered.quad:this.facadeQuad(tower,face);
    this.select(tower.org.id,true);this.onPick(tower.org,null);
    this.onInspect?.(tower.org,{face,quad});this.lastEnhanceAt=performance.now();return true;
  }
  // Camera-space basis for cursor-anchored gestures. WebGL uses a .88 radian
  // vertical field of view and may shift the selected building via an
  // asymmetric horizontal projection; the ray must account for both.
  cameraBasis(){
    const s=Math.sin(this.yaw),c=Math.cos(this.yaw),sp=Math.sin(this.pitch),cp=Math.cos(this.pitch);
    return {forward:[-s*cp,-sp,-c*cp],right:[c,0,-s],up:[-s*sp,cp,-c*sp]};
  }
  screenRay(x,y,target=this.target,distance=this.distance){
    const rect=this.canvas.getBoundingClientRect(),width=this.width||rect.width||1,height=this.height||rect.height||1;
    const basis=this.cameraBasis(),t=Math.tan(.88/2),offset=this.selected?this.focusOffsetNdc:0;
    const nx=2*x/width-1-offset,ny=1-2*y/height;
    const direction=norm(basis.forward.map((v,i)=>v+basis.right[i]*nx*t*width/height+basis.up[i]*ny*t));
    return {origin:target.map((v,i)=>v-basis.forward[i]*distance),direction,basis};
  }
  // Prefer the actual building façade beneath the fingers; otherwise use
  // the ground plane, falling back to the camera's focal plane for sky pixels.
  // This is a navigational anchor, not an inferred company geolocation.
  worldAnchorAt(x,y,target=this.target,distance=this.distance){
    const {origin,direction,basis}=this.screenRay(x,y,target,distance);
    // Floating geometry is not on the ground. Use the camera-facing plane
    // through its centroid while interacting over the hull; otherwise a drag
    // near the gem could project to distant terrain and wildly over-pan.
    if(this.focusMode==='geometry'&&this.selected){
      const points=this.framingPoints(this.selected,'geometry',this.geometryTier);
      const pixels=points.map(p=>this.project(p)).filter(Boolean);
      if(pixels.length){
        const xmin=Math.min(...pixels.map(p=>p.x))-20,xmax=Math.max(...pixels.map(p=>p.x))+20;
        const ymin=Math.min(...pixels.map(p=>p.y))-20,ymax=Math.max(...pixels.map(p=>p.y))+20;
        if(x>=xmin&&x<=xmax&&y>=ymin&&y<=ymax){
          const center=centroid(points),along=dot(direction,basis.forward);
          const reach=along>1e-6?dot(sub(center,origin),basis.forward)/along:0;
          if(reach>0)return origin.map((v,i)=>v+direction[i]*reach);
        }
      }
    }
    let nearest=Infinity;
    for(const tower of this.towers){
      if(!this.isVisible(tower))continue;
      const mins=[tower.x-tower.w/2,tower.y,tower.z-tower.d/2];
      const maxs=[tower.x+tower.w/2,tower.y+tower.h,tower.z+tower.d/2];
      let low=-Infinity,high=Infinity;
      for(let i=0;i<3;i++){
        if(Math.abs(direction[i])<1e-8){if(origin[i]<mins[i]||origin[i]>maxs[i]){high=-Infinity;break}continue}
        const a=(mins[i]-origin[i])/direction[i],b=(maxs[i]-origin[i])/direction[i];
        low=Math.max(low,Math.min(a,b));high=Math.min(high,Math.max(a,b));
      }
      if(high>=Math.max(low,0)&&high>0){const depth=low>0?low:high;if(depth<nearest)nearest=depth}
    }
    if(Number.isFinite(nearest))return origin.map((v,i)=>v+direction[i]*nearest);
    if(direction[1]<-1e-5){const d=-origin[1]/direction[1];if(d>0&&d<Math.max(900,distance*4))return origin.map((v,i)=>v+direction[i]*d)}
    const denom=dot(direction,basis.forward),d=denom>1e-5?dot(sub(target,origin),basis.forward)/denom:distance;
    return origin.map((v,i)=>v+direction[i]*Math.max(1,d));
  }
  // Preserve the world anchor's projection at the moving fingers' midpoint.
  // Translating in the camera's right/up plane keeps the anchor at the chosen
  // screen position even as the pinch changes the camera distance.
  reframeAnchor(anchor,x,y,distance){
    const rect=this.canvas.getBoundingClientRect(),width=this.width||rect.width||1,height=this.height||rect.height||1;
    const {forward,right,up}=this.cameraBasis(),rel=sub(anchor,this.targetGoal),t=Math.tan(.88/2);
    const offset=this.selected?this.focusOffsetNdc:0,nx=2*x/width-1-offset,ny=1-2*y/height;
    const depth=distance+dot(rel,forward);
    if(!(depth>0.1))return;
    const dx=dot(rel,right)-nx*depth*t*width/height,dy=dot(rel,up)-ny*depth*t;
    this.targetGoal=this.targetGoal.map((v,i)=>v+right[i]*dx+up[i]*dy);
    this.cameraGoal=distance;
  }
  setupInput(){
    const c=this.canvas,xy=e=>[e.clientX-c.getBoundingClientRect().left,e.clientY-c.getBoundingClientRect().top];
    const touchPair=()=>{const p=[...this.pointers.values()].slice(0,2);if(p.length!==2)return null;const r=c.getBoundingClientRect();
      return {x:(p[0].x+p[1].x)/2-r.left,y:(p[0].y+p[1].y)/2-r.top,distance:Math.hypot(p[1].x-p[0].x,p[1].y-p[0].y),angle:Math.atan2(p[1].y-p[0].y,p[1].x-p[0].x)};
    };
    const end=e=>{
      this.pointers.delete(e.pointerId);
      if(this.touchGesture){this.touchGesture=null;this.drag=null;return}
      if(!this.drag||this.drag.id!==e.pointerId)return;
      const start=this.drag;this.drag=null;if(e.type==='pointercancel')return;
      if(Math.hypot(e.clientX-start.initX,e.clientY-start.initY)>=9||start.moved){if(start.pan)this.suppressContextUntil=performance.now()+350;return;}
      if(start.button===2){
        this.suppressContextUntil=performance.now()+500;
        const tower=this.towerAt(...xy(e));
        if(tower){this.select(tower.org.id,true);this.onPick(tower.org,null)}
        this.onContext?.(tower?.org||null,e.clientX,e.clientY);return;
      }
      if(e.pointerType==='touch'){
        const now=performance.now(),p=xy(e),prior=this.lastTouchTap;
        if(prior&&now-prior.time<360&&Math.hypot(p[0]-prior.x,p[1]-prior.y)<30){this.lastTouchTap=null;if(!this.enhanceAt(p)){this.resetCamera();this.onClear?.()}}
        else{this.lastTouchTap={time:now,x:p[0],y:p[1]};this.pick(...p)}
      }else if(e.button===0||e.pointerType==='pen')this.pick(...xy(e));
    };
    c.addEventListener('pointerdown',e=>{
      if(e.button===2)e.preventDefault?.();
      if(e.pointerType==='touch')e.preventDefault();
      c.setPointerCapture?.(e.pointerId);this.pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});c.focus();
      if(this.pointers.size===2){
        const pair=touchPair();
        // Start from the actually displayed camera, not an unfinished focus
        // animation. The gesture then tracks the fingers without spring lag.
        this.targetGoal=this.target.slice();this.cameraGoal=this.distance;
        this.touchGesture={...pair,virtualX:pair.x,virtualY:pair.y,anchor:this.worldAnchorAt(pair.x, pair.y)};
        this.drag=null;this.lastTouchTap=null;return;
      }
      if(this.pointers.size>2){this.touchGesture=null;this.drag=null;return}
      if(this.pointers.size===1){
        const point=xy(e);
        const pan=e.button===1||e.button===2||e.shiftKey;
        if(pan){this.targetGoal=this.target.slice();this.cameraGoal=this.distance;}
        this.drag={id:e.pointerId,initX:e.clientX,initY:e.clientY,moved:false,button:e.button,pan,
          panAnchor:pan?this.worldAnchorAt(...point):null,panStart:point,
          orbitPoly:pan?null:this.polyhedronAt(...point),
          orbitTower:pan?null:(this.polyhedronAt(...point)?.t||this.towerAt(...point)||this.selected),pivotSet:false};
      }
    });
    c.addEventListener('pointermove',e=>{
      if(!this.pointers.has(e.pointerId)){if(e.pointerType==='mouse'){this.hover=this.towerAt(...xy(e));this.hoverVertex=this.findHoverVertex(...xy(e));}return}
      const last=this.pointers.get(e.pointerId);this.pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});
      if(e.pointerType==='touch')e.preventDefault();
      if(this.pointers.size>=2){
        const next=this.pointers.size===2?touchPair():null,before=this.touchGesture;
        if(next&&before){
          // Two fingers translate/zoom only; twist is intentionally ignored.
          // Dampening is applied to the *virtual* midpoint, maintaining a
          // stable world anchor while avoiding oversensitive physical moves.
          const virtualX=before.virtualX+(next.x-before.x)*.52*this.gestureScale;
          const virtualY=before.virtualY+(next.y-before.y)*.52*this.gestureScale;
          const distance=(before.distance>10&&next.distance>10)?
            clamp(this.cameraGoal*Math.pow(before.distance/next.distance,.62*this.gestureScale),this.minimumZoom(),320):this.cameraGoal;
          this.reframeAnchor(before.anchor,virtualX,virtualY,distance);
          // Direct manipulation: the scene should follow fingertips rather
          // than chase them via the usual camera easing animation.
          this.target=this.targetGoal.slice();this.distance=this.cameraGoal;
          this.touchGesture={...next,virtualX,virtualY,anchor:before.anchor};
        }
        this.hover=null;return;
      }
      if(!this.drag||this.drag.id!==e.pointerId)return;
      const dx=e.clientX-last.x,dy=e.clientY-last.y;
      if(Math.hypot(e.clientX-this.drag.initX,e.clientY-this.drag.initY)>7)this.drag.moved=true;
      if(this.drag.pan||e.shiftKey){
        if(!this.drag.panAnchor){
          const previous=xy(e).map((v,i)=>v-(i?dy:dx));
          this.targetGoal=this.target.slice();this.cameraGoal=this.distance;
          this.drag.panAnchor=this.worldAnchorAt(...previous);
        }
        const here=xy(e),start=this.drag.panStart;
        // Mouse pan and two-finger pan use the same restrained gain.
        const virtual=[start[0]+(here[0]-start[0])*.70*this.gestureScale,start[1]+(here[1]-start[1])*.70*this.gestureScale];
        this.reframeAnchor(this.drag.panAnchor,...virtual,this.cameraGoal);
        this.target=this.targetGoal.slice();this.distance=this.cameraGoal;
      }else{
        if(this.drag.moved&&!this.drag.pivotSet){
          const tower=this.drag.orbitTower;
          if(this.drag.orbitPoly&&tower&&(this.focusMode!=='geometry'||this.selected!==tower||this.geometryTier!==this.drag.orbitPoly.tier)){this.focusGeometry(this.drag.orbitPoly.tier,tower);this.onPick(tower.org,null)}
          if(tower)this.targetGoal=this.focusMode==='geometry'&&tower===this.selected?centroid(this.framingPoints(tower,'geometry',this.geometryTier)):[tower.x,tower.y+tower.h*.52,tower.z];
          this.drag.pivotSet=true;
        }
        // Limit sudden cursor jumps, and carry a small remainder into the
        // animation loop for a lighter, less mechanical mouse feel.
        const gain=(e.pointerType==='touch'?.0035:.0030)*this.gestureScale;
        const dyGain=(e.pointerType==='touch'?.0032:.00275)*this.gestureScale;
        const y=clamp(dy,-55,55)*dyGain,x=clamp(dx,-55,55)*gain;
        this.yaw-=x*.82;this.pitch=clamp(this.pitch+y*.82,.1,1.43);
        this.orbitCarry.yaw-=x*.18;this.orbitCarry.pitch+=y*.18;
      }
      this.hover=null;this.hoverVertex=null;
    });
    c.addEventListener('pointerleave',()=>{this.hover=null;this.hoverVertex=null});
    c.addEventListener('pointercancel',end);c.addEventListener('pointerup',end);
    c.addEventListener('dblclick',e=>{e.preventDefault();if(this.lastEnhanceAt&&performance.now()-this.lastEnhanceAt<360)return;if(!this.enhanceAt(xy(e))){this.resetCamera();this.onClear?.()}});
    c.addEventListener('contextmenu',e=>{
      e.preventDefault();if(this.drag?.button===2||performance.now()<this.suppressContextUntil)return;const tower=this.towerAt(...xy(e));
      if(tower){this.select(tower.org.id,true);this.onPick(tower.org,null)}
      this.onContext?.(tower?.org||null,e.clientX,e.clientY);
    });
    c.addEventListener('wheel',e=>{
      e.preventDefault();const factor=e.deltaMode===1?16:e.deltaMode===2?this.height:1,dx=e.deltaX*factor,dy=e.deltaY*factor;
      if(e.altKey){this.yaw-=dx*.0018;this.pitch=clamp(this.pitch+dy*.0018,.1,1.43)}
      else if(e.shiftKey||(!e.ctrlKey&&this.trackpadScroll==='pan'))this.panByScreen(dx*.62*this.gestureScale,dy*.62*this.gestureScale);
      else{
        const rect=c.getBoundingClientRect(),x=Number.isFinite(e.clientX)?e.clientX-rect.left:rect.width/2;
        const y=Number.isFinite(e.clientY)?e.clientY-rect.top:rect.height/2;
        const anchor=this.worldAnchorAt(x,y,this.targetGoal,this.cameraGoal);
        this.reframeAnchor(anchor,x,y,clamp(this.cameraGoal*Math.exp(clamp(dy,-220,220)*(e.ctrlKey?.00075:.00065)*this.gestureScale),this.minimumZoom(),320));
      }
    },{passive:false});
    c.tabIndex=0;c.addEventListener('keydown',e=>{
      const forward=[-Math.sin(this.yaw),0,-Math.cos(this.yaw)],right=[Math.cos(this.yaw),0,-Math.sin(this.yaw)];let dx=0,dz=0;
      if(e.key.toLowerCase()==='w'||e.key==='ArrowUp'){dx=forward[0];dz=forward[2]}
      if(e.key.toLowerCase()==='s'||e.key==='ArrowDown'){dx=-forward[0];dz=-forward[2]}
      if(e.key.toLowerCase()==='a'||e.key==='ArrowLeft'){dx=-right[0];dz=-right[2]}
      if(e.key.toLowerCase()==='d'||e.key==='ArrowRight'){dx=right[0];dz=right[2]}
      if(dx||dz){this.targetGoal[0]+=dx*5;this.targetGoal[2]+=dz*5;e.preventDefault()}
      if(e.key==='+'||e.key==='='){this.cameraGoal=clamp(this.cameraGoal*.88,this.minimumZoom(),320);e.preventDefault()}
      if(e.key==='-'||e.key==='_'){this.cameraGoal=clamp(this.cameraGoal*1.14,13,320);e.preventDefault()}
    });
  }
  polyhedronAt(x,y){
    const hits=[];
    for(const t of this.towers){
      if(!this.isVisible(t))continue;
      const tiers=t.org.synthetic?['synthetic']:['reviewed','provisional','reported'];
      for(const tier of tiers){
        if(tier==='reviewed'&&!this.options.showDeclared||tier==='provisional'&&!this.options.showProvisional||tier==='reported'&&!this.options.showObserved)continue;
        const points=tier==='synthetic'?[
          [t.x-5,t.y+t.h+10,t.z],[t.x+5,t.y+t.h+10,t.z],
          [t.x,t.y+t.h+5,t.z],[t.x,t.y+t.h+16,t.z],
          [t.x,t.y+t.h+10,t.z-5],[t.x,t.y+t.h+10,t.z+5]
        ]:this.realPointCoords(t,tier).map(p=>p.world);
        if(points.length<2)continue;
        const px=points.map(p=>this.project(p)).filter(p=>p&&p.z>=0&&p.z<=1);
        if(px.length<2)continue;
        const l=Math.min(...px.map(p=>p.x))-11,r=Math.max(...px.map(p=>p.x))+11,
          top=Math.min(...px.map(p=>p.y))-11,bottom=Math.max(...px.map(p=>p.y))+11;
        if(x>=l&&x<=r&&y>=top&&y<=bottom){
          const middle=centroid(points),p=this.project(middle);
          hits.push({t,tier,depth:p?.w||Infinity,distance:Math.hypot(x-(l+r)/2,y-(top+bottom)/2)});
        }
      }
    }
    hits.sort((a,b)=>a.depth-b.depth||a.distance-b.distance);
    return hits[0]||null;
  }
  towerAt(x,y){
    const hits=[];
    for(const t of this.towers){
      if(!this.isVisible(t))continue;
      const {w,d,h}=t,corners=[];
      for(const dx of [-w/2,w/2])for(const dz of [-d/2,d/2])for(const dy of [0,h]){
        const p=this.project([t.x+dx,t.y+dy,t.z+dz]);if(p&&p.w>0)corners.push(p);
      }
      if(corners.length!==8)continue;
      const center=this.project([t.x,t.y+h*.5,t.z]);if(!center||center.z>=1||center.z<0)continue;
      const left=Math.min(...corners.map(p=>p.x)),right=Math.max(...corners.map(p=>p.x));
      const top=Math.min(...corners.map(p=>p.y)),bottom=Math.max(...corners.map(p=>p.y));
      if(x>=left-4&&x<=right+4&&y>=top-4&&y<=bottom+4)hits.push({t,depth:center.w});
    }
    hits.sort((a,b)=>a.depth-b.depth);
    return hits[0]?.t||null;
  }
  project(p){const v=this.vp,x=v[0]*p[0]+v[4]*p[1]+v[8]*p[2]+v[12],y=v[1]*p[0]+v[5]*p[1]+v[9]*p[2]+v[13],z=v[2]*p[0]+v[6]*p[1]+v[10]*p[2]+v[14],w=v[3]*p[0]+v[7]*p[1]+v[11]*p[2]+v[15];return w<=0?null:{x:(x/w*.5+.5)*this.width,y:(-.5*y/w+.5)*this.height,z:z/w,w}}
  realPointCoords(t,tier='reviewed'){const projection=tier==='provisional'?t.org.provisional_projection:tier==='reported'?t.org.observed_projection:t.org.projection;if(!projection?.points?.length)return [];const points=projection.points;
    const value=(p,axis)=>axis.startsWith('domain:')?((p.domain===axis.slice(7))?1:0):p.coords[Number(axis.slice(4))||0];
    const axes=['x','y','z'].map(k=>points.map(p=>value(p,this.axis[k]))),minima=axes.map(a=>Math.min(...a)),maxima=axes.map(a=>Math.max(...a));
    const spans=maxima.map((v,i)=>v-minima[i]),largest=Math.max(...spans,1e-6),displayRadius=8.2;
    return points.map((p,i)=>{
      const values=axes.map((a,j)=>{const span=Math.max(spans[j],largest*.14,1e-6);return (a[i]-(maxima[j]+minima[j])/2)/span*displayRadius});
      return {id:p.id,domain:p.domain,world:[t.x+values[0]+(tier==='provisional'?2.4:tier==='reported'?-4:0),t.y+t.h+11+values[2]+(tier==='provisional'?3.5:tier==='reported'?6:0),t.z+values[1]+(tier==='provisional'?1.6:tier==='reported'?-2:0)],local:[values[0],values[2],values[1]]}
    })
  }
  realPolyData(t,tier='reviewed'){
    const key=`${tier}|${t.org.id}|${this.axis.x}|${this.axis.y}|${this.axis.z}`;
    const cached=this.geometryCache.get(key);
    if(cached){
      // Face topology and edges remain constant, but the tower can animate
      // upward or slide while the geometry's world coordinates must follow it.
      const delta=[t.x-cached.origin[0],t.y+t.h-cached.origin[1],t.z-cached.origin[2]];
      return {...cached,coords:cached.coords.map(p=>({...p,world:p.world.map((v,i)=>v+delta[i])}))};
    }
    const coords=this.realPointCoords(t,tier);
    if(!coords.length){this.geometryCache.set(key,null);return null}
    const locals=coords.map(p=>p.local),faces=hullFaces(locals),c=centroid(locals);
    const mins=[0,1,2].map(i=>Math.min(...locals.map(p=>p[i]))),maxs=[0,1,2].map(i=>Math.max(...locals.map(p=>p[i])));
    const bounds={mins,maxs,center:c};
    const faceEdges=new Set();
    for(const [a,b,cx] of faces){for(const [u,v] of [[a,b],[b,cx],[cx,a]])faceEdges.add(edgeKey(u,v))}
    const out={coords,faces,bounds,faceEdges:[...faceEdges].map(k=>k.split(':').map(Number)),origin:[t.x,t.y+t.h,t.z]};
    this.geometryCache.set(key,out);return out;
  }
  pick(x,y){
    // Preserve the first façade hit through the browser's double-click
    // interval. The first click starts a camera animation, so the second hit
    // might otherwise land on another building or empty sky.
    const prior=this.lastPicked;
    if(prior&&performance.now()-prior.at<480&&Math.hypot(prior.x-x,prior.y-y)<35)return;
    if(this.selected&&this.isVisible(this.selected)&&this.mode==='real'){
      const points=[...this.realPointCoords(this.selected),...this.realPointCoords(this.selected,'provisional'),...this.realPointCoords(this.selected,'reported')].map(point=>({point,pixel:this.project(point.world)}))
        .filter(entry=>entry.pixel&&Math.hypot(entry.pixel.x-x,entry.pixel.y-y)<12)
        .sort((a,b)=>Math.hypot(a.pixel.x-x,a.pixel.y-y)-Math.hypot(b.pixel.x-x,b.pixel.y-y));
      if(points.length){this.selectedPoint=points[0].point.id;this.onPick(this.selected.org,this.selectedPoint);return}
    }
    const poly=this.polyhedronAt(x,y);
    if(poly){this.lastPicked={...poly,kind:'poly',x,y,at:performance.now()};this.focusGeometry(poly.tier,poly.t);this.onPick(poly.t.org,null);return}
    const tower=this.towerAt(x,y);
    if(tower){const face=this.facadeAt(tower,x,y)??0;
      this.lastPicked={kind:'tower',t:tower,face,quad:this.facadeQuad(tower,face),x,y,at:performance.now()};
      this.select(tower.org.id,true);this.onPick(tower.org,null)}
    else {this.lastPicked=null;this.selected=null;this.selectedPoint=null;this.focusMode='city';this.onClear?.()}
  }
  upload(prog,data,mode,alpha=1,dim=null){const gl=this.gl;if(!data.length)return;gl.useProgram(prog.p);gl.bindBuffer(gl.ARRAY_BUFFER,prog.buf);for(let i=0;i<4;i++)gl.disableVertexAttribArray(i);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(data),gl.DYNAMIC_DRAW);const stride=8*4;gl.enableVertexAttribArray(prog.loc.aPos);gl.vertexAttribPointer(prog.loc.aPos,3,gl.FLOAT,false,stride,0);gl.enableVertexAttribArray(prog.loc.aColor);gl.vertexAttribPointer(prog.loc.aColor,3,gl.FLOAT,false,stride,3*4);gl.enableVertexAttribArray(prog.loc.aUV);gl.vertexAttribPointer(prog.loc.aUV,2,gl.FLOAT,false,stride,6*4);gl.uniformMatrix4fv(prog.vp,false,this.vp);if(prog.time)gl.uniform1f(prog.time,this.time);if(prog.alpha)gl.uniform1f(prog.alpha,alpha);if(prog.dim)gl.uniform1f(prog.dim,dim?.progress||0);if(prog.dimSeed)gl.uniform1f(prog.dimSeed,dim?.seed||0);if(prog.dimVariant)gl.uniform1f(prog.dimVariant,dim?.variant||0);gl.drawArrays(mode,0,data.length/8)}
  facadeData(t){
    const raw=t.org.facades;
    if(Array.isArray(raw)&&raw.length===4)return raw.map(list=>Array.isArray(list)?list.map(String).slice(0,8):[]);
    return [
      ['NO SOURCE-LINKED PRINCIPLES'],['NO PUBLISHED INTENTIONS'],
      ['NO INDEPENDENT OBSERVATIONS'],['UNASSESSED / NO BEHAVIORAL FINDING'],
    ];
  }
  buildFacadeTexture(org,faceIndex,phrases){
    const gl=this.gl,canvas=document.createElement('canvas');canvas.width=256;canvas.height=512;
    const ctx=canvas.getContext('2d'),colors=['#53e8da','#79baff','#edb67b','#ba98f1'],color=colors[faceIndex];
    ctx.clearRect(0,0,256,512);ctx.fillStyle='rgba(3,19,28,.82)';ctx.fillRect(0,0,256,512);
    ctx.fillStyle=color;ctx.fillRect(0,0,4,512);ctx.fillRect(252,0,4,512);
    ctx.strokeStyle='rgba(84,175,190,.16)';ctx.lineWidth=1;
    for(let y=0;y<512;y+=25){ctx.beginPath();ctx.moveTo(6,y+.5);ctx.lineTo(251,y+.5);ctx.stroke()}
    ctx.save();ctx.beginPath();ctx.rect(12,8,232,494);ctx.clip();
    const titles=['01 / PRINCIPLES','02 / INTENTIONS','03 / OBSERVATIONS','04 / ASSESSMENTS'];
    ctx.fillStyle='rgba(6,36,48,.96)';ctx.fillRect(6,6,244,49);
    ctx.fillStyle=color;ctx.font='bold 19px monospace';ctx.fillText(titles[faceIndex],14,36,225);
    ctx.font='16px monospace';let y=81;
    const text=(phrases.length?phrases:['NO DATA AVAILABLE']).slice(0,8);
    for(const [i,phrase] of text.entries()){
      if(y>477)break;
      ctx.fillStyle='rgba(129,179,190,.65)';ctx.font='bold 12px monospace';ctx.fillText(String(i+1).padStart(2,'0')+' /',15,y);
      y+=18;ctx.fillStyle=color;ctx.font='16px monospace';
      for(const str of facadeLines(ctx,String(phrase).toUpperCase(),224,5)){
        if(y>490)break;ctx.fillText(str,15,y,224);y+=21;
      }
      y+=18;
    }
    ctx.restore();
    const texture=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,texture);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,canvas);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
    return texture;
  }
  texturesFor(t){
    const facades=this.facadeData(t),signature=JSON.stringify(facades),key=t.org.id;
    const old=this.facadeCache.get(key);
    if(old&&old.signature===signature){old.used=this.time;return old.textures}
    if(old){for(const texture of old.textures)this.gl.deleteTexture?.(texture);this.facadeCache.delete(key)}
    const textures=facades.map((lines,k)=>this.buildFacadeTexture(t.org,k,lines));
    this.facadeCache.set(key,{signature,textures,used:this.time});
    return textures;
  }
  drawTextureFace(t,index,texture){
    const w=t.w,d=t.d,x=t.x,z=t.z,y=t.y,h=t.h,eps=.047,low=y+1.1,top=y+h-.9;
    if(top<=low)return;
    const inset=.13;
    let quad;
    if(index===0)quad=[[x-w/2+inset,low,z+d/2+eps],[x+w/2-inset,low,z+d/2+eps],[x+w/2-inset,top,z+d/2+eps],[x-w/2+inset,top,z+d/2+eps]];
    if(index===1)quad=[[x+w/2+eps,low,z+d/2-inset],[x+w/2+eps,low,z-d/2+inset],[x+w/2+eps,top,z-d/2+inset],[x+w/2+eps,top,z+d/2-inset]];
    if(index===2)quad=[[x+w/2-inset,low,z-d/2-eps],[x-w/2+inset,low,z-d/2-eps],[x-w/2+inset,top,z-d/2-eps],[x+w/2-inset,top,z-d/2-eps]];
    if(index===3)quad=[[x-w/2-eps,low,z-d/2+inset],[x-w/2-eps,low,z+d/2-inset],[x-w/2-eps,top,z+d/2-inset],[x-w/2-eps,top,z-d/2+inset]];
    const vertices=[];texturedQuad(vertices,...quad);const gl=this.gl,p=this.textureShader;
    gl.useProgram(p.p);gl.bindBuffer(gl.ARRAY_BUFFER,p.buf);
    for(let i=0;i<4;i++)gl.disableVertexAttribArray(i);
    gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(vertices),gl.DYNAMIC_DRAW);
    gl.enableVertexAttribArray(p.loc.aPos);gl.vertexAttribPointer(p.loc.aPos,3,gl.FLOAT,false,5*4,0);
    gl.enableVertexAttribArray(p.loc.aUV);gl.vertexAttribPointer(p.loc.aUV,2,gl.FLOAT,false,5*4,3*4);
    gl.uniformMatrix4fv(p.vp,false,this.vp);
    gl.uniform1f(p.scroll,(this.time*.017*(1+index*.1)+rand(t.org.id,index)*.12)%1);if(p.alpha)gl.uniform1f(p.alpha,1-.78*this.dimAmount(t));
    gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,texture);gl.uniform1i(p.tex,0);
    gl.drawArrays(gl.TRIANGLES,0,6);
  }
  drawFacades(){
    if(!this.options.showFacades)return;
    const candidates=[];
    for(const t of this.towers){
      if(!this.isVisible(t))continue;
      const top=this.project([t.x,t.y+t.h,t.z]),bottom=this.project([t.x,t.y,t.z]);
      if(!top||!bottom||top.z>1||bottom.z<0)continue;
      if(top.x<-90||top.x>this.width+90||top.y>this.height+90||bottom.y<-90)continue;
      const height=Math.abs(bottom.y-top.y);
      if(height<48&&t!==this.selected&&t!==this.hover)continue;
      candidates.push({t,importance:t===this.selected?1e6:t===this.hover?9e5:height});
    }
    candidates.sort((a,b)=>b.importance-a.importance);
    const current=candidates.slice(0,MAX_TEXTURED_TOWERS);
    for(const {t} of current){const textures=this.texturesFor(t);for(let i=0;i<4;i++)this.drawTextureFace(t,i,textures[i])}
    // Bounded texture memory for large shared archives and changing vantage points.
    const kept=new Set(current.map(x=>x.t.org.id));
    for(const [id,item] of this.facadeCache){if(!kept.has(id)){for(const tex of item.textures)this.gl.deleteTexture?.(tex);this.facadeCache.delete(id)}}
  }
  frame(now){const dt=Math.min(.075,(now-this.last)/1000);this.last=now;if(this.motion)this.time+=dt;this.resize();
    const carryFactor=Math.min(1,dt*10);
    this.yaw+=this.orbitCarry.yaw*carryFactor;
    this.pitch=clamp(this.pitch+this.orbitCarry.pitch*carryFactor,.1,1.43);
    this.orbitCarry.yaw*=1-carryFactor;this.orbitCarry.pitch*=1-carryFactor;
    for(const t of this.towers){
      const desired=this.selected&&t!==this.selected?1:0;
      if(!this.motion)t.dimProgress=desired;
      else t.dimProgress=clamp((t.dimProgress||0)+Math.sign(desired-(t.dimProgress||0))*dt*.98,0,1);
    }
this.distance+=(this.cameraGoal-this.distance)*Math.min(1,dt*4);this.target=this.target.map((v,i)=>v+(this.targetGoal[i]-v)*Math.min(1,dt*4));for(const t of this.towers){t.h+=(t.th-t.h)*Math.min(1,dt*1.45);t.x+=(t.tx-t.x)*Math.min(1,dt*2.1);t.z+=(t.tz-t.z)*Math.min(1,dt*2.1);t.y+=(t.ty-t.y)*Math.min(1,dt*2.1)}
    const eye=[this.target[0]+Math.sin(this.yaw)*this.distance*Math.cos(this.pitch),this.target[1]+Math.sin(this.pitch)*this.distance,this.target[2]+Math.cos(this.yaw)*this.distance*Math.cos(this.pitch)];
    const offset=this.selected?this.focusOffsetNdcGoal:0;
    this.focusOffsetNdc+=(offset-this.focusOffsetNdc)*Math.min(1,dt*6);
    const projection=perspective(.88,this.width/this.height,.1,1100);
    // Asymmetric frustum shifts the selected building into unobstructed screen space.
    // This changes the camera framing only; underlying organization positions are untouched.
    projection[8]=-this.focusOffsetNdc;
    this.vp=multiply(projection,lookAt(eye,this.target));
    this.render();requestAnimationFrame(this.boundFrame)}
  resize(){const r=this.canvas.getBoundingClientRect(),ratio=Math.min(2,devicePixelRatio||1),w=Math.max(1,Math.round(r.width*ratio)),h=Math.max(1,Math.round(r.height*ratio));if(this.canvas.width!==w||this.canvas.height!==h){this.canvas.width=w;this.canvas.height=h;this.gl.viewport(0,0,w,h)}if(this.labelLayer.width!==w||this.labelLayer.height!==h){this.labelLayer.width=w;this.labelLayer.height=h}this.width=r.width||1;this.height=r.height||1;this.ratio=ratio}
  render(){const gl=this.gl;gl.clearColor(.015,.043,.075,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);const walls=[],flat=[],hulls=[],lines=[];
    for(let x=-150;x<=150;x+=10)line(lines,[x,-.55,-150],[x,-.55,150],[.065,.17,.23]);for(let z=-150;z<=150;z+=10)line(lines,[-150,-.55,z],[150,-.55,z],[.065,.17,.23]);line(lines,[-150,-.6,0],[150,-.6,0],[.11,.32,.37]);line(lines,[0,-.6,-150],[0,-.6,150],[.11,.32,.37]);
    const gridLines=lines.splice(0),towerBatches=[];
    const {forward}=this.cameraBasis(),eye=this.target.map((v,i)=>v-forward[i]*this.distance);
    for(const t of this.towers){
      if(!this.isVisible(t))continue;
      const {x,z,y,h,w,d,org}=t,selected=this.selected===t,hovered=this.hover===t,construction=!org.synthetic&&this.mode==='real'&&org.stage==='requested'&&!(org.provisional_count>0);
      let col=['#35d5c9','#5a8ee4','#e9a655','#b38bdb'].map(rgba);
      if(!org.synthetic){col=construction?[[.10,.22,.26],[.10,.18,.24],[.12,.16,.20],[.10,.17,.22]]:[[.10,.34,.38],[.14,.25,.40],[.20,.27,.34],[.17,.24,.35]]}
      const p0=[x-w/2,y,z+d/2],p1=[x+w/2,y,z+d/2],p2=[x+w/2,y,z-d/2],p3=[x-w/2,y,z-d/2],t0=[x-w/2,y+h,z+d/2],t1=[x+w/2,y+h,z+d/2],t2=[x+w/2,y+h,z-d/2],t3=[x-w/2,y+h,z-d/2];
      addQuad(walls,p0,p1,t1,t0,col[0]);addQuad(walls,p1,p2,t2,t1,col[1]);addQuad(walls,p2,p3,t3,t2,col[2]);addQuad(walls,p3,p0,t0,t3,col[3]);addQuad(flat,t0,t1,t2,t3,selected?[.14,.53,.55]:construction?[.05,.12,.16]:[.08,.22,.29]);
      const edge=construction?[.34,.58,.64]:selected?[.38,1,.92]:[.18,.54,.64];
      for(const [a,b] of [[p0,t0],[p1,t1],[p2,t2],[p3,t3],[t0,t1],[t1,t2],[t2,t3],[t3,t0]])line(lines,a,b,edge);
      if(construction){
        for(let j=1;j<=4;j++){const yy=y+(h*j/4);line(lines,[x-w/2,yy,z+d/2],[x+w/2,yy,z+d/2],[.18,.44,.47]);line(lines,[x+w/2,yy,z+d/2],[x+w/2,yy,z-d/2],[.18,.44,.47]);line(lines,[x+w/2,yy,z-d/2],[x-w/2,yy,z-d/2],[.18,.44,.47]);line(lines,[x-w/2,yy,z-d/2],[x-w/2,yy,z+d/2],[.18,.44,.47]);}
        line(lines,p0,t1,[.24,.58,.63]);line(lines,p1,t0,[.24,.58,.63]);line(lines,p2,t3,[.24,.58,.63]);line(lines,p3,t2,[.24,.58,.63]);
      }
      if(selected){line(lines,[x-w*.75,y-1,z+d*.75],[x+w*.75,y-1,z+d*.75],[.32,.98,.87])}
      const center=[x,y+h+10,z],rr=4.2;
      if(org.synthetic){const sizes=Array.from({length:6},(_,i)=>.7+rand(org.id,i+11)*.6);const a=this.time*.2+(rand(org.id,18)*4);const vertices=[[rr*sizes[0],0,0],[-rr*sizes[1],0,0],[0,rr*sizes[2],0],[0,-rr*sizes[3],0],[0,0,rr*sizes[4]],[0,0,-rr*sizes[5]]];const transform=(v,scale=1,shift=[0,0,0])=>[center[0]+(v[0]*Math.cos(a)-v[2]*Math.sin(a))*scale+shift[0],center[1]+v[1]*scale+shift[1],center[2]+(v[0]*Math.sin(a)+v[2]*Math.cos(a))*scale+shift[2]];const pairs=[[0,2],[2,1],[1,3],[3,0],[0,4],[4,1],[1,5],[5,0],[0,5],[4,2],[2,5],[4,3],[3,5],[3,4]];if(this.options.showDeclared)for(const [i,j] of pairs)line(lines,transform(vertices[i]),transform(vertices[j]),[.26,.96,.9]);if(this.options.showObserved){const change=1.05+.2*Math.sin((this.year-2017)*.4+rand(org.id,25)*5);for(const [i,j] of pairs)line(lines,transform(vertices[i],change,[2,-1,1]),transform(vertices[j],change,[2,-1,1]),[1,.64,.34])}}
      else if((this.options.showDeclared&&org.projection?.points?.length)||(this.options.showProvisional&&org.provisional_projection?.points?.length)||(this.options.showObserved&&org.observed_projection?.points?.length)){
        for(const tier of ['reviewed','provisional','reported']){
          const provisional=tier==='provisional',reported=tier==='reported',enabled=reported?this.options.showObserved:provisional?this.options.showProvisional:this.options.showDeclared;
          const projection=reported?org.observed_projection:provisional?org.provisional_projection:org.projection;
          if(!enabled||!projection?.points?.length)continue;
          const data=this.realPolyData(t,tier),coords=data?.coords||[],byId=new Map(coords.map(p=>[p.id,p.world]));
          const color=reported?[1,.64,.29]:provisional?[.72,.41,.98]:[.18,.89,.94];
          const edgeColor=reported?[.94,.51,.25]:provisional?[.68,.39,.86]:[.19,.70,.78];
          if(data?.faces?.length){
            for(const [ia,ib,ic] of data.faces){const a=coords[ia].world,b=coords[ib].world,c=coords[ic].world;addTri(hulls,a,b,c,shadedFacet(a,b,c,color,eye));}
            for(const [ia,ib] of data.faceEdges)line(lines,coords[ia].world,coords[ib].world,edgeColor);
            if(selected||hovered){
              const {mins,maxs}=data.bounds,ox=reported?-4:provisional?2.4:0,oy=reported?6:provisional?3.5:0,oz=reported?-2:provisional?1.6:0;
              const box=[[mins[0],mins[1],mins[2]],[maxs[0],mins[1],mins[2]],[maxs[0],maxs[1],mins[2]],[mins[0],maxs[1],mins[2]],[mins[0],mins[1],maxs[2]],[maxs[0],mins[1],maxs[2]],[maxs[0],maxs[1],maxs[2]],[mins[0],maxs[1],maxs[2]]].map(([dx,dy,dz])=>[t.x+dx+ox,t.y+t.h+11+dy+oy,t.z+dz+oz]);
              for(const [a,b] of [[0,1],[1,2],[2,3],[3,0],[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]])line(lines,box[a],box[b],edgeColor);
            }
          }
          for(const p of coords){
            const q=p.world,hot=(this.hoverVertex?.id===p.id&&this.hoverVertex?.tier===tier)||this.selectedPoint===p.id;
            const size=hot?.87:selected?.43:.25;
            const glint=hot?[1,.95,.8]:color;
            line(lines,[q[0]-size,q[1],q[2]],[q[0]+size,q[1],q[2]],glint);
            line(lines,[q[0],q[1]-size,q[2]],[q[0],q[1]+size,q[2]],glint);
            if(hot)line(lines,[q[0],q[1],q[2]-size],[q[0],q[1],q[2]+size],glint);
          }
          for(const edge of (projection.edges||[])){const a=byId.get(edge.source),b=byId.get(edge.target);if(a&&b)line(lines,a,b,edgeColor)}
        }
      }
      // No phantom geometry for source-empty organizations. Their building remains as scaffolding.
      towerBatches.push({t,walls:walls.splice(0),flat:flat.splice(0),hulls:hulls.splice(0),lines:lines.splice(0)});
    }
    if(this.options.showConnections&&this.mode==='demo'){for(let i=0;i<this.towers.length;i++){const a=this.towers[i],j=(i+6)%this.towers.length,b=this.towers[j];if(this.isVisible(a)&&this.isVisible(b)&&a.org.group===b.org.group)line(lines,[a.x,a.y+a.h*.65,a.z],[b.x,b.y+b.h*.65,b.z],[.30,.22,.45])}}
    this.upload(this.flat,gridLines,gl.LINES,.72);
    // Per-organization transition states: one-second, hash-variant, source-safe
    // holographic fade. Selected geometry is always drawn last and crisply.
    const foreground=[],background=[];
    for(const batch of towerBatches)(batch.t===this.selected?foreground:background).push(batch);
    const drawBatch=(batch)=>{
      const fade=this.dimAmount(batch.t),effect=this.dimStyle(batch.t);
      this.upload(this.wall,batch.walls,gl.TRIANGLES,1-.76*fade,effect);
      this.upload(this.flat,batch.flat,gl.TRIANGLES,1-.78*fade,effect);
      this.upload(this.flat,batch.hulls,gl.TRIANGLES,this.geometryOpacity*(1-.87*fade),effect);
      this.upload(this.flat,batch.lines,gl.LINES,.85*(1-.77*fade),effect);
    };
    if(this.selected)gl.depthMask?.(false);
    for(const batch of background)drawBatch(batch);
    if(this.selected)gl.depthMask?.(true);
    for(const batch of foreground)drawBatch(batch);
    this.upload(this.flat,lines,gl.LINES,.85);
    this.drawFacades();
    this.drawLabels()
  }
  drawLabels(){
    const ctx=this.ctx;
    ctx.clearRect(0,0,this.labelLayer.width,this.labelLayer.height);
    ctx.save();ctx.scale(this.ratio,this.ratio);ctx.textAlign='center';
    const targets=this.nameLabels==='off'?[]:this.nameLabels==='hover'
      ?[this.selected,this.hover].filter(Boolean)
      :this.towers.filter(t=>this.isVisible(t));
    const placed=[];
    // Nameplates occupy street level, well below the roof-based semantic hull.
    // World-space labels at roof + 12 were accidentally hiding the polyhedra.
    const leftSafe=this.width>1000?Math.min(278,this.width*.22):9;
    const rightSafe=this.width>1000?this.width-Math.min(350,this.width*.25):this.width-9;
    for(const t of [...new Set(targets)].sort((a,b)=>(a===this.selected?-1:b===this.selected?1:0))){
      if(!this.isVisible(t)||this.selected&&t!==this.selected&&t!==this.hover)continue;
      const base=this.project([t.x,t.y+Math.min(3,t.h*.1),t.z]);
      if(!base||base.z>1||base.z<0||base.x<-80||base.x>this.width+80)continue;
      const selected=t===this.selected,hovered=t===this.hover,text=t.org.name;
      const width=clamp(text.length*6.8+18,76,230),height=selected?34:28;
      // Place the label beside the foot of the tower; flip if that side would
      // overlap a control panel or the edge of the viewport.
      const center=(leftSafe+rightSafe)/2;
      let preferred=base.x<center?base.x+t.w*2+width/2+8:base.x-t.w*2-width/2-8;
      if(preferred-width/2<leftSafe||preferred+width/2>rightSafe)
        preferred=base.x<center?base.x-t.w*2-width/2-8:base.x+t.w*2+width/2+8;
      const usable=Math.max(1,rightSafe-leftSafe-width);
      const labelX=leftSafe+width/2+clamp(preferred-width/2-leftSafe,0,usable);
      let labelY=clamp(base.y-3,height/2+10,this.height-height/2-14);
      let r={x:labelX-width/2,y:labelY-height/2,w:width,h:height};
      for(let n=0;n<4&&placed.some(q=>r.x<q.x+q.w&&r.x+r.w>q.x&&r.y<q.y+q.h&&r.y+r.h>q.y);n++){
        r.y=clamp(r.y-(height+7),8,this.height-height-8);
      }
      if(placed.some(q=>r.x<q.x+q.w&&r.x+r.w>q.x&&r.y<q.y+q.h&&r.y+r.h>q.y)&&!selected&&!hovered)continue;
      placed.push(r);
      ctx.fillStyle=selected?'#133e4bed':hovered?'#12394adf':'#071c2bdc';
      ctx.strokeStyle=selected||hovered?'#51e8d6':'#315268';ctx.lineWidth=1;
      ctx.fillRect(r.x,r.y,r.w,r.h);ctx.strokeRect(r.x,r.y,r.w,r.h);
      ctx.font=`${selected?'bold ':''}${selected?'12':'10'}px monospace`;
      ctx.fillStyle=selected||hovered?'#c8ffff':'#95bcc9';
      ctx.fillText(text.length>30?text.slice(0,27)+'…':text,r.x+r.w/2,r.y+r.h/2+4,r.w-10);
      if(selected||hovered){
        ctx.strokeStyle=selected?'#5fe8dc':'#438d9d';ctx.beginPath();
        ctx.moveTo(base.x,base.y);ctx.lineTo(r.x+r.w/2,r.y+r.h/2);ctx.stroke();
      }
    }
    if(this.selected&&this.isVisible(this.selected)&&(this.selectedPoint||this.hoverVertex)){ 
      const p=[...this.realPointCoords(this.selected),...this.realPointCoords(this.selected,'provisional'),...this.realPointCoords(this.selected,'reported')].find(x=>x.id===(this.hoverVertex?.id||this.selectedPoint));
      if(p){const q=this.project(p.world);if(q){ctx.strokeStyle='#ffeeab';ctx.beginPath();ctx.arc(q.x,q.y,this.hoverVertex?9:12,0,Math.PI*2);ctx.stroke()}}
    }
    ctx.restore();
  }
}
