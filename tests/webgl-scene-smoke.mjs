/* Dependency-free engine smoke test with mocked WebGL / Canvas contexts.
 * This is not pixel, GPU driver, or shader compiler validation.
 */
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {GibsonScene} from '../web/scene.js';
const noop=()=>{};
let uploads=0,texturesCreated=0;
const g={VERTEX_SHADER:35633,FRAGMENT_SHADER:35632,COMPILE_STATUS:35713,LINK_STATUS:35714,ARRAY_BUFFER:34962,DYNAMIC_DRAW:35048,FLOAT:5126,TRIANGLES:4,LINES:1,DEPTH_TEST:2929,LEQUAL:515,BLEND:3042,SRC_ALPHA:770,ONE_MINUS_SRC_ALPHA:771,COLOR_BUFFER_BIT:16384,DEPTH_BUFFER_BIT:256,TEXTURE_2D:3553,RGBA:6408,UNSIGNED_BYTE:5121,TEXTURE_MIN_FILTER:10241,TEXTURE_MAG_FILTER:10240,LINEAR:9729,TEXTURE_WRAP_S:10242,TEXTURE_WRAP_T:10243,CLAMP_TO_EDGE:33071,TEXTURE0:33984,UNPACK_FLIP_Y_WEBGL:37440};
for(const name of ['createShader','createProgram','createBuffer'])g[name]=()=>({});
g.createTexture=()=>{texturesCreated++;return {}};
g.deleteTexture=noop;
for(const name of ['shaderSource','compileShader','attachShader','linkProgram','enable','depthFunc','blendFunc','viewport','clearColor','clear','useProgram','bindBuffer','bufferData','disableVertexAttribArray','enableVertexAttribArray','vertexAttribPointer','uniformMatrix4fv','uniform1f','drawArrays','pixelStorei','texImage2D','texParameteri','activeTexture','bindTexture','uniform1i'])g[name]=noop;
g.texImage2D=()=>{uploads++};
g.getShaderParameter=g.getProgramParameter=()=>true;
g.getAttribLocation=()=>1;
g.getUniformLocation=()=>({});
let labelDraws=0;const c2d={fillRect:noop,strokeRect:noop,fillText:()=>{labelDraws++},clearRect:noop,save:noop,restore:noop,scale:noop,beginPath:noop,rect:noop,clip:noop,moveTo:noop,lineTo:noop,stroke:noop,arc:noop,measureText:s=>({width:s.length*10})};
globalThis.document={createElement:tag=>({style:{},setAttribute:noop,getContext:()=>c2d})};
globalThis.devicePixelRatio=1;
globalThis.requestAnimationFrame=noop;
const handlers={};const canvas={parentNode:{insertBefore:noop},getContext:()=>g,getBoundingClientRect:()=>({left:0,top:0,width:1500,height:900}),setPointerCapture:noop,addEventListener:(name,fn)=>{handlers[name]=fn},focus:noop};
const scene=new GibsonScene(canvas,noop);
// v0.8.1: touch gestures and touchpad preference act on camera framing.
scene.setTrackpadScroll('pan');
assert.equal(scene.trackpadScroll,'pan');
const savedYaw=scene.yaw;
handlers.pointerdown({pointerType:'touch',pointerId:101,button:0,clientX:400,clientY:340,preventDefault:noop});
handlers.pointermove({pointerType:'touch',pointerId:101,clientX:450,clientY:340,preventDefault:noop});
assert.notEqual(scene.yaw,savedYaw,'one-finger touch orbits the camera');
handlers.pointerdown({pointerType:'touch',pointerId:102,button:0,clientX:570,clientY:340,preventDefault:noop});
const prePinch=scene.cameraGoal;
handlers.pointermove({pointerType:'touch',pointerId:102,clientX:600,clientY:345,preventDefault:noop});
assert.ok(scene.cameraGoal<prePinch,'spreading two fingers zooms into the skyline');
const prePan=scene.targetGoal.slice();
handlers.pointermove({pointerType:'touch',pointerId:101,clientX:475,clientY:365,preventDefault:noop});
assert.notDeepEqual(scene.targetGoal,prePan,'two-finger motion pans camera target');
handlers.pointerup({pointerType:'touch',pointerId:102,clientX:600,clientY:345,preventDefault:noop});
handlers.pointerup({pointerType:'touch',pointerId:101,clientX:475,clientY:365,preventDefault:noop});
const preWheel=scene.targetGoal.slice();
handlers.wheel({deltaMode:0,deltaX:20,deltaY:35,ctrlKey:false,shiftKey:false,altKey:false,preventDefault:noop});
assert.notDeepEqual(scene.targetGoal,preWheel,'two-finger wheel scroll pans in trackpad mode');
const preZoom=scene.cameraGoal;
handlers.wheel({deltaMode:0,deltaX:0,deltaY:45,ctrlKey:true,shiftKey:false,altKey:false,preventDefault:noop});
assert.notEqual(scene.cameraGoal,preZoom,'ctrl+wheel pinch zooms');
scene.setTrackpadScroll('zoom');
scene.setData([{id:'demo-1',name:'SIM · TEST',synthetic:true,features:{environment:.6,governance:-.2,people:.1},scale:.7,facades:[['ONE'],['TWO'],['THREE'],['FOUR']]},{id:'demo-2',name:'SIM · TEST TWO',synthetic:true,features:{environment:-.4,governance:.2,people:.3},scale:.6,facades:[['OTHER PRINCIPLE'],['OTHER GOAL'],['OTHER OBSERVATION'],['OTHER ASSESSMENT']]}],'demo');
scene.setLayout('relational',{x:'environment',y:'governance',z:'people'});
scene.frame(performance.now()+16);
assert.equal(scene.towers.length,2);
assert.ok(uploads>=4,'unselected buildings should have real wall-texture content');
assert.ok(scene.facadeCache.size>=1,'at least one tower should be textured before selection');
const first=scene.towers[0];
scene.setVisibility(new Set(['demo-1']));
assert.equal(scene.isVisible(first),false);
const hiddenPoint=scene.project([first.x,first.y+first.h/2,first.z]);
assert.notEqual(scene.towerAt(hiddenPoint.x,hiddenPoint.y)?.org.id,'demo-1','hidden tower must not be pickable');
scene.setVisibility(new Set());
scene.setNameLabels('off');
const labelCount=labelDraws;scene.drawLabels();
assert.equal(labelDraws,labelCount,'off mode should not paint organization name overlays');
scene.setNameLabels('hover');
const pointer=scene.project([first.x,first.y+first.h/2,first.z]);
handlers.pointermove({clientX:pointer.x,clientY:pointer.y,pointerType:'mouse'});
assert.equal(scene.hover?.org.id,'demo-1');
scene.drawLabels();assert.ok(labelDraws>labelCount,'hover should reveal organization name');
assert.ok(Number.isFinite(scene.vp[0]));
scene.select('demo-1');
scene.frame(performance.now()+34);
const data=JSON.parse(readFileSync(new URL('../artifacts/vaisala-lexical-v0.2.json',import.meta.url)));
const prop={id:'vaisala',name:'Vaisala Oyj',synthetic:false,declaration_count:50,projection:{points:data.points,edges:[]}};
scene.setData([prop],'real');
scene.setLayout('semantic',{x:'svd:0',y:'svd:1',z:'domain:Environment'},true);
const points=scene.realPointCoords(scene.towers[0]);
assert.equal(points.length,50);
assert.ok(points.every(p=>p.world.every(Number.isFinite)));
scene.select('vaisala');
scene.frame(performance.now()+52);
const target=scene.towers[0];
const before=scene.project([target.x,target.y+target.h*.5,target.z]);
scene.setFocusOffsetNdc(.56); // panel-aware framing affects only the rendered viewport.
for(let i=0;i<14;i++)scene.frame(scene.last+80);
const after=scene.project([target.x,target.y+target.h*.5,target.z]);
assert.ok(after.x>before.x+100,'camera should shift the selected tower into free screen space');
assert.equal(target.x,0,'camera framing must not mutate organization locations');
let contextOrg=null,detailsOrg=null;
scene.onContext=org=>contextOrg=org;
scene.onInspect=org=>detailsOrg=org;
const clickPos=scene.project([target.x,target.y+target.h*.5,target.z]);
handlers.contextmenu({preventDefault:noop,clientX:clickPos.x,clientY:clickPos.y});
assert.equal(contextOrg?.id,'vaisala','context menu should use real picking');
handlers.dblclick({preventDefault:noop,clientX:clickPos.x,clientY:clickPos.y});
assert.equal(detailsOrg?.id,'vaisala','double-click should expand the selected organization');
// A provisional acquisition may display a violet lexical hull even without a
// published/reviewed projection. It must not be mistaken for observed behavior.
const provisionalOrg={id:'candidate',name:'Candidate Co',stage:'requested',synthetic:false,
  declaration_count:0,provisional_count:6,projection:null,
  provisional_projection:{points:data.points.slice(0,6).map((p,i)=>({...p,id:`ACQ-${i}`})),edges:[]},
  facades:[['PROVISIONAL / NOT REVIEWED'],['NO CLASSIFIED INTENTIONS'],['NO OBSERVED ACTIONS'],['UNASSESSED']]};
scene.setData([provisionalOrg],'real');
scene.setLayout('semantic',{x:'svd:0',y:'svd:1',z:'svd:2'},true);
assert.equal(scene.realPointCoords(scene.towers[0]).length,0);
assert.equal(scene.realPointCoords(scene.towers[0],'provisional').length,6);
assert.equal(scene.realPolyData(scene.towers[0],'provisional').coords.length,6);
scene.setOptions({showDeclared:false,showProvisional:true,showObserved:false});
scene.frame(performance.now()+70);
assert.equal(scene.towers[0].org.projection,null,'a provisional source must not silently become reviewed');
// Independent third-party publisher passages must occupy a distinct amber
// geometry tier and never become a reviewed declaration or verified action.
const reportOrg={...provisionalOrg,reported_action_count:4,
  observed_projection:{points:data.points.slice(0,4).map((p,i)=>({...p,id:`NEWS-${i}`,
      confidence:'unreviewed_reporting'})),edges:[]}};
scene.setData([reportOrg],'real');
scene.setLayout('semantic',{x:'svd:0',y:'svd:1',z:'svd:2'},true);
scene.setOptions({showDeclared:false,showProvisional:false,showObserved:true});
scene.frame(performance.now()+84);
assert.equal(scene.realPointCoords(scene.towers[0],'reported').length,4);
assert.equal(scene.realPointCoords(scene.towers[0],'reviewed').length,0);
assert.equal(scene.realPolyData(scene.towers[0],'reported').coords.length,4);
assert.equal(scene.towers[0].org.observed_projection.points[0].confidence,'unreviewed_reporting');

// v0.7.2: research-growth curve gives early substantive sources more height
// than repeated metadata documents, and animates after shared refresh.
scene.setHeightMode('evidence');
const growthOrg=(sources,excerpts=0)=>({id:'growth',name:'Growth Test',stage:'requested',synthetic:false,
  declaration_count:0,provisional_count:excerpts,reported_action_count:0,
  research_coverage:{substantive_sources:sources,metadata_indexes:2,candidate_excerpts:excerpts,reviewed_propositions:0},
  facades:[['UNREVIEWED'],['NO GOALS'],['NO ACTIONS'],['NO ASSESSMENT']]});
scene.setData([growthOrg(0)],'real');
const h0=scene.towers[0].th;
scene.setData([growthOrg(1)],'real',true);
const h1=scene.towers[0].th;
assert.ok(h1>h0+10,'first substantive filing must have a noticeable height gain');
const previous=scene.towers[0].h;
scene.frame(scene.last+80);
assert.ok(scene.towers[0].h>previous,'height animates on updated source coverage');
scene.setData([growthOrg(2)],'real',true);
const h2=scene.towers[0].th;
assert.ok(h2>h1);
assert.ok(h2-h1<h1-h0,'height increment decreases as research accumulates');
scene.setData([growthOrg(25,36)],'real',true);
assert.ok(scene.towers[0].th<70,'tower height saturates and cannot grow without bound');
scene.setHeightMode('equal');
assert.equal(scene.towers[0].th,37,'equal-height neutral mode remains available');
// v0.8.2: a touched skyscraper is the one-finger orbit pivot. Two-finger
// movement tracks the anchored world point vertically and horizontally,
// while pinching at an off-center building zooms toward THAT point.
scene.setData([{id:'orbit',name:'Orbit Test',synthetic:false,stage:'published',facades:[['A'],['B'],['C'],['D']]}],'real');
scene.setLayout('geographic',{x:'svd:0',y:'svd:1',z:'svd:2'},true);
scene.selected=null;scene.focusOffsetNdc=0;scene.focusOffsetNdcGoal=0;
scene.target=[22,14,16];scene.targetGoal=[22,14,16];scene.distance=95;scene.cameraGoal=95;
scene.frame(scene.last+80);
const orbitTower=scene.towers[0],towerPixel=scene.project([orbitTower.x,orbitTower.y+orbitTower.h*.5,orbitTower.z]);
assert.ok(towerPixel&&scene.towerAt(towerPixel.x,towerPixel.y),'test tower can be picked');
const touch=(id,x,y)=>({pointerType:'touch',pointerId:id,button:0,clientX:x,clientY:y,preventDefault:noop});
const yaw0=scene.yaw;
handlers.pointerdown(touch(201,towerPixel.x,towerPixel.y));
handlers.pointermove(touch(201,towerPixel.x+30,towerPixel.y+5));
assert.notEqual(scene.yaw,yaw0,'one-finger orbit changes yaw');
assert.ok(Math.hypot(scene.targetGoal[0]-orbitTower.x,scene.targetGoal[2]-orbitTower.z)<.001,
  'one-finger drag around a touched tower uses that tower as its pivot');
handlers.pointerup(touch(201,towerPixel.x+30,towerPixel.y+5));
// Place a prospective pinch to one side of the viewport to rule out
// center-only zoom. Capture the world point the actual 3-D scene supplies.
scene.yaw=.67;scene.pitch=.53;scene.target=[22,14,16];scene.targetGoal=[22,14,16];scene.distance=95;scene.cameraGoal=95;
scene.frame(scene.last+80);
const anchorScreen=scene.project([orbitTower.x,orbitTower.y+orbitTower.h*.5,orbitTower.z]);
const touchLeft=anchorScreen.x-36,touchRight=anchorScreen.x+36,touchY=anchorScreen.y;
handlers.pointerdown(touch(202,touchLeft,touchY));
handlers.pointerdown(touch(203,touchRight,touchY));
const worldAnchor=scene.touchGesture.anchor;
assert.ok(worldAnchor.every(Number.isFinite),'pinch anchor must be a finite world-space point');
const d0=scene.cameraGoal,pinchYaw=scene.yaw;
handlers.pointermove(touch(202,touchLeft-24,touchY));
handlers.pointermove(touch(203,touchRight+24,touchY));
assert.ok(scene.cameraGoal<d0,'opening fingers zooms in');
assert.equal(scene.yaw,pinchYaw,'two-finger gesture does not accidentally orbit on twist');
scene.frame(scene.last+80);
let pinned=scene.project(worldAnchor);
assert.ok(Math.hypot(pinned.x-anchorScreen.x,pinned.y-anchorScreen.y)<1.5,
  'pinch zoom keeps the same world anchor beneath off-center fingers');
// Both fingers now translate in the same direction; verify point tracking.
const beforePan=scene.targetGoal.slice();
handlers.pointermove(touch(202,touchLeft-24+58,touchY+42));
handlers.pointermove(touch(203,touchRight+24+58,touchY+42));
assert.notDeepEqual(scene.targetGoal,beforePan,'two-finger dragging translates the target');
assert.ok(Math.abs(scene.cameraGoal-(d0*Math.pow(72/120,.62)))<.01,
  'translating both fingertips must not cause additional zoom');
scene.frame(scene.last+80);
pinned=scene.project(worldAnchor);
assert.ok(Math.hypot(pinned.x-(anchorScreen.x+58*.52),pinned.y-(anchorScreen.y+42*.52))<1.5,
  'two-finger drag follows both axes with controlled gain');
handlers.pointerup(touch(203,touchRight+24+58,touchY+42));
handlers.pointerup(touch(202,touchLeft-24+58,touchY+42));
// Trackpad pinch comes through Ctrl+wheel on supported browsers and should
// use that event's cursor position instead of the viewport center.
const wheelX=880,wheelY=510;
const wheelAnchor=scene.worldAnchorAt(wheelX,wheelY,scene.targetGoal,scene.cameraGoal);
const beforeWheel=scene.cameraGoal;
handlers.wheel({deltaMode:0,deltaX:0,deltaY:-90,ctrlKey:true,shiftKey:false,altKey:false,
  clientX:wheelX,clientY:wheelY,preventDefault:noop});
assert.ok(scene.cameraGoal<beforeWheel,'Ctrl+wheel pinches toward the cursor');
scene.target=scene.targetGoal.slice();scene.distance=scene.cameraGoal;
scene.frame(scene.last+80);
const wheelProjection=scene.project(wheelAnchor);
assert.ok(Math.hypot(wheelProjection.x-wheelX,wheelProjection.y-wheelY)<1.5,
  'trackpad pinch keeps its cursor-local world point fixed');
// Off-axis Inspector framing changes the projection matrix. Gesture rays
// must honor this too, or a selected tower will drift beneath the fingers.
scene.select('orbit',false);scene.focusOffsetNdc=.45;scene.focusOffsetNdcGoal=.45;
scene.frame(scene.last+80);
const selectedPixel=scene.project([orbitTower.x,orbitTower.y+orbitTower.h*.5,orbitTower.z]);
const selectedAnchor=scene.worldAnchorAt(selectedPixel.x,selectedPixel.y);
handlers.pointerdown(touch(204,selectedPixel.x-25,selectedPixel.y));
handlers.pointerdown(touch(205,selectedPixel.x+25,selectedPixel.y));
handlers.pointermove(touch(204,selectedPixel.x-39,selectedPixel.y+10));
handlers.pointermove(touch(205,selectedPixel.x+39,selectedPixel.y+10));
scene.frame(scene.last+80);
const selectedProjected=scene.project(scene.touchGesture.anchor);
assert.ok(Math.hypot(selectedProjected.x-selectedPixel.x,selectedProjected.y-(selectedPixel.y+10*.52))<2,
  'selected-skyscraper off-axis framing honors the gesture anchor');
handlers.pointerup(touch(204,selectedPixel.x-39,selectedPixel.y+10));
handlers.pointerup(touch(205,selectedPixel.x+39,selectedPixel.y+10));
console.log(`WebGL engine mock smoke: OK, ${uploads} wall textures uploaded, hover/visibility, shifted frustum, context menu, 50 real projected points`);
// v0.8.3: select-and-frame fits the ground and visible hull in the usable
// viewport, instead of a fixed camera distance that clips tall towers.
const tallProp={...prop,research_coverage:{substantive_sources:8,candidate_excerpts:60,reviewed_propositions:50}};
scene.setData([tallProp],'real');
scene.setLayout('semantic',{x:'svd:0',y:'svd:1',z:'svd:2'},true);
scene.setHeightMode('evidence');
scene.setOptions({showDeclared:true,showProvisional:true,showObserved:true});
scene.focusOffsetNdc=0;scene.focusOffsetNdcGoal=0;
scene.select('vaisala');
assert.equal(scene.focusMode,'tower');
const frameTower=scene.towers[0];
const bounds=scene.framingPoints(frameTower,'tower');
const projectedGoals=bounds.map(pt=>scene.projectionOf(pt,scene.targetGoal,scene.cameraGoal));
const yTop=Math.min(...projectedGoals.map(p=>p.y));
const yBottom=Math.max(...projectedGoals.map(p=>p.y));
console.log('v0.8.3 expected viewport y top/base',yTop,yBottom,'distance',scene.cameraGoal);
assert.ok(yTop>.045&&yTop<.18,`top geometry should be near the top, not clipped (${yTop})`);
assert.ok(yBottom>.74&&yBottom<.89,`ground should rest near the bottom (${yBottom})`);
assert.ok(scene.cameraGoal>38,'tall source tower requires geometry-aware camera distance');
for(let i=0;i<24;i++)scene.frame(scene.last+75);
const inspect=scene.polyhedronAt(...Object.values((()=>{const coords=scene.realPointCoords(frameTower);const avg=coords.reduce((a,p)=>a.map((v,i)=>v+p.world[i]),[0,0,0]).map(x=>x/coords.length);const projected=scene.projectionOf(avg,scene.targetGoal,scene.cameraGoal);return [projected.x*scene.width,projected.y*scene.height]})()));
assert.ok(inspect&&inspect.t===frameTower,'polyhedron hit-test identifies a real geometry tier');
assert.equal(scene.focusGeometry('reviewed'),true);
assert.equal(scene.focusMode,'geometry');
assert.equal(scene.geometryInfo().pointCount,50);
assert.equal(scene.viewGeometryAxis('x'),true);
assert.ok(Math.abs(scene.yaw-Math.PI/2)<1e-8,'X view looks down global X');
assert.equal(scene.viewGeometryAxis('xy'),true);
assert.ok(Math.abs(scene.yaw)<1e-8,'XY orthographic-style view looks down Z');
assert.equal(scene.viewGeometryAxis('free'),true);
const mockMouse=(button,x,y)=>({pointerType:'mouse',pointerId:811,button,clientX:x,clientY:y,preventDefault:noop});
const oldTarget=scene.targetGoal.slice();
handlers.pointerdown(mockMouse(2,790,540));
const mouseAnchor=scene.drag.panAnchor;
handlers.pointermove(mockMouse(2,845,585));
scene.frame(scene.last+75);
const mouseAnchored=scene.project(mouseAnchor);
assert.ok(Math.hypot(mouseAnchored.x-(790+55*.70),mouseAnchored.y-(540+45*.70))<2,
  'mouse right-drag follows its original world anchor at the damped cursor position');
handlers.pointerup(mockMouse(2,845,585));
assert.notDeepEqual(scene.targetGoal,oldTarget,'right-button drag pans like two-finger touch');
const oldCamera=scene.cameraGoal;
handlers.wheel({deltaMode:0,deltaX:0,deltaY:-140,ctrlKey:false,shiftKey:false,altKey:false,
  clientX:630,clientY:470,preventDefault:noop});
assert.ok(scene.cameraGoal<oldCamera,'wheel zooms in around cursor');
const savedAlphas=[];
const originalUpload=scene.upload.bind(scene);
scene.upload=(prog,data,mode,alpha,dim)=>{if(data?.length)savedAlphas.push(alpha);return originalUpload(prog,data,mode,alpha,dim)};
scene.setData([tallProp,{...growthOrg(4,3),id:'unselected'}],'real');
scene.select('vaisala');for(let i=0;i<3;i++)scene.frame(scene.last+75);
const initialDim=scene.dimAmount(scene.towers[1]);
assert.ok(initialDim>0&&initialDim<.5,'dimming begins gradually rather than cutting immediately');
for(let i=0;i<15;i++)scene.frame(scene.last+75);
assert.ok(scene.dimAmount(scene.towers[1])>.99,'the other tower becomes fully dimmed after roughly one second');
assert.ok(savedAlphas.some(v=>v!==undefined&&v<.25),'unselected geometry eventually renders with suppressed alpha');
scene.setGeometryOpacity(56);
assert.equal(scene.geometryOpacity,.56);
// Cached hull topology must follow an animated tower, not remain suspended at
// the old roof height while the camera selects it.
scene.setData([tallProp],'real');
scene.setLayout('semantic',{x:'svd:0',y:'svd:1',z:'svd:2'},true);
scene.setOptions({showDeclared:true});
const movingTower=scene.towers[0];
const originalWorldY=scene.realPolyData(movingTower,'reviewed').coords[0].world[1];
movingTower.h+=5;
const movedWorldY=scene.realPolyData(movingTower,'reviewed').coords[0].world[1];
assert.ok(Math.abs(movedWorldY-originalWorldY-5)<1e-6,'cached hull tracks tower growth in world space');
scene.select('vaisala');
for(let i=0;i<26;i++)scene.frame(scene.last+75);
let faced;
scene.onInspect=(org,options)=>{faced={org,options}};
const front=scene.project([movingTower.x,movingTower.y+movingTower.h*.48,movingTower.z+movingTower.d/2]);
assert.ok(front&&scene.towerAt(front.x,front.y),'front façade is pickable');
scene.lastPicked=null;
assert.equal(scene.enhanceAt([front.x,front.y]),true);
assert.equal(faced.org.id,'vaisala','double-click inspects selected facade');
assert.ok(Number.isInteger(faced.options.face),'façade hit includes its face index');
assert.equal(faced.options.quad.length,4,'façade enhancement receives the 3D screen quadrilateral');
assert.ok(faced.options.quad.every(p=>Number.isFinite(p.x)&&Number.isFinite(p.y)),
  'projected animation origin contains valid coordinates');
// The first click's hit data must survive movement caused by camera easing.
scene.lastPicked={kind:'tower',t:movingTower,face:2,quad:[{x:1,y:2},{x:3,y:4},{x:5,y:6},{x:7,y:8}],
  x:front.x,y:front.y,at:performance.now()};
scene.enhanceAt([front.x,front.y]);
assert.equal(faced.options.face,2,'enhance uses the first click face after reframing');
assert.equal(faced.options.quad[0].x,1,'enhance morph retains original face polygon');

// v0.8.4 — gesture feel, stable local coordinates, and gem clipping guard.
scene.focusGeometry('reviewed');
const near=scene.minimumZoom();
assert.ok(near>=24, 'geometry focus has a safe minimum zoom distance');
scene.cameraGoal=near+2;
handlers.wheel({deltaMode:0,deltaX:0,deltaY:-2000,ctrlKey:false,shiftKey:false,altKey:false,
  clientX:610,clientY:400,preventDefault:noop});
assert.ok(scene.cameraGoal>=near-.001,'mouse wheel cannot clip the gem with an extreme event');
scene.setNavigationFeel('precise');
assert.equal(scene.gestureScale,.70,'precision preset slows all pointers');
scene.setNavigationFeel('responsive');
assert.equal(scene.gestureScale,1.3,'responsive preset can increase input gain');
scene.setNavigationFeel('balanced');
scene.focusMode='tower';
const normalRect=canvas.getBoundingClientRect;
canvas.getBoundingClientRect=()=>({left:250,top:145,width:1500,height:900});
handlers.pointerdown(touch(501,250+510,145+330));
handlers.pointerdown(touch(502,250+590,145+330));
assert.ok(Math.abs(scene.touchGesture.x-550)<1e-8&&Math.abs(scene.touchGesture.y-330)<1e-8,
  'two-finger pan uses canvas-local coordinates even when the canvas has page offsets');
handlers.pointerup(touch(502,250+590,145+330));
handlers.pointerup(touch(501,250+510,145+330));
canvas.getBoundingClientRect=normalRect;
scene.setData([tallProp,{...growthOrg(4,3),id:'later'}],'real');
scene.select('vaisala');for(let i=0;i<16;i++)scene.frame(scene.last+75);
assert.ok(scene.dimAmount(scene.towers[1])>.98,'unselected tower dims after approximately one second');
scene.select(null);scene.frame(scene.last+75);
assert.ok(scene.dimAmount(scene.towers[1])>.3,'dimming reverses smoothly when selection clears');
for(let i=0;i<16;i++)scene.frame(scene.last+75);
assert.ok(scene.dimAmount(scene.towers[1])<.01,'all towers return to full clarity');
console.log('v0.8.4 gesture/facet/dimming regressions: OK');
