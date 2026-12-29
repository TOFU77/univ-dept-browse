// 散策モードの試作。街（外）と店の中を別の場面として持ち、同じ操作で歩く
import{createHints}from'./hints.js?v=68cd6e0365';
import{drawUnder,openStall}from'./under.js?v=68cd6e0365';
import{buildCellar}from'./cellar.js?v=68cd6e0365';
import{createSky}from'./sky.js?v=68cd6e0365';
import * as THREE from 'three';
import {renderInfo} from './info.js?v=68cd6e0365';
import {createDog,placeDog,stepDog,dogView} from './dog.js?v=68cd6e0365';
import {sides,symmetric} from './thick.js?v=68cd6e0365';
const $=i=>document.getElementById(i), sleep=ms=>new Promise(r=>setTimeout(r,ms));
const calm=matchMedia('(prefers-reduced-motion:reduce)').matches;
const FONT='"Yu Gothic UI","Hiragino Sans","Noto Sans JP",sans-serif';
const COL={'ことばと歴史':'#e06767','人と表現':'#bd46b7','計算とものづくり':'#7994d4','自然の法則':'#79bee0','いのちと環境':'#63b04f','社会のしくみ':'#d4996a','中央広場':'#d9cf91'};
const DIR=[[0,1],[1,0],[0,-1],[-1,0]], FACE={N:0,E:1,S:2,W:3};
const el=(t,p={},...c)=>{const e=Object.assign(document.createElement(t),p);e.append(...c);return e};
const mix=(a,b,t)=>'#'+new THREE.Color(a).lerp(new THREE.Color(b),t).getHexString();
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v)), key=(x,y)=>x+','+y;
const canvas=(w,h,f)=>{const c=el('canvas',{width:w,height:h});f?.(c.getContext('2d'),w,h);return c};
const tex=(c,rep)=>{const t=new THREE.Texture(c);t.needsUpdate=true;t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;if(rep)t.wrapS=t.wrapT=THREE.RepeatWrapping;return t};
const fit=(g,s,w,max,min=12)=>{let z=max;do g.font=`700 ${z}px ${FONT}`;while(g.measureText(s).width>w&&--z>min);return z};
const wrap=(g,s,w,n)=>{const o=[''];for(const c of s){if(g.measureText(o.at(-1)+c).width>w){if(o.length===n){o[n-1]=o[n-1].slice(0,-1)+'…';break}o.push('')}o[o.length-1]+=c}return o};
const angle=a=>Math.atan2(Math.sin(a),Math.cos(a));
async function main(){
// ---- 読み込み
let got=0;const ART=['facade_1','facade_2','facade_3','facade_1_alt','facade_2_alt','facade_3_alt','back_alt','landmarks','props','dog','guide_cart','transport','cobble','grass','slab','sky_town','back','sides','w_slate','w_hedge'];
const image=async u=>{const i=new Image();i.src=u;await i.decode();return i};
const SP=await fetch('art/sprites.json?v=68cd6e0365').then(r=>r.json());
const [DATA,...imgs]=await Promise.all([fetch('walk-data.json?v=68cd6e0365').then(r=>r.json()),...ART.map(async n=>{const i=await image((n==='dog'?'../assets/mascot/dog/dog.webp':`art/${n}.webp`));$('loadmsg').textContent=`街を組み立てています。${++got}/${ART.length}`;return i})]);
const IMG=Object.fromEntries(ART.map((n,i)=>[n,imgs[i]]));
// 店内の絵は街を出したあとに読む
const PAPER={'ことばと歴史':'kotoba','人と表現':'hyogen','計算とものづくり':'keisan','自然の法則':'shizen','いのちと環境':'inochi','社会のしくみ':'shakai','中央広場':'hiroba'};
const roomArt=Promise.all(['room_props','r_floor','r_beam','r_panel',...Object.values(PAPER).map(n=>'p_'+n)].map(async n=>{IMG[n]=await image((n==='dog'?'../assets/mascot/dog/dog.webp':`art/${n}.webp`))}));roomArt.catch(()=>{});
const {universities:U,groups:G,concepts:CON,strengths:STR}=DATA;
const crop=(sheet,i,max=320,whole)=>{const [x,y,w,h]=SP[sheet][i][whole?'cell':'box'],k=Math.min(1,max/Math.max(w,h));return canvas(Math.round(w*k),Math.round(h*k),(g,W,H)=>{g.imageSmoothingQuality='high';g.drawImage(IMG[sheet],x,y,w,h,0,0,W,H)})};
const path=new Map(DATA.paths.map(([x,y,k])=>[key(x,y),k]));
const shops=DATA.shops.map(([x,y,f,u,fac,dep,g,main,common],i)=>{const d=DIR[FACE[f]];return{i,x,y,f:FACE[f],u,fac,dep,g,main,common,all:[...main,...common],fx:x+d[0],fy:y+d[1],slot:[G[g][3][0]+(U[u][4]?'_alt':''),G[g][3][1]]}});
const station={special:'station',x:DATA.station[0],y:DATA.station[1]-1,f:0,name:'駅',slot:[3,2]},fortune={special:'fortune',x:36,y:-9,f:3,name:'関心占い',slot:[3,3]};
for(const s of[station,fortune]){s.fx=s.x+DIR[s.f][0];s.fy=s.y+DIR[s.f][1]}
const builds=[...shops,station,fortune],buildAt=new Map(builds.map(s=>[key(s.x,s.y),s]));
const signs=new Map(DATA.signs.map(([c,l])=>[key(...c),l]));
const short=u=>U[u][1].replace(/大学$/,'').replace('国際基督教','ICU');
for(const s of shops)s.set=new Set(s.all.flatMap(k=>['c'+k,...CON[k][2]]));
const near=(a,b)=>{let n=0;for(const k of a.set)if(b.set.has(k))n++;return n/(a.set.size+b.set.size-n||1)};
// ---- 前回の場所
let visited=new Set();const me={x:DATA.station[0],y:DATA.station[1],yaw:0,pitch:0};
try{const v=JSON.parse(localStorage.getItem('walk.proto.v2'));if(v&&path.has(key(Math.round(v.x),Math.round(v.y)))){me.x=v.x;me.y=v.y;me.yaw=+v.yaw||0;visited=new Set(v.seen)}}catch{}
let saved=0;const save=()=>{saved=performance.now();try{localStorage.setItem('walk.proto.v2',JSON.stringify({...(sky3.on()?{x:sky3.state().from.x,y:sky3.state().from.y}:below()?{x:upTo?.[0]??DATA.station[0],y:upTo?.[1]??DATA.station[1]}:{x:me.x,y:me.y}),yaw:me.yaw,seen:[...visited]}))}catch{}};
// ---- 描画の土台
let quality=2,slow=0;const view=$('view'),R=new THREE.WebGLRenderer({antialias:true});view.prepend(R.domElement);const cv=R.domElement;
const town=new THREE.Scene(),cam=new THREE.PerspectiveCamera(75,1,.04,120);cam.rotation.order='YXZ';
town.background=new THREE.Color('#5a2fb0');town.fog=new THREE.Fog('#6a3f8e',6,24);
const basic=(o)=>new THREE.MeshBasicMaterial(o);
// 遠景。界隈が変わると、新しい絵を手前に重ねて濃くしていく。空と雲は全部の絵で同じ位置にある
const skyTex=im=>{const t=tex(im,1);t.repeat.set(-2,1);return t},SKYH=126,SKYY=SKYH/2-11.5,skyMesh=(r,o)=>{const m=new THREE.Mesh(new THREE.CylinderGeometry(r,r,SKYH,48,1,true),basic({side:THREE.BackSide,fog:false,depthWrite:false,...o}));m.frustumCulled=false;town.add(m);return m};
const skies={'中央広場':skyTex(IMG.sky_town)},sky=skyMesh(60,{map:skies['中央広場']}),sky2=skyMesh(59.5,{map:skies['中央広場'],transparent:true,opacity:0});sky.renderOrder=-2;sky2.renderOrder=-1;sky2.visible=false;let skyNow='中央広場',skyNext=null;
// ---- 地面
const xs=DATA.paths.map(p=>p[0]),ys=DATA.paths.map(p=>p[1]),X0=Math.min(...xs)-26,X1=Math.max(...xs)+26,Y0=Math.min(...ys)-26,Y1=Math.max(...ys)+26,TS=1.7;
const T={};for(const n of['cobble','grass','slab','w_slate','w_hedge'])T[n]=tex(IMG[n],1);
function floor(rects,t,h,color='#fff'){const p=[],uv=[],ix=[];rects.forEach(([x,y,w,d],i)=>{for(const[a,b]of[[-1,-1],[1,-1],[1,1],[-1,1]]){const X=x+a*w/2,Y=y+b*d/2;p.push(X,h,-Y);uv.push(X/TS,Y/TS)}ix.push(i*4,i*4+1,i*4+2,i*4,i*4+2,i*4+3)});const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(p,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));g.setIndex(ix);const m=new THREE.Mesh(g,basic({map:t,color}));m.frustumCulled=false;town.add(m)}
floor([[(X0+X1)/2,(Y0+Y1)/2,X1-X0,Y1-Y0]],T.grass,0,'#a9a4cf');
const kinds=(...k)=>DATA.paths.filter(p=>k.includes(p[2])).map(([x,y])=>[x,y,1,1]);
floor(kinds('street','lane','end','stairs','pocket'),T.cobble,.004,'#d8d0ee');floor(kinds('prom'),T.cobble,.004,'#fff');floor(kinds('square','forum'),T.slab,.004,'#f4e6d8');
floor(builds.map(s=>[s.x,s.y,1,1]),T.slab,.004,'#b9b0d8');
floor(kinds('alley').flatMap(([x,y])=>[[-.27,.24],[.2,.3],[-.02,-.02],[.3,-.22],[-.25,-.3]].map(([a,b],i)=>[x+a,y+b,.3+i%3*.04,.24+i%2*.05])),T.slab,.006,'#d8d6c4');
// ---- 建物。絵は正面だけなので、奥行きはれんがの壁と屋根で作る
const back=.2,FW=1.03,TH=.085,dummy=new THREE.Object3D();
const frontPos=(s,out=0)=>{const d=DIR[s.f];return[s.x+d[0]*(back+out),s.y+d[1]*(back+out)]};
function inst(geo,mat,list,place){const m=new THREE.InstancedMesh(geo,mat,list.length);list.forEach((s,i)=>{dummy.scale.set(1,1,1);place(dummy,s);dummy.updateMatrix();m.setMatrixAt(i,dummy.matrix)});m.frustumCulled=false;town.add(m);return m}
const rotY=f=>Math.PI-f*Math.PI/2;
const slots=new Map();for(const s of builds){const k=s.slot.join();slots.get(k)?.push(s)||slots.set(k,[s])}
// 側面は、正面の絵から組んだ絵（walk-mode/assets/sides.py）を貼る。屋根は寄棟で、棟の高さは正面と背面の輪郭に隠れる高さにする
// 面どうしを同じ位置に置くと、動いたときに点滅する。壁の上端は軒の板と瓦の間に収め、屋根は正面と背面の絵から離し、隣の店とは軒も絵も少しずらす
const HALF=.492,DEEP=.335,EAVE=.722,TILE=1.15,lap=s=>((s.x+s.y)&1)*.004;
for(const[k,l]of slots){const{at:[x,y,w,h],ridge:R}=SP.sides[k],put=(o,s)=>{const[px,py]=frontPos(s,-.35);o.position.set(px,0,-py);o.rotation.set(0,rotY(s.f),0)};
 const wall=new THREE.BufferGeometry(),X=.465,Z=.34,H=.73;wall.setAttribute('position',new THREE.Float32BufferAttribute([X,0,Z,X,0,-Z,X,H,-Z,X,H,Z,-X,0,-Z,-X,0,Z,-X,H,Z,-X,H,-Z],3));wall.setAttribute('uv',new THREE.Float32BufferAttribute([0,0,1,0,1,1,0,1,0,0,1,0,1,1,0,1],2));wall.setIndex([0,1,2,0,2,3,4,5,6,4,6,7]);
 inst(wall,basic({map:tex(canvas(w,h,g=>g.drawImage(IMG.sides,x,y,w,h,0,0,w,h))),color:'#d9cdea'}),l,put);
 const v=[],col=[],uv=[],q=.16,sl=Math.hypot(DEEP,R-EAVE)*TILE,ss=Math.hypot(HALF-q,R-EAVE)*TILE,tri=(c,...P)=>{const k=new THREE.Color(c);for(const[a,b,z,u,t]of P){v.push(a,b,z);uv.push(u,t);col.push(k.r,k.g,k.b)}};
 for(const[d,c]of[[1,'#e6e0ff'],[-1,'#a9a2cc']]){const A=[-HALF*d,EAVE,DEEP*d,0,0],B=[HALF*d,EAVE,DEEP*d,2*HALF*TILE,0],C=[q*d,R,0,(HALF+q)*TILE,sl],D=[-q*d,R,0,(HALF-q)*TILE,sl];tri(c,A,B,C,A,C,D)}
 for(const d of[1,-1])tri('#c4bce2',[HALF*d,EAVE,DEEP*d,0,0],[HALF*d,EAVE,-DEEP*d,2*DEEP*TILE,0],[q*d,R,0,DEEP*TILE,ss]);
 tri('#4b3550',[-HALF,EAVE,-DEEP,0,0],[HALF,EAVE,-DEEP,1,0],[HALF,EAVE,DEEP,1,1],[-HALF,EAVE,-DEEP,0,0],[HALF,EAVE,DEEP,1,1],[-HALF,EAVE,DEEP,0,1]);
 const r=new THREE.BufferGeometry();r.setAttribute('position',new THREE.Float32BufferAttribute(v,3));r.setAttribute('color',new THREE.Float32BufferAttribute(col,3));r.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));inst(r,basic({map:T.w_slate,vertexColors:true,side:THREE.DoubleSide}),l,put)}
const signBox={},rims=[];
for(const [k,l] of slots){const [n,i]=k.split(','),e=SP['facade_'+n][i],[bx,by,bw,bh]=e.box,h=FW*bh/bw,[sx,sy,sw,sh]=e.sign;signBox[k]={x:((sx+sw/2)-(bx+bw/2))/bw*FW,y:(by+bh-sy-sh/2)/bw*FW,w:sw/bw*FW};
 const c=crop('facade_'+n,i,560),t=tex(c),tint=s=>new THREE.Color(['#ffffff','#f1e6ff','#ffeedd','#e4ecff'][(s.i??0)%4]),geo=new THREE.PlaneGeometry(FW,h).translate(0,h/2,0);
 const put=out=>(o,s)=>{const[x,y]=frontPos(s,out+lap(s));o.position.set(x,0,-y);o.rotation.set(0,rotY(s.f),0);if((s.i??0)%2)o.scale.x=-1};
 const m=inst(geo,basic({map:t,alphaTest:.5,side:THREE.DoubleSide}),l,put(.006+TH));l.forEach((s,j)=>m.setColorAt(j,tint(s)));
 inst(geo,basic({map:t,alphaTest:.5,side:THREE.DoubleSide,color:'#5a4a78'}),l,put(.004));
 // 側面は近くの店だけに付ける
 const e2=inst(sides(c,FW,h,TH),basic({vertexColors:true,side:THREE.DoubleSide}),l,put(.006+TH));l.forEach((s,j)=>e2.setColorAt(j,tint(s)));e2.count=0;rims.push([e2,l,put(.006+TH),tint])}
// 裏側。裏道や隣の通りから見える
for(const B of['back','back_alt'])SP[B].forEach((e,i)=>{const l=builds.filter(s=>SP.sides[s.slot.join()].back===i&&!!U[s.u]?.[4]===(B==='back_alt')),[,,bw,bh]=e.box,h=FW*bh/bw,c=crop(B,i,480),D=.05;
 const put=(o,s)=>{const[x,y]=frontPos(s,-.695-D-lap(s));o.position.set(x,0,-y);o.rotation.set(0,rotY(s.f)+Math.PI,0);if((s.i??0)%2)o.scale.x=-1};
 inst(new THREE.PlaneGeometry(FW,h).translate(0,h/2,0),basic({map:tex(c),alphaTest:.5,side:THREE.DoubleSide}),l,put);const m=inst(sides(c,FW,h,D),basic({vertexColors:true,side:THREE.DoubleSide}),l,put),w=()=>new THREE.Color('#fff');l.forEach((s,j)=>m.setColorAt(j,w()));m.count=0;rims.push([m,l,put,w])});
let rimAt='';function rim(){const q=key(Math.round(me.x),Math.round(me.y));if(q===rimAt)return;rimAt=q;for(const[m,l,put,tint]of rims){let n=0;for(const s of l)if(Math.hypot(s.x-me.x,s.y-me.y)<11){dummy.scale.set(1,1,1);put(dummy,s);dummy.updateMatrix();m.setMatrixAt(n,dummy.matrix);m.setColorAt(n++,tint(s))}m.count=n;m.instanceMatrix.needsUpdate=m.instanceColor.needsUpdate=true}}
// 看板の縁は大学の色（school-colors.json）。確認できない大学と、大学でない店は茶色
const rimOf=(g,w,h,u,paper)=>{const[,,a='#8d5b43',b]=U[u]||[],box=(c,d)=>{g.fillStyle=c;g.fillRect(d,d,w-2*d,h-2*d)};box('#252945',0);box(a||'#8d5b43',3);if(b)box(b,11);box(mix(paper,'#252945',.35),b?15:13);box(paper,b?17:15)};
// 大学名の袖看板
U.forEach((u,i)=>{const n=short(i),l=shops.filter(s=>s.u===i);const c=canvas(112,320,g=>{rimOf(g,112,320,i,'#ece8d6');g.fillStyle='#252945';const z=Math.min(66,280/n.length);g.font=`700 ${z}px ${FONT}`;g.textAlign='center';[...n].forEach((q,k)=>g.fillText(q,56,160-n.length*z/2+z*(k+.86)))});
 const t=tex(c);const edge=basic({color:mix(u[2]||'#8d5b43','#1a1030',.3)});inst(new THREE.BoxGeometry(.105,.3,.022),[edge,edge,edge,edge,basic({map:t}),basic({map:t})],l,(o,s)=>{const d=DIR[s.f],r=DIR[(s.f+1)%4],[x,y]=frontPos(s,.065+TH);o.position.set(x+r[0]*.475,.6,-(y+r[1]*.475));o.rotation.set(0,rotY(s.f)+Math.PI/2,0)})});
// 店ごとの看板（近くの店だけ作る）
const boardCanvas=(a,b,u)=>canvas(512,116,g=>{rimOf(g,512,116,u,'#f3efdc');g.textAlign='center';if(a){g.fillStyle='#a13567';g.font=`700 26px ${FONT}`;g.fillText(a,256,43);g.fillStyle='#252945';fit(g,b,460,43,18);g.fillText(b,256,88)}else{g.fillStyle='#252945';fit(g,b,470,62);g.fillText(b,256,80)}});
const boardGeo=new THREE.BoxGeometry(1,116/512,.05),edges=new Map(),boardEdge=u=>{if(!edges.has(u)){const c=U[u]?.[2]||'#8d5b43';edges.set(u,[mix(c,'#1a1030',.2),mix(c,'#1a1030',.45),mix(c,'#ffffff',.22),mix(c,'#1a1030',.6)].map(color=>basic({color})))}return edges.get(u)};
function addBoard(s){const q=signBox[s.slot.join()],t=tex(boardCanvas(s.special?'':U[s.u][1],s.special?s.name:s.dep.replace('（学科区分なし）',''),s.u));const m=new THREE.Mesh(boardGeo,[...boardEdge(s.u),basic({map:t}),boardEdge(s.u)[1]]),[x,y]=frontPos(s,.03+TH),w=q.w*1.1;m.scale.set(w,w,1);m.position.set(x,q.y,-y);m.rotation.y=rotY(s.f);town.add(m);s.ob=m;if(visited.has(s.i))lantern(s)}
function dropBoard(s){town.remove(s.ob);s.ob.material[4].map.dispose();s.ob.material[4].dispose();s.ob=null;if(s.lan){town.remove(s.lan);s.lan=null}}
function stream(max=3,far=13){const l=[];for(const s of builds){const d=Math.hypot(s.x-me.x,s.y-me.y);if(d<far&&!s.ob)l.push([d,s]);else if(d>far+3&&s.ob)dropBoard(s)}l.sort((a,b)=>a[0]-b[0]);for(const[,s]of l.slice(0,max))addBoard(s)}
// ---- 小物
const PN=['lamp','bench','tree','thin','flower','post','bike','board','books','lab','gear','globe','fountain','cat','lantern','wall'],PH=[.64,.17,.85,.86,.2,.3,.24,.3,.27,.27,.32,.27,.7,.14,.2,.16];
const SM={};const mat=(n,c)=>SM[n]=[new THREE.SpriteMaterial({map:tex(c),alphaTest:.35}),c.width/c.height];
PN.forEach((n,i)=>mat(n,crop('props',i,n==='tree'||n==='fountain'?290:200)));mat('stairs',crop('landmarks',0,480));mat('stall',crop('landmarks',2,480));mat('balloon',crop('transport',0,390));mat('tower',crop('transport',1,450));
const props=[];
function prop(n,x,y,h=PH[PN.indexOf(n)],up=0){const[m,a]=SM[n],s=new THREE.Sprite(m);s.center.set(.5,0);s.scale.set(h*a,h,1);s.position.set(x,up,-y);s.userData.far=h>1?60:15;s.userData.n=n;s.userData.h=h;town.add(s);props.push(s);return s}
function lantern(s){const[x,y]=frontPos(s,.1+TH),r=DIR[(s.f+3)%4];const m=new THREE.Sprite(SM.lantern[0]);m.center.set(.5,0);m.scale.set(.16*SM.lantern[1],.16,1);m.position.set(x+r[0]*.44,.38,-(y+r[1]*.44));town.add(m);s.lan=m}
let seed=11;const rnd=()=>(seed=(seed*16807)%2147483647)/2147483647;
const free=(x,y)=>!path.has(key(x,y))&&!buildAt.has(key(x,y))&&key(x,y)!==key(...DATA.tower),used=new Set();
const THEME={'ことばと歴史':'books','計算とものづくり':'gear','自然の法則':'lab','中央広場':'globe','人と表現':'bike','社会のしくみ':'post','いのちと環境':'flower'};
const distOf=(x,y)=>{let b,m=1e9;for(const s of shops){const d=Math.abs(s.x-x)+Math.abs(s.y-y);if(d<m){m=d;b=s}}return b};
const hedge=[];
for(const [x,y,k] of DATA.paths){
 if(k==='alley')DIR.forEach(([a,b],i)=>{if(free(x+a,y+b))hedge.push([x+a*.56,y+b*.56,i%2])});
 if(k==='stairs'){prop('stairs',x,y,.95);continue}
 const th=THEME[G[distOf(x,y).g][2]];
 DIR.forEach(([a,b],i)=>{const X=x+a,Y=y+b,q=key(X,Y);if(!free(X,Y)||used.has(q))return;used.add(q);const j=(rnd()-.5)*.3,at=(o,side=0)=>[x+a*o+(b?side:0),y+b*o+(a?side:0)];
  if(k==='pocket'){prop(rnd()<.6?'tree':'thin',...at(1.05,j));prop('bench',...at(.62,-.05));if(rnd()<.6)prop(th,...at(.62,.36))}
  else if(k==='alley'){prop(rnd()<.5?'tree':'thin',...at(.85+rnd()*.4,j),.6+rnd()*.3);if(rnd()<.35)prop('flower',...at(.56,j));if((x+y)%3===0)prop('lantern',...at(.52,.2),.2,.5);if(rnd()<.1)prop('cat',...at(.42,.2))}
  else{if((x+y)%4===0)prop('lamp',...at(.55));else if(rnd()<.28)prop(['flower','bench','post','bike'][rnd()*4|0],...at(.6,j));if(rnd()<.6)prop(rnd()<.7?'tree':'thin',...at(1.15+rnd()*.5,j),.8+rnd()*.35)}})}
for(let i=0;i<260;i++){const x=X0+18+rnd()*(X1-X0-36),y=Y0+18+rnd()*(Y1-Y0-36);if([[0,0],...DIR].every(([a,b])=>free(Math.round(x+a),Math.round(y+b))))prop(rnd()<.6?'tree':'thin',x,y,.8+rnd()*.5)}
{const g=new THREE.BoxGeometry(1.02,.24,.12),u=g.attributes.uv;for(let i=0;i<u.count;i++)u.setXY(i,u.getX(i)*(i<8?.2:1.4),u.getY(i)*(i>=8&&i<16?.17:.33));inst(g,basic({map:T.w_hedge,color:'#d6cdee'}),hedge,(o,[x,y,r])=>{o.position.set(x,.12,-y);o.rotation.set(0,r?Math.PI/2:0,0)})}
const bal=DATA.balloons.map(([x,y])=>{const s=prop('balloon',x+.45,y+.2,2.1,.05);s.userData.b=rnd()*6;return s});
const towerP=prop('tower',DATA.tower[0],DATA.tower[1],2.9);towerP.userData.near=.12;const fount=[28.5,.5];prop('fountain',...fount,.62);
// 裏道の黒板: 両側の通りが共通して学ぶこと
for(const [k,l] of signs){const [x,y]=k.split(',').map(Number),n=l[0][0].replace(/関連$/,'');const c=crop('props',7,460),W=c.width,H=c.height,g=c.getContext('2d');g.save();g.translate(W*.5,H*.4);g.textAlign='center';g.fillStyle='#d9cf91';g.font=`700 ${W*.062}px ${FONT}`;g.fillText('つながる学び',0,-H*.17);g.fillStyle='#fff';let z=W*.12,L;do{g.font=`700 ${z}px ${FONT}`;L=wrap(g,n,W*.5,9);z-=1}while(L.length*z*1.2>H*.4&&z>10);L.forEach((t,i)=>g.fillText(t,0,-H*.06+i*z*1.2));g.restore();mat('s'+k,c);const h=[0,1].some(a=>path.has(key(x+(a?1:-1),y)));prop('s'+k,x+(h?.1:.4),y+(h?.4:.1),.44)}
// 通りの門
let gateArt;const gates=[];{const e=SP.landmarks[1],[bx,by,bw,bh]=e.box,[sx,sy,sw,sh]=e.sign,base=symmetric(crop('landmarks',1,540)),k=base.width/bw,W=1.86,H=W*bh/bw,GD=.2,rimG=sides(base,W,H,GD),rimM=basic({vertexColors:true,side:THREE.DoubleSide});
 const nm=s=>s.replace(/ [一二三]丁目/,'').replace('人文学（総合）','人文学');
 gateArt=(front,rear)=>{const pic=n=>basic({map:tex(canvas(base.width,base.height,g=>{g.drawImage(base,0,0);g.textAlign='center';g.fillStyle='#252945';const z=fit(g,n,sw*k*.94,40);g.fillText(n,(sx+sw/2-bx)*k,(sy+sh/2-by)*k+z*.36)})),alphaTest:.4}),o=new THREE.Group(),ge=new THREE.PlaneGeometry(W,H).translate(0,H/2,0),a=new THREE.Mesh(ge,pic(front)),b=new THREE.Mesh(ge,pic(rear)),e=new THREE.Mesh(rimG,rimM);b.rotation.y=Math.PI;a.position.z=GD/2;b.position.z=-GD/2;e.position.z=GD/2;o.add(a,b,e);return o};
 for(const s of DATA.streets){if(!s.dir)continue;const p=s.name.split(' → ').map(nm),ends=[[s.x,s.y+s.dir*.5,p[0]]];if(s.inner)ends.push([s.x,s.y+s.dir*(s.len+.5),p.at(-1)]);
  for(const[x,y,n]of ends){const c=canvas(base.width,base.height,g=>{g.drawImage(base,0,0);g.textAlign='center';g.fillStyle='#252945';const z=fit(g,n,sw*k*.94,40);g.fillText(n,(sx+sw/2-bx)*k,(sy+sh/2-by)*k+z*.36)});
   const m=basic({map:tex(c),alphaTest:.4}),o=new THREE.Group(),ge=new THREE.PlaneGeometry(W,H).translate(0,H/2,0);const a=new THREE.Mesh(ge,m),b=new THREE.Mesh(ge,m);b.rotation.y=Math.PI;a.position.z=GD/2;b.position.z=-GD/2;const e=new THREE.Mesh(rimG,rimM);e.position.z=GD/2;o.add(a,b,e);o.position.set(x,0,-y);town.add(o);gates.push(o)}}}
// 犬
const flip=c=>canvas(c.width,c.height,(g,w)=>{g.translate(w,0);g.scale(-1,1);g.drawImage(c,0,0)}),dogMat=c=>new THREE.SpriteMaterial({map:tex(c),alphaTest:.4});
const // 全32コマの束（assets/mascot/dog）。0〜15 が dogA、16〜31 が dogB
dogF=Array.from({length:32},(_,i)=>{const c=canvas(250,250,g=>{g.imageSmoothingQuality='high';g.drawImage(IMG.dog,i%8*256,(i>>3)*256,256,256,0,0,250,250)});return[dogMat(c),dogMat(flip(c))]}),dogA=dogF.slice(0,16),dogB=dogF.slice(16);
const dogM=dogA.map(m=>m[0]),dog=new THREE.Sprite(dogM[12]);dog.center.set(.5,.1);town.add(dog);const dp=createDog(me.x,me.y);placeDog(dp,me);let dogDir=null,dogWide=1;
// 触ったときの反応。1回目は跳ねて喜び、続けて触ると指さして近くの学びを教える
const heartM=dogMat(canvas(56,48,g=>{const rows=['.##.##.','#######','#######','.#####.','..###..','...#...'];for(const[c,o]of[['#252945',0],['#e06767',1]])rows.forEach((l,y)=>[...l].forEach((q,x)=>{if(q==='#'){g.fillStyle=c;o?g.fillRect(x*7+5,y*7+5,5,5):g.fillRect(x*7+1,y*7+1,13,13)}}));rows.forEach((l,y)=>[...l].forEach((q,x)=>{if(q==='#'){g.fillStyle=y<2&&x<3?'#ffb3a8':'#e06767';g.fillRect(x*7+4,y*7+4,7,7)}}))}));
const pet={t:9,n:0,last:-1e9,kind:'joy',in:null},hearts=[0,1,2].map(()=>{const o=new THREE.Sprite(heartM.clone());o.visible=false;return o});
const topic=k=>k!=null&&CON[k][2].length>0&&!/必修|ゼミ|卒業|選ぶ|入門/.test(CON[k][0]); // 学問の分野につながる学びだけを話す（履修の形式は除く）
function touchDog(){const now=performance.now(),s=inside?.s;if(pet.t<.5)return;pet.n=now-pet.last<9000?pet.n+1:0;pet.last=now;pet.t=0;pet.kind=pet.n%2?'tell':'joy';pet.in=inside;(inside?room:town).add(...hearts);
 if(pet.kind==='joy')return;
 if(s){const l=inside.items.filter(o=>topic(o.userData.k));if(l.length)toast(`棚の「${CON[l[Math.random()*l.length|0].userData.k][0]}」が気になるようです。`,4200);return}
 const l=shops.filter(q=>q.main.some(topic)&&!visited.has(q.i)).map(q=>[Math.hypot(q.x-me.x,q.y-me.y),q]).sort((a,b)=>a[0]-b[0]).slice(0,6);if(!l.length)return;const q=l[Math.random()*l.length|0][1],m=q.main.filter(topic);toast(`近くの${U[q.u][1]} ${q.dep.replace('（学科区分なし）','')}では、「${CON[m[Math.random()*m.length|0]][0]}」を学べます。`,5600)}
// 反応中の絵と跳ね具合を返す。反応していなければ null
function petStep(dt,o,h){pet.t+=dt;const on=pet.in===inside,joy=pet.kind==='joy';hearts.forEach((q,i)=>{const k=pet.t/1.1-i*.16;q.visible=on&&joy&&k>0&&k<1;if(q.visible){q.scale.set(h*.2,h*.17,1);q.position.set(o.x,(o.y||0)+h*(.85+k*.55),o.z);q.center.set(.5+(i-1)*1.7+(calm?0:Math.sin(k*7+i)*.25),.5);q.material.opacity=1;q.renderOrder=3}});
 if(!on||pet.t>(joy?1.05:2.4))return null;return{f:joy?14:13,y:joy&&!calm?Math.abs(Math.sin(pet.t/1.05*Math.PI*2))*h*.3:0}}
const guideFr=[0,1,2,3].map(i=>crop('guide_cart',i,320,1)),seat=crop('guide_cart',14,320),standG=[8,9,10,11].map(i=>crop('guide_cart',i,300));
function drawGuide(t,run){const c=$('guide'),g=c.getContext('2d'),f=guideFr[run?(t/110|0)%4:0];g.clearRect(0,0,640,560);const b=run?Math.sin(t/110*Math.PI)*4:0,w=430,h=w*f.height/f.width;g.drawImage(f,320-w/2,70+b,w,h);const sw=600,shh=sw*seat.height/seat.width;g.drawImage(seat,20,560-shh+20,sw,shh)}
// ---- 店の中
const room=new THREE.Scene();room.background=new THREE.Color('#2a1a12');let inside=null,kaken={},strIcon={};
const planks=(c1,c2,w=512,n=8)=>canvas(w,w,g=>{for(let i=0;i<n;i++){const h=w/n;g.fillStyle=mix(c1,c2,(i*5%7)/9);g.fillRect(0,i*h,w,h);for(let j=0;j<60;j++){g.fillStyle=j%2?'#0000000d':'#ffffff0f';g.fillRect((j*83+i*31)%w,i*h+(j*17)%h|0,30+j%5*18,2)}g.fillStyle='#00000055';g.fillRect(0,i*h,w,3);g.fillStyle='#ffffff18';g.fillRect(0,i*h+3,w,2);g.fillStyle='#00000055';g.fillRect((i*197)%w,i*h,3,h)}});
const TX={floor:tex(planks('#8d5b43','#6d4334'),1),shelf:tex(planks('#7a4b36','#5c382b',256,4),1)};
const wallOf=d=>TX['p_'+PAPER[d]]??=tex(IMG['p_'+PAPER[d]],1);
const conIcon=async k=>{const c=CON[k][2].map(q=>DATA.kicon[q]).find(Boolean);if(!c)return null;const n=c[0];kaken[n]??=image(`../assets/kaken-icons/kakenhi_icons_0${n}.png`);return[await kaken[n],c[1],c[2],96]};
const card=(icon,label,sub)=>canvas(288,330,g=>{g.fillStyle='#4a2c22';g.fillRect(24,0,240,206);g.fillStyle='#d4996a';g.fillRect(29,5,230,196);g.fillStyle='#252945';g.fillRect(38,14,212,178);g.imageSmoothingEnabled=false;if(icon)g.drawImage(icon[0],icon[1],icon[2],icon[3],icon[3],55,14,178,178);g.fillStyle='#252945';g.fillRect(0,212,288,118);g.fillStyle='#f3efdc';g.fillRect(4,216,280,110);g.fillStyle='#252945';g.textAlign='center';let z=36,l;do{g.font=`700 ${z}px ${FONT}`;l=wrap(g,label,266,4);z--}while(l.length*z*1.18>102&&z>18);l.forEach((t,i)=>g.fillText(t,144,271+(i-(l.length-1)/2)*z*1.18+z*.36))});
const narrow=()=>innerWidth<760||innerHeight>innerWidth;
async function buildRoom(s){await roomArt;for(const n of['r_floor','r_beam','r_panel'])TX[n]??=tex(IMG[n],1);if(!SM.r0)SP.room_props.forEach((e,i)=>mat('r'+i,crop('room_props',i,360)));
 room.traverse(o=>{if(o.isMesh){o.geometry.dispose();if(o.userData.own){o.material.map.dispose()}o.material.dispose()}});room.clear();
 const wide=!narrow(),cols=wide?4:3,cw=.72,W=6,D=6,shelfW=cols*cw+.5,rows=3,SC=wide?4:3,ST=.76,d=G[s.g][2],items=[],mainL=s.main.length?s.main:s.common,most=clamp(Math.max(Math.ceil(mainL.length/cols),s.main.length?Math.ceil((s.common.length+Math.max(0,mainL.length-cols*rows))/SC):1,2),2,4),H=.62+most*ST+.42;
 const add=(geo,m,x,y,z,ry=0)=>{const o=new THREE.Mesh(geo,m);o.position.set(x,y,z);o.rotation.y=ry;room.add(o);return o};
 const rep=(t,x,y)=>{const q=t.clone();q.needsUpdate=true;q.repeat.set(x,y);return q};
 const fl=add(new THREE.PlaneGeometry(W,D),basic({map:rep(TX.r_floor,W/1.9,D/1.9)}),0,0,D/2);fl.rotation.x=-Math.PI/2;const ce=add(new THREE.PlaneGeometry(W,D),basic({map:rep(TX.r_beam,1,1),color:'#a08a9c'}),0,H,D/2);ce.rotation.x=Math.PI/2;
 const wt=wallOf(d);for(const[w,x,z,r]of[[W,0,0,0],[D,-W/2,D/2,Math.PI/2],[D,W/2,D/2,-Math.PI/2],[W,0,D,Math.PI]])add(new THREE.PlaneGeometry(w,H),basic({map:rep(wt,w/1.5,H/1.5),color:'#efe2ea'}),x,H/2,z,r),add(new THREE.PlaneGeometry(w,.86),basic({map:rep(TX.r_panel,w/.95,1),color:'#d9c6cc'}),x+Math.sin(r)*.012,.43,z+Math.cos(r)*.012,r);
 // 棚: 面ごとに [題, 品物]
 const main=mainL,rest=s.main.length?s.common:[],cap=cols*rows,over=main.slice(cap),cnt=new Map();for(const k of s.all)for(const t of CON[k][4])cnt.set(t,(cnt.get(t)||0)+1);
 const strong=[...cnt].sort((a,b)=>b[1]-a[1]).slice(0,6).map(a=>a[0]);
 const faces=[[s.main.length?'この学科ならではの学び':'この学科で学ぶこと',main.slice(0,cap).map(k=>({k})),shelfW,0,0,0,cols],['同じ分野の学科と共通する学び',[...over,...rest].slice(0,4*SC).map(k=>({k})),SC*.74+.4,-W/2,D/2,Math.PI/2,SC],['ここで活かせる強み',strong.map(t=>({t})),2.62,W/2,D/2,-Math.PI/2,3]];
 for(const[title,l,w,x,z,r,cn]of faces){if(!l.length)continue;const n=new THREE.Vector3(Math.sin(r),0,Math.cos(r)),t=new THREE.Vector3(Math.cos(r),0,-Math.sin(r)),used=Math.min(4,Math.ceil(l.length/cn)),step=ST,y0=.62+(Math.max(used,2)-1)*step;
  const P=(a,y,o)=>[x+t.x*a+n.x*o,y,z+t.z*a+n.z*o];
  const ti=new THREE.Mesh(new THREE.PlaneGeometry(1.5,.2),basic({map:tex(canvas(720,96,g=>{g.fillStyle='#4a2c22';g.fillRect(0,0,720,96);g.fillStyle='#d9cf91';g.fillRect(6,6,708,84);g.fillStyle='#252945';g.textAlign='center';fit(g,title,680,50);g.fillText(title,360,66)}))}));ti.userData.own=1;ti.position.set(...P(0,y0+.5,.07));ti.rotation.y=r;room.add(ti);
  for(let q=0;q<used;q++){const y=y0-q*step,b=new THREE.Mesh(new THREE.BoxGeometry(w-.2,.05,.24),basic({map:rep(TX.shelf,2,.3),color:'#fff'}));b.position.set(...P(0,y-.385,.12));b.rotation.y=r;room.add(b);const sh=new THREE.Mesh(new THREE.PlaneGeometry(w-.2,.1),basic({color:'#2a1a12',transparent:true,opacity:.35}));sh.position.set(...P(0,y-.46,.004));sh.rotation.y=r;room.add(sh);
   const row=l.slice(q*cn,q*cn+cn);row.forEach((it,i)=>{const o=new THREE.Mesh(new THREE.PlaneGeometry(.6,.6*330/288),basic({transparent:true}));o.visible=false;o.position.set(...P((i-(row.length-1)/2)*.74,y-.015,.15));o.rotation.y=r;o.userData={...it,own:1};room.add(o);items.push(o);
    (async()=>{const label=it.k!=null?CON[it.k][0]:STR[it.t][1];let ic;if(it.k!=null)ic=await conIcon(it.k)||[await(G[s.g].ic??=image(`../assets/icons/${G[s.g][0]}.png`)),0,0,92];else ic=[await(strIcon[it.t]??=image(`../assets/strengths/${STR[it.t][0]}.png`)),0,0,128];it.ic=o.userData.ic=ic;if(inside!==null&&inside.s!==s)return;const c=card(ic,label);o.material.map=tex(c);o.material.needsUpdate=true;o.visible=true})().catch(()=>{})})}}
 // 入口側: 扉と窓
 // 絵を壁に掛ける。n=家具の番号、h=高さ、y=下端
 const hang=(n,h,x,y,z,ry)=>{const[m,a]=SM['r'+n];return add(new THREE.PlaneGeometry(h*a,h),basic({map:m.map.clone(),alphaTest:.4}),x,y+h/2,z,ry)};
 hang(0,1.75,0,0,D-.02,Math.PI);for(const q of[-1,1])hang(1,1.02,q*1.42,.98,D-.02,Math.PI);hang(2,1.6,2.45,0,D-.03,Math.PI);hang(3,1.6,-2.45,0,D-.03,Math.PI);
 for(const q of[-1,1]){hang(13,.46,q*(shelfW/2+.42),1.75,.03,0);hang(13,.46,-W/2+.03,1.75,D/2+q*(SC*.37+.62),Math.PI/2);hang(13,.46,W/2-.03,1.75,D/2+q*1.75,-Math.PI/2)}
 const rug=add(new THREE.PlaneGeometry(2.3,1.9),basic({color:mix(COL[d],'#4a2030',.45)}),0,.004,D/2);rug.rotation.x=-Math.PI/2;const rug2=add(new THREE.PlaneGeometry(2.12,1.72),basic({color:mix(COL[d],'#d9cf91',.35)}),0,.006,D/2);rug2.rotation.x=-Math.PI/2;
 // 四隅と天井
 const put=(n,h,x,z,y=0)=>{const o=new THREE.Sprite(SM[n][0].clone());o.center.set(.5,0);o.scale.set(h*SM[n][1],h,1);o.position.set(x,y,z);room.add(o)},c=W/2-.42;
 for(const[x,z]of[[-1.3,1.3],[1.3,1.3],[-1.3,D-1.3],[1.3,D-1.3]])put('r12',.5,x,z,H-.5);
 const own2={'ことばと歴史':[2,1.5],'人と表現':[11,1.15],'計算とものづくり':[7,1.1],'自然の法則':[10,.95],'いのちと環境':[8,1.05],'社会のしくみ':[6,.95],'中央広場':[9,1]}[d];
 put('r8',1.05,-c,.42);put('r'+own2[0],own2[1],c-.1,.5);put('r4',.62,-c+.1,D-.75);put('r9',.95,c,D-.6);
 const dg=new THREE.Sprite(dogM[12].clone());dg.center.set(.5,.08);dg.scale.set(.5,.5,1);dg.position.set(shelfW/2+(wide?.25:.05),.42,.5);room.add(dg);const stand=new THREE.Sprite(SM.r5[0].clone());stand.center.set(.5,0);stand.scale.set(.46*SM.r5[1],.46,1);stand.position.set(dg.position.x,0,.48);room.add(stand);
 return{s,dog:dg,stand,dogX:dg.position.x,low:Math.min(mainL.length,cap)%cols!==1&&mainL.length>cols,items,W,D,H,x:0,z:D/2,yaw:0,pitch:.05,sel:null}}
// ---- 置物に触れると出る短い話
const hints=createHints({DATA,CON,G,U,shops,topic,signs:[...signs]}),masks=new Map();let hint=null;
// 絵の透明なところは、触れていないことにする
const solid=(m,uv)=>{let d=masks.get(m);if(!d){const c=canvas(48,48,g=>g.drawImage(m.map.image,0,0,48,48));masks.set(m,d=c.getContext('2d').getImageData(0,0,48,48).data)}return d[(clamp((1-uv.y)*48|0,0,47)*48+clamp(uv.x*48|0,0,47))*4+3]>60};
const walledTo=o=>{const dx=o.x-me.x,dy=o.y-me.y,n=Math.ceil(Math.hypot(dx,dy)/.1);for(let i=1;i<n;i++){const k=key(Math.round(me.x+dx*i/n),Math.round(me.y+dy*i/n));if(k!==key(o.x,o.y)&&buildAt.has(k))return true}return false};
const walled=(x,y)=>{const dx=x-me.x,dy=y-me.y,n=Math.ceil(Math.hypot(dx,dy)/.1);for(let i=1;i<n-4;i++)if(buildAt.has(key(Math.round(me.x+dx*i/n),Math.round(me.y+dy*i/n))))return true;return false};
const talkable=p=>p.visible&&(p.userData.say||hints.has(p.userData.n))&&Math.hypot(p.position.x-me.x,p.position.z+me.y)<(p.userData.h>1.5?14:6);
const hitProp=()=>{if(inside||ride||busy||sky3.on())return null;return ray.intersectObjects(props.filter(talkable)).find(h=>solid(h.object.material,h.uv)&&!walled(h.object.position.x,-h.object.position.z))||null};
// 押すキーを使う人には、正面の近くにある置物が答える
const frontProp=()=>{const fx=-Math.sin(me.yaw),fy=Math.cos(me.yaw);let b=null,bd=1.9;for(const p of props){if(!talkable(p))continue;const x=p.position.x-me.x,y=-p.position.z-me.y,d=Math.hypot(x,y);if(d<bd&&(x*fx+y*fy)/d>.8&&!walled(p.position.x,-p.position.z)){b=p;bd=d}}return b};
function hideHint(){if(!hint)return;hint.p.scale.y=hint.p.userData.h;hint=null;$('hint').hidden=true}
function goShop(s){if(s===look)return enter(s);const p=route(Math.round(me.x),Math.round(me.y),(x,y)=>x===s.fx&&y===s.fy);if(p)auto={pts:p,face:s}}
function tellProp(p){hideHint();const q=p.userData.say?p.userData.say():hints.tell(p.userData.n,p.position.x,-p.position.z);if(!q)return;const c=$('hint');c.replaceChildren(el('small',{textContent:q.t}),el('b',{textContent:q.h}),el('p',{textContent:q.p}));if(q.q)c.append(el('p',{textContent:q.q}));
 if(q.go)c.append(btn(q.far?'この店の前へ跳ぶ':'この店まで歩く',()=>{hideHint();q.far?jump(q.go):goShop(q.go)}));c.hidden=false;c.scrollTop=0;$('toast').hidden=true;hint={p,t:0,x:me.x,y:me.y};hintStep(0)}
// 吹き出しを置物の上に置く。離れるか、画面から外れたら閉じる
function hintStep(dt){if(!hint)return;const{p}=hint,c=$('hint');hint.t+=dt;const k=hint.t/.5;p.scale.y=p.userData.h*(k<1&&!calm?1+Math.sin(k*Math.PI*3)*.1*(1-k):1);
 const v=p.position.clone();v.y+=Math.min(p.userData.h,.75);v.project(cam);if(inside||ride||busy||v.z>1||Math.abs(v.x)>1.3||Math.hypot(me.x-hint.x,me.y-hint.y)>1.1){hideHint();return}
 const w=cv.clientWidth,h=cv.clientHeight,x=clamp((v.x+1)/2*w-c.offsetWidth/2,12,w-12-c.offsetWidth),y=clamp((1-v.y)/2*h-c.offsetHeight-8,64,Math.max(64,h-c.offsetHeight-12));c.style.transform=`translate(${Math.round(x)}px,${Math.round(y)}px)`}
// ---- 入力。前後と旋回を1つにまとめる
const keys=new Set(),stick={x:0,y:0,id:null},pad={f:0,t:0,s:0,b:[]};
const KEY={ArrowUp:'f',KeyW:'f',ArrowDown:'b',KeyS:'b',ArrowLeft:'l',KeyA:'l',ArrowRight:'r',KeyD:'r',KeyQ:'sl',KeyE:'sr',ShiftLeft:'run',ShiftRight:'run'};
const sheet=()=>[...document.querySelectorAll('.sheet')].find(s=>!s.hidden);
const closeAll=()=>{if(!$('stall').hidden){$('stall').hidden=true;return true}const s=sheet();if(s){s.hidden=true;view.focus();return true}if(!$('item').hidden){$('item').hidden=true;return true}if(hint){hideHint();return true}return false};
addEventListener('keydown',e=>{if(e.ctrlKey||e.metaKey||e.altKey)return;if(e.code==='Escape'){if(!closeAll()){if(inside)leave();else sky3.up()}return}if(sheet())return;if(!$('stall').hidden){if(e.repeat||!KEY[e.code])return;$('stall').hidden=true;view.focus();caption()}
 if(e.code==='KeyM'){$('bmap').click();return}if(e.code==='KeyF'){if(!e.repeat&&(inside||dog.visible))touchDog();return}const k=KEY[e.code];if(k){e.preventDefault();keys.add(k);if(k!=='run')$('item').hidden=true;return}
 if(e.code==='Enter'&&inside&&!e.target.closest?.('button,a')){e.preventDefault();if(!e.repeat)toggleInfo();return}
 if((e.code==='Enter'||e.code==='Space')&&!e.target.closest?.('button,a')){e.preventDefault();if(!e.repeat)interact()}});
addEventListener('keyup',e=>{const k=KEY[e.code];if(k)keys.delete(k)});addEventListener('blur',()=>{keys.clear();stick.x=stick.y=0});document.addEventListener('visibilitychange',()=>keys.clear());
const touch=()=>document.body.classList.add('touch');if(matchMedia('(pointer:coarse)').matches)touch();addEventListener('touchstart',touch,{once:true,passive:true});
{const s=$('stick'),n=s.firstElementChild,mv=e=>{const r=s.getBoundingClientRect(),dx=(e.clientX-r.left-r.width/2)/46,dy=(e.clientY-r.top-r.height/2)/46,l=Math.max(1,Math.hypot(dx,dy));stick.x=dx/l;stick.y=-dy/l;n.style.transform=`translate(${stick.x*40}px,${-stick.y*40}px)`};
 s.onpointerdown=e=>{if(!$('stall').hidden){$('stall').hidden=true;caption()}stick.id=e.pointerId;s.setPointerCapture(e.pointerId);$('item').hidden=true;mv(e)};s.onpointermove=e=>{if(e.pointerId===stick.id)mv(e)};s.onpointerup=s.onpointercancel=()=>{stick.id=null;stick.x=stick.y=0;n.style.transform=''}}
const dead=v=>Math.abs(v)<.18?0:(v-Math.sign(v)*.18)/.82;let rep=0;
function pollPad(t){pad.f=pad.t=pad.s=0;let g;try{g=[...navigator.getGamepads()].find(p=>p&&p.connected)}catch{return}if(!g)return;
 pad.f=-dead(g.axes[1]||0);pad.t=dead(g.axes[0]||0);pad.look=dead(g.axes[2]||0);const b=g.buttons.map(q=>q.pressed),hit=i=>b[i]&&!pad.b[i];
 const s=$('stall').hidden?sheet()||(sky3.on()&&$('fly')):$('stall');if(s){const l=[...s.querySelectorAll('button')],row=s.id==='skip'?5:2,i=l.indexOf(document.activeElement);let mvx=(b[15]?1:0)-(b[14]?1:0)||Math.round(pad.t),mvy=(b[13]?1:0)-(b[12]?1:0)||-Math.round(pad.f);if((mvx||mvy)&&t>rep){rep=t+190;l[clamp(i<0?1:i+mvx+mvy*row,0,l.length-1)]?.focus()}if(hit(0))document.activeElement?.click();if(hit(1)&&!closeAll())sky3.up();if(hit(3)&&s.id==='fly')$('bmap').click();pad.f=pad.t=0}
 else{if(b[12])pad.f=1;if(b[13])pad.f=-1;if(b[14])pad.t=-1;if(b[15])pad.t=1;if(pad.f||pad.t)$('item').hidden=true;if(hit(0))interact();if(hit(1)&&!closeAll()&&inside)leave();if(hit(2)){if(inside)toggleInfo();else $('bskip').click()};if(hit(3))$('bmap').click()}
 pad.b=b}
const input=()=>{const k=n=>keys.has(n)?1:0;return{f:clamp(k('f')-k('b')+stick.y*1.05+pad.f,-1,1),t:clamp(k('r')-k('l')+Math.sign(stick.x)*Math.max(0,Math.abs(stick.x)-.22)*1.2+pad.t,-1,1),s:k('sr')-k('sl'),run:k('run')}};
// 画面をなぞって見回す・押して選ぶ
let drag=null;const ray=new THREE.Raycaster();
cv.onpointerdown=e=>{view.focus();if(drag)return;drag={id:e.pointerId,x:e.clientX,y:e.clientY,m:0};cv.setPointerCapture(e.pointerId)};
cv.onpointermove=e=>{if(!drag||drag.id!==e.pointerId)return;const dx=e.clientX-drag.x,dy=e.clientY-drag.y;drag.m+=Math.hypot(dx,dy);drag.x=e.clientX;drag.y=e.clientY;if(drag.m>8){const o=inside||me;o.yaw+=dx/cv.clientHeight*2.6;o.pitch=clamp(o.pitch+dy/cv.clientHeight*1.8,-.5,.6);o.free=performance.now();if(!ride)auto=null}};
cv.onpointercancel=()=>drag=null;
const aim=e=>{const r=cv.getBoundingClientRect();ray.setFromCamera(new THREE.Vector2((e.clientX-r.left)/r.width*2-1,1-(e.clientY-r.top)/r.height*2),cam)},hitDog=()=>{const d=inside?inside.dog:dog;return d.visible&&!busy&&ray.intersectObject(d).length>0};
cv.addEventListener('pointermove',e=>{if(drag||e.pointerType==='touch')return;aim(e);cv.style.cursor=!sky3.on()&&hitDog()||hitProp()?'pointer':''});
cv.onpointerup=e=>{const d=drag;drag=null;if(!d||d.m>8||busy)return;aim(e);
 if(!sky3.on()&&hitDog()){touchDog();return}
 if(inside){const h=ray.intersectObjects(inside.items.filter(o=>o.visible))[0];if(h)pick(h.object);else $('item').hidden=true;return}
 if(sky3.on()){const r=cv.getBoundingClientRect();sky3.tap(e.clientX-r.left,e.clientY-r.top,ray.ray);return}
 if(ride)return;const hb=ray.intersectObjects(bal.filter(b=>b.visible&&Math.hypot(b.position.x-me.x,b.position.z+me.y)<3.2)).find(h=>solid(h.object.material,h.uv)&&!walled(h.object.position.x,-h.object.position.z));if(hb){boardAt(bal.indexOf(hb.object));return}if(towerP.visible&&Math.hypot(towerP.position.x-me.x,towerP.position.z+me.y)<3.2&&ray.intersectObject(towerP).some(h=>solid(h.object.material,h.uv))){climbTower();return}const hp=hitProp();const o=ray.ray.origin,v=ray.ray.direction;let hit=null,hd=12;for(const s of builds){const[x,y]=frontPos(s),n=DIR[s.f],den=v.x*n[0]-v.z*n[1];if(den>=0)continue;const k=((x-o.x)*n[0]+(-y-o.z)*-n[1])/den;if(k<=0||k>hd)continue;const px=o.x+v.x*k,pz=o.z+v.z*k,py=o.y+v.y*k,l=Math.abs((px-x)*n[1])+Math.abs((pz+y)*n[0]);if(l<.5&&py>0&&py<1.05){hit=s;hd=k}}
 if(hp&&(!hit||hp.distance<hd)){tellProp(hp.object);return}
 hideHint();if(!hit&&below()){const h=ray.intersectObjects(cellar.stalls.filter(o=>Math.hypot(o.x-me.x,o.y-me.y)<9).flatMap(o=>o.parts))[0],o=h?.object.userData.stall;if(o&&!walledTo(o)){if(o===look)enter(o);else{const p=route(Math.round(me.x),Math.round(me.y),(x,y)=>x===o.x&&Math.abs(y-o.y)===1);if(p)auto={pts:p,face:o}}}return}
 if(hit)goShop(hit)};
// ---- 歩く
const M=.17,open=(x,y)=>path.has(key(Math.round(x),Math.round(y)))&&path.get(key(Math.round(x),Math.round(y)))!=='stairs';
const ok=(x,y)=>open(x-M,y-M)&&open(x+M,y-M)&&open(x-M,y+M)&&open(x+M,y+M)&&Math.hypot(x-fount[0],y-fount[1])>.42;
let auto=null,ride=null,look=null,push=0,busy=false,speed=0,held=0;
function route(ax,ay,goal){const from=new Map([[key(ax,ay),null]]),q=[[ax,ay]];for(const c of q){if(goal(...c)){const o=[];let k=key(...c);while(k){o.push(k.split(',').map(Number));k=from.get(k)}return o.reverse()}for(const[a,b]of DIR){const n=[c[0]+a,c[1]+b],k=key(...n);if(path.has(k)&&path.get(k)!=='stairs'&&!from.has(k)){from.set(k,key(...c));q.push(n)}}}return null}
const yawTo=(x,y)=>Math.atan2(-(x-me.x),(y-me.y));
function follow(dt,v){ // 決まった道のりをたどる
 const p=auto.pts;let mv=v*dt;while(p.length&&mv>0){const[x,y]=p[0],d=Math.hypot(x-me.x,y-me.y);if(d<=mv){me.x=x;me.y=y;p.shift();mv-=d}else{me.x+=(x-me.x)/d*mv;me.y+=(y-me.y)/d*mv;mv=0}}
 const look2=p.length?p[Math.min(1,p.length-1)]:null;if(look2){const a=angle(yawTo(...look2)-me.yaw);if(performance.now()-(me.free||0)>1500)me.yaw+=a*Math.min(1,dt*5);speed=v;return false}
 speed=0;if(auto.face){const f=auto.face,a=angle(yawTo(f.x,f.y)-me.yaw);me.yaw+=a*Math.min(1,dt*7);me.pitch*=1-Math.min(1,dt*6);if(Math.abs(a)>.03)return false}auto=null;return true}
function walk(dt){const i=input(),mv=Math.abs(i.f)>.05||Math.abs(i.s)>.05;
 if(auto&&(mv||Math.abs(i.t)>.1)&&!ride)auto=null;if(auto){follow(dt,ride?1.9:2.3);return i}
 if(ride)return i;
 me.yaw-=i.t*dt*2.1*(.45+.55*Math.abs(i.t));if(pad.look)me.yaw-=pad.look*dt*2.4;
 held=i.f>.6&&Math.abs(i.t)<.3?held+dt:0;const v=1.75*(i.run?1.7:1+Math.min(.4,Math.max(0,held-1.2)*.4)),s=Math.sin(me.yaw),c=Math.cos(me.yaw);
 const dx=(-s*i.f+c*i.s)*v*dt,dy=(c*i.f+s*i.s)*v*dt;let m=0;if(dx&&ok(me.x+dx,me.y)){me.x+=dx;m+=Math.abs(dx)}if(dy&&ok(me.x,me.y+dy)){me.y+=dy;m+=Math.abs(dy)}
 speed=mv?m/dt:0;const want=Math.hypot(dx,dy);
 if(mv&&Math.abs(i.t)<.12&&!drag&&!pad.look&&performance.now()-(me.free||0)>500){const ax=Math.round(me.yaw/(Math.PI/2))*Math.PI/2,a=ax-me.yaw;if(Math.abs(a)<.4&&(!look||m>want*.5)){me.yaw+=a*Math.min(1,dt*2.6);const cx=Math.round(me.x),cy=Math.round(me.y),ns=Math.abs(Math.cos(ax))>.5;const wide=ns?path.has(key(cx+1,cy))||path.has(key(cx-1,cy)):path.has(key(cx,cy+1))||path.has(key(cx,cy-1));if(!wide){const e=(ns?cx-me.x:cy-me.y)*Math.min(1,dt*1.6);if(ns){if(ok(me.x+e,me.y))me.x+=e}else if(ok(me.x,me.y+e))me.y+=e}}me.pitch*=1-Math.min(1,dt*2)}
 i.block=i.f>.4&&m<want*.45;return i}
function findLook(){let b=null,ba=.62;const fx=-Math.sin(me.yaw),fy=Math.cos(me.yaw);for(const s of builds){if(Math.abs(s.fx-me.x)>1.1||Math.abs(s.fy-me.y)>1.1)continue;const[x,y]=frontPos(s),n=DIR[s.f];if((me.x-x)*n[0]+(me.y-y)*n[1]<.1||-(fx*n[0]+fy*n[1])<.72)continue;const d=Math.hypot(x-me.x,y-me.y),a=Math.abs(angle(Math.atan2(-(x-me.x),y-me.y)-me.yaw));if(d<1.35&&a<ba){ba=a;b=s}}if(b)return b;
 // 階段と、地下街の屋台
 const cx=Math.round(me.x),cy=Math.round(me.y);for(const[i,j]of DIR){const x=cx+i,y=cy+j;if(fx*i+fy*j<.8)continue;if(path.get(key(x,y))==='stairs')return stairs.get(key(x,y))||(stairs.set(key(x,y),{special:'stairs',up:below(),x,y,fx:cx,fy:cy,name:below()?'地上への階段':'地下街への階段'}),stairs.get(key(x,y)));if(below()){const o=cellar.stalls.find(o=>o.x===x&&o.y===y);if(o)return o}}
 // 気球と展望塔。両方が近いときは、より正面にある方
 let bi=-1,bd=.75;[...bal,towerP].forEach((b,i)=>{const x=b.position.x-me.x,y=-b.position.z-me.y,d=Math.hypot(x,y),c=(x*fx+y*fy)/d;if(d<1.5&&d>.1&&c>bd){bd=c;bi=i}});if(bi>=0)return balLook[bi]??=bi<bal.length?{special:'balloon',i:bi,name:'気球の乗り場'}:{special:'tower',name:'展望塔'};
 return null}
const balLook=[],stairs=new Map();
// ---- 店に入る・出る
const fade=async(on)=>{$('fade').style.opacity=on?1:0;await sleep(calm?30:230)};
async function enter(s){if(busy||inside)return;if(s.special){if(s.special==='station')toast('散策の出発点の駅です。');else if(s.special==='stairs')await(s.up?climb(s):descend(s));else if(s.special==='balloon')boardAt(s.i);else if(s.special==='tower')climbTower();else if(s.special==='stall'){push=-.4;showStall(s.s)}return}busy=true;auto=null;$('cap').hidden=true;$('guide').hidden=true;keys.delete('f');const[x,y]=frontPos(s),a={x:me.x,y:me.y,yaw:me.yaw},ty=me.yaw+angle(yawTo(x,y)-me.yaw),t0=performance.now();
 const on=fade(1);await new Promise(r=>{zoom=t=>{const k=Math.min(1,(t-t0)/(calm?30:260));me.x=a.x+(x-a.x)*.55*k;me.y=a.y+(y-a.y)*.55*k;me.yaw=a.yaw+(ty-a.yaw)*k;if(k>=1){zoom=null;r()}}});await on;me.x=a.x;me.y=a.y;
 if(!visited.has(s.i)){visited.add(s.i);if(s.ob&&!s.lan)lantern(s)}inside=null;drawInfo(s);size();inside=await buildRoom(s);push=-.5;look=null;save();caption();if(openAt?.s===s){const k=openAt.k;detailP.then(()=>inside?.s===s&&panel?.open({k})).catch(()=>{})}openAt=null;fade(0);busy=false}
async function leave(){if(busy||!inside)return;busy=true;$('item').hidden=true;await fade(1);const s=inside.s;inside=null;drawInfo(null);size();me.x=s.fx;me.y=s.fy;const d=DIR[s.f];{const run=k=>{let n=0;while(n<30&&path.has(key(s.fx+DIR[k][0]*(n+1),s.fy+DIR[k][1]*(n+1))))n++;return n},a=(s.f+1)%4,b=(s.f+3)%4,k=run(a)>=run(b)?a:b;me.yaw=ride?Math.atan2(d[0],-d[1]):Math.atan2(-DIR[k][0],DIR[k][1])}me.pitch=0;me.free=performance.now();push=-.4;stream(20);look=null;lastLook=0;caption();await fade(0);busy=false;if(ride)ride.left=4}
let zoom=null;
function walkRoom(dt){const o=inside,i=input();o.yaw-=i.t*dt*1.9*(.45+.55*Math.abs(i.t));if(pad.look)o.yaw-=pad.look*dt*2.2;const s=Math.sin(o.yaw),c=Math.cos(o.yaw),dx=(-s*i.f+c*i.s)*1.7*dt,dz=(-c*i.f-s*i.s)*1.7*dt,x=clamp(o.x+dx,-o.W/2+.75,o.W/2-.75),z=clamp(o.z+dz,.85,o.D-.4),out=o.z+dz>o.D-.4&&Math.abs(o.x)<.8;speed=Math.hypot(x-o.x,z-o.z)/dt;o.x=x;o.z=z;if(speed>.2)o.pitch*=1-Math.min(1,dt*2);
 push=out?push+dt:Math.min(push+dt,0);if(push>.3){push=0;leave();return}
 ray.setFromCamera(new THREE.Vector2(0,0),cam);let b=null,ba=.3;for(const q of o.items){if(!q.visible)continue;const v=q.position.clone().sub(cam.position).normalize(),a=v.angleTo(ray.ray.direction);if(a<ba){ba=a;b=q}}
 if(b!==o.sel){if(o.sel)o.sel.scale.setScalar(1);o.sel=b;if(b)b.scale.setScalar(1.07)}}
let infoOpen=true,details=null,panel=null;const detailP=fetch('walk-detail.json?v=68cd6e0365').then(r=>r.json()).then(d=>details=d);detailP.catch(()=>{});
function drawInfo(s){const c=$('info');panel=null;c.hidden=!s||!infoOpen;c.dataset.s=s?s.i:'';if(!s)return;const go=()=>{if(c.dataset.s!==String(s.i))return;panel=renderInfo(c,s,details[s.i],{uni:U[s.u],group:G[s.g],CON,STR,toStall,leave,close:toggleInfo,touch:document.body.classList.contains('touch')})};c.replaceChildren(el('p',{textContent:'学科の情報を読み込んでいます。'}));if(details)go();else detailP.then(go).catch(()=>c.replaceChildren(el('p',{textContent:'学科の情報を読み込めませんでした。'})))}
function toggleInfo(){infoOpen=!infoOpen;$('item').hidden=true;if(inside){$('info').hidden=!infoOpen;size();caption()}view.focus()}
function pick(o){const u=o.userData,c=$('item');if(!u.ic)return;if(infoOpen&&panel){panel.open(u);return}const ic=canvas(144,144,g=>{g.imageSmoothingEnabled=false;g.drawImage(u.ic[0],u.ic[1],u.ic[2],u.ic[3],u.ic[3],0,0,144,144)}),x=el('button',{textContent:'棚に戻す'});x.onclick=()=>{c.hidden=true;view.focus()};
 if(u.k!=null){const k=CON[u.k];c.replaceChildren(el('header',{},ic,el('h2',{textContent:k[0]})),el('p',{textContent:k[1]}));if(k[3])c.append(el('p',{},el('b',{textContent:'社会での役立ち'}),k[3]));if(k[4].length)c.append(el('p',{},el('b',{textContent:'活かせる強み'}),k[4].map(t=>STR[t][1]).join('、')));const g=toStall(u.k);if(g){const b=el('button',{textContent:`地下の「${g.name}」の屋台へ`,className:'dive'});b.onclick=g.go;c.append(b)}}
 else{const l=inside.s.all.filter(k=>CON[k][4].includes(u.t)).map(k=>CON[k][0]);c.replaceChildren(el('header',{},ic,el('h2',{textContent:STR[u.t][1]})),el('p',{},el('b',{textContent:'この学科で、この強みを活かせる学び'}),l.join('、')))}
 c.append(x);c.hidden=false;c.scrollTop=0}
function interact(){if(busy||sky3.on())return;if(!$('item').hidden){$('item').hidden=true;return}if(inside){if(inside.sel)pick(inside.sel);return}const s=ride?.stop||look;if(s){enter(s);return}if(hint){hideHint();return}const p=!ride&&frontProp();if(p)tellProp(p)}
// ---- 文字の表示
const KIND={prom:'回遊路',square:'小広場',forum:'中央広場',lane:'通りの奥の道',end:'通りの奥の道',alley:'裏道',stairs:'地下への階段'};
const btn=(t,f,c='')=>{const b=el('button',{textContent:t,className:c});b.onclick=()=>{f();view.focus()};return b};
function caption(){const at=inside?.s||ride?.stop||(look&&!look.special?look:null);$('bmain').href='../'+(at?'?dept='+encodeURIComponent([U[at.u][0],at.fac,at.dep].join('|')):'');const c=$('cap');c.classList.remove('in');const[sm,b]=c.children,a=$('acts');a.replaceChildren();$('wait').hidden=!(ride?.stop&&!inside);
 if(inside){const s=inside.s;sm.textContent=`${U[s.u][1]} ${s.fac}`;b.textContent=s.dep;a.append(btn('学科情報を開く',toggleInfo),btn('店を出る',leave,'go big'));c.hidden=infoOpen;c.classList.add('in');$('pname').textContent=s.dep;$('pdist').textContent='店の中。品物を押すと手に取れます';return}
 if(ride?.stop){const s=ride.stop;sm.textContent=`案内人 ${ride.n}/${ride.all}軒目`;b.textContent=`${U[s.u][1]}の${s.dep}に着きました。`;a.append(btn('店に入る',()=>enter(s),'go big'),btn('次の店へ',()=>ride&&(ride.left=0)));c.hidden=false;return}
 if(!look||ride){c.hidden=true;return}
 if(look.special==='stairs'){sm.textContent=look.up?'地上の街':'活かせる強みから探す';b.textContent=look.name;a.append(btn(look.up?'地上へ上がる':'地下街へ降りる',()=>look&&enter(look),'go'))}
 else if(look.special==='stall'){sm.textContent=cellar.D.halls[look.s.hall].name;b.textContent=look.name;a.append(btn('屋台をのぞく',()=>look&&enter(look),'go'))}
 else if(look.special==='tower'){sm.textContent='街を上から見渡す';b.textContent=look.name;a.append(btn('塔に登る',()=>look&&enter(look),'go'))}
 else if(look.special==='balloon'){sm.textContent='研究分野の系統樹をたどる';b.textContent=look.name;a.append(btn('気球に乗る',()=>look&&enter(look),'go'))}
 else if(look.special){sm.textContent=look.special==='station'?'散策の出発点':'関心から学びを探す';b.textContent=look.name;if(look.special==='fortune')a.append(el('a',{className:'go',href:'../explore/',target:'_blank',rel:'noopener',textContent:'関心占いを開く'}))}
 else{sm.textContent=`${U[look.u][1]} ${look.fac}`;b.textContent=look.dep;a.append(btn('店に入る',()=>look&&enter(look),'go big'))}c.hidden=false}
let lastCell='',lastLook=0,tt;
function toast(s,ms=2800){$('toast').hidden=false;$('toast').firstChild.textContent=s;clearTimeout(tt);tt=setTimeout(()=>$('toast').hidden=true,ms)}
function label(){const cx=Math.round(me.x),cy=Math.round(me.y),q=key(cx,cy);if(q===lastCell)return;lastCell=q;if(sky3.on()){zone=G[distOf(cx,cy).g][2];$('pname').textContent=sky3.place();$('pdist').textContent=sky3.note();return}if(below()){zone='地下街';$('pname').textContent=cellar.hall(cx,cy).name;$('pdist').textContent='地下街';return}const k=path.get(q),n=distOf(cx,cy),g=G[n.g],_=zone=g[2],st=k==='street'||k==='pocket',onSt=cx===DATA.station[0]&&cy<-7&&cy>=DATA.station[1];
 $('pname').textContent=onSt?'駅前通り':st?g[1]:KIND[k];$('pdist').textContent=onSt?'散策の出発点':(k==='pocket'?'ひと息つく場所、':'')+(st?g[2]:g[2]+'のあたり');}
// ---- 大学のスキップタイル
const here=()=>inside?.s||(look&&!look.special?look:below()&&upTo?distOf(upTo[0],upTo[1]):distOf(me.x,me.y)),tileUrl=[2,3].map(i=>`url(${crop('transport',i,200).toDataURL()})`);
async function jump(s){const was=below();busy=true;await fade(1);endFly();inside=null;drawInfo(null);size();$('item').hidden=true;me.x=s.fx;me.y=s.fy;me.yaw=yawTo(s.x,s.y);me.pitch=0;me.free=performance.now();push=-.4;auto=null;placeDog(dp,me);dogDir=null;stream(60);lastCell='';if(was){label();snapSky();upTo=null}look=s;caption();await fade(0);busy=false;save()}
// ---- 気球
// 塔から降りる場所。向いている方角に塔や建物がなく、道が続いている所を近くから選ぶ
function landing(yaw){const[tx,ty]=DATA.tower,a=-Math.sin(yaw),b=Math.cos(yaw);let best=null,bs=-1e9;for(let x=tx-3;x<=tx+3;x++)for(let y=ty-3;y<=ty+3;y++){if(!ok(x,y))continue;let free=0,road=0;for(let d=.25;d<=5;d+=.25){const px=x+a*d,py=y+b*d;if(buildAt.has(key(Math.round(px),Math.round(py)))||Math.hypot(px-tx,py-ty)<.9)break;free=d;if(road>=d-.25&&open(px,py))road=d}
  const ox=x-tx,oy=y-ty,s=free+road*.5+(ox*a+oy*b)*.4-Math.abs(ox*b-oy*a)*.3;if(s>bs){bs=s;best={x,y}}}return best}
let openAt=null;const sky3=createSky({DATA,CON,U,G,shops,distOf,town,basic,tex,canvas,cam,view,me,el,wrap,fit,FONT,clamp,mix,frontPos,COL,calm,image,carts:[4,5,6,7].map(i=>crop('guide_cart',i,200,1)),
 // 犬もかごに乗る
 balloon:(()=>{const c=crop('transport',0,390),g=c.getContext('2d'),w=c.width,h=c.height;g.globalCompositeOperation='destination-over';g.imageSmoothingQuality='high';g.drawImage(IMG.dog,4*256,256,256,256,w*.31,h*.655,w*.38,w*.38);return c})()},
 {land:(s,k)=>touchDown(()=>{moveTo(s.fx,s.fy,yawTo2(s));openAt={s,k};toast(`「${G[s.g][2]}」の界隈、${G[s.g][1]}の通りに降りました。`,4600)}),home:q=>touchDown(()=>moveTo(q.x,q.y,q.yaw)),
 // 塔からは、暗転せずにそのまま地上の視線へ戻る
 landing,front:()=>front(),ground:q=>{endFly();Object.assign(me,q);if(Math.hypot(dp.x-me.x,dp.y-me.y)>1.5){placeDog(dp,me);dogDir=null}me.free=performance.now();push=-.6;lastCell='';look=findLook();caption();save()},note:t=>{$('pdist').textContent=t}});
function climbTower(){if(busy||ride||inside||sky3.on()||below())return;hideHint();auto=null;look=null;keys.clear();caption();flying(true);for(const z in PAPER)loadSky(z);sky3.climb(...DATA.tower,EYE,TILT);$('toast').hidden=true;lastCell=''}
const yawTo2=s=>Math.atan2(s.fx-s.x,s.y-s.fy);
const flying=on=>{for(const n of['bskip','bcart']){$(n).disabled=on;$(n).style.opacity=on?.4:''}document.body.classList.toggle('flying',on)};
async function boardAt(i){if(busy||ride||inside||sky3.on())return;hideHint();auto=null;look=null;keys.clear();bal[i].userData.away=true;dog.visible=false;caption();flying(true);sky3.board(DATA.balloons[i]);$('toast').hidden=true;lastCell=''}
async function touchDown(f){busy=true;await fade(1);sky3.stop();flying(false);for(const b of bal)b.userData.away=false;town.fog.near=6;town.fog.far=24;await f();look=findLook();caption();await fade(0);busy=false;save()}
// 飛んだまま、地図などで別の場所へ移るとき
const endFly=()=>{if(!sky3.on())return;towerP.userData.away=false;sky3.stop();flying(false);for(const b of bal)b.userData.away=false;town.fog.near=6;town.fog.far=24};
const HELP='光るタイルは、同じ分野の学科がある大学です。水色の枠は、近い内容を学ぶ学科がある大学です。踏むと、一番近い学科の店の前へ跳びます。';
$('bskip').onclick=()=>{if(busy||ride)return;const s=here();$('sktitle').textContent=`${U[s.u][1]} ${s.dep}から跳ぶ`;$('skip-help').textContent=HELP;$('tiles').replaceChildren(...U.map((u,i)=>{if(i===s.u)return null;
  const best=l=>l.map(t=>[near(s,t),t]).sort((a,b)=>b[0]-a[0])[0],same=best(shops.filter(t=>t.u===i&&t.g===s.g)),any=best(shops.filter(t=>t.u===i)),hit=same||(any&&any[0]>0?any:null);
  const b=el('button',{textContent:short(i),className:same?'near':hit?'kin':'off',title:hit?hit[1].dep:''});b.style.backgroundImage=tileUrl[same?0:1];b.setAttribute('aria-label',u[1]+(hit?`、${hit[1].dep}へ`:'、近い学科はありません'));
  b.onclick=()=>{if(!hit){$('skip-help').textContent=u[1]+'には、近い内容を学ぶ学科がありません。';return}$('skip').hidden=true;view.focus();jump(hit[1])};return b}).filter(Boolean));keys.clear();$('skip').hidden=false};
// ---- 人力車。店の前で待ち、入っている間は動かない
$('bcart').onclick=()=>{if(busy)return;if(ride){endRide('車を降りました。ここからは歩いてどうぞ。');return}const cur=here().u;$('riders').replaceChildren(...[cur,...U.keys()].filter((u,i,a)=>a.indexOf(u)===i).map(u=>{const n=shops.filter(s=>s.u===u).length;const b=el('button',{textContent:`${U[u][1]}（${n}軒）`});b.onclick=async()=>{$('cart').hidden=true;view.focus();if(inside)await leave();if(below())await climb();const l=new Set(shops.filter(s=>s.u===u));ride={u,l,n:0,all:l.size,stop:null,left:0};look=null;$('bcart').textContent='車を降りる';$('bskip').disabled=true;$('bskip').style.opacity=.4;toast(`${U[u][1]}の${l.size}軒を回ります。`);nextRide()};return b}));keys.clear();$('cart').hidden=false};
function endRide(t){ride=null;auto=null;$('guide').hidden=true;$('bcart').textContent='人力車に乗る';$('bskip').disabled=false;$('bskip').style.opacity='';look=null;caption();toast(t)}
function nextRide(){ride.stop=null;const g=new Map();for(const s of ride.l)if(!g.has(key(s.fx,s.fy)))g.set(key(s.fx,s.fy),s);if(!g.size)return endRide('ひと回りしました。ここからは歩いてどうぞ。');const p=route(Math.round(me.x),Math.round(me.y),(x,y)=>g.has(key(x,y))),e=p.at(-1),s=g.get(key(...e));ride.l.delete(s);ride.to=s;auto={pts:p,face:s};caption()}
function rideStep(dt,i){if(ride.stop){$('guide').hidden=true;ride.left-=sheet()?0:dt;$('wait').firstElementChild.style.width=clamp(ride.left/7*100,0,100)+'%';push=i.f>.5?push+dt:0;if(push>.25){push=0;enter(ride.stop);return}if(ride.left<=0)nextRide()}
 else{$('guide').hidden=!auto?.pts.length;if(!auto){ride.stop=ride.to;ride.n++;ride.left=7;push=0;caption();save()}}}
// ---- 地図
const mc=$('map').querySelector('canvas'),MP=12,MX=Math.min(...xs)-2,MY=Math.max(...ys)+2;mc.width=(Math.max(...xs)-MX+3)*MP;mc.height=(MY-Math.min(...ys)+4)*MP;
function drawMap(){const g=mc.getContext('2d'),q=(c,x,y,p=0)=>{g.fillStyle=c;g.fillRect((x-MX)*MP+p,(MY-y)*MP+p,MP-2*p,MP-2*p)};g.fillStyle='#1f2233';g.fillRect(0,0,mc.width,mc.height);const C={street:'#515369',pocket:'#6f7d5c',prom:'#848fa1',square:'#d9d9cc',forum:'#d9d9cc',alley:'#63b04f',stairs:'#7d309c'};
 for(const[x,y,k]of DATA.paths)q(C[k]||'#454860',x,y);for(const s of shops)q(visited.has(s.i)?'#fff':COL[G[s.g][2]],s.x,s.y,1);
 g.textAlign='center';g.font=`700 20px ${FONT}`;g.lineWidth=5;g.strokeStyle='#1f2233';for(const[n,x,y]of[['ことばと歴史',8,23],['人と表現',31,27],['計算とものづくり',50,26],['社会のしくみ',13,-23],['いのちと環境',30,-25],['自然の法則',49,-21]]){const a=(x-MX)*MP,b=(MY-y)*MP;g.strokeText(n,a,b);g.fillStyle=COL[n];g.fillText(n,a,b)}
 g.font=`700 15px ${FONT}`;for(const[x,y,k]of DATA.paths)if(k==='stairs'){const a=(x-MX+.5)*MP,b=(MY-y+.5)*MP,w=38;g.fillStyle='#7d309c';g.strokeStyle='#fff';g.lineWidth=2;const l=clamp(a-w/2,2,mc.width-w-2);g.fillRect(l,b-11,w,22);g.strokeRect(l,b-11,w,22);g.fillStyle='#fff';g.fillText('階段',l+w/2,b+5)}
 const s=inside?.s,px=s?s.x:me.x,py=s?s.y:me.y;g.save();g.translate((px-MX+.5)*MP,(MY-py+.5)*MP);g.rotate(-me.yaw);g.fillStyle='#a13567';g.strokeStyle='#fff';g.lineWidth=3;g.beginPath();g.moveTo(0,-17);g.lineTo(12,12);g.lineTo(0,5);g.lineTo(-12,12);g.closePath();g.fill();g.stroke();g.restore()}
// 地下街の屋台の絵。窓に、いちばん多くの学科にある学びのアイコンを飾る
const stallPic=async ks=>{const k=ks.find(k=>CON[k][2].some(c=>DATA.kicon[c])),ic=k==null?null:await conIcon(k),s=crop('landmarks',2,208);return canvas(s.width,s.height,(g,w,h)=>{g.fillStyle='#3a2a4a';g.fillRect(w*.15,h*.4,w*.7,h*.32);if(ic){g.imageSmoothingEnabled=false;g.drawImage(ic[0],ic[1],ic[2],ic[3],ic[3],w*.5-h*.16,h*.42,h*.32,h*.32)}g.drawImage(s,0,0)})};
// 地下街。最初に使うときに読み、建てる
let cellar=null,cellarP=null;const loadCellar=()=>cellarP??=(async()=>{const[D,brick]=await Promise.all([bunchP,image('art/brick.webp')]);skies['地下街']=skyTex(await image('art/sky_under.webp'));
 const c=await buildCellar(D,{town,basic,tex,canvas,crop,floor,T,path,buildAt,prop,props,gates,gateArt,STR,mix,wrap,fit,FONT,key,sides,symmetric,conIcon,CON,strIcon,image,brick});c.D=D;return cellar=c})().catch(e=>{cellarP=null;throw e});
const below=()=>!!cellar&&!inside&&cellar.has(me.x,me.y);
const showStall=(s,visit,k)=>{const b=below()&&fromShop;keys.clear();hideHint();$('cap').hidden=true;openStall($('stall'),s,{k,from:b||null,back:b?{name:`${U[b.u][1]} ${b.dep.replace('（学科区分なし）','')}`,go:()=>climb()}:null,CON,STR,U,shops,visit,close:()=>{view.focus();caption()},jump:async(q,k)=>{$('map').hidden=true;view.focus();if(busy)return;if(ride)endRide('車を降りました。');infoOpen=true;await jump(q);await enter(q);toast(`「${G[q.g][2]}」の界隈、${G[q.g][1]}の通りにある店です。`,4600);await detailP.catch(()=>{});if(inside?.s===q)panel?.open({k})}})};
// 場面が大きく変わるときは、遠景と霞をすぐ切り替える
const snapSky=()=>{const z=skies[zone]?zone:'中央広場';sky.material.map=skies[z];skyNow=z;skyNext=null;sky2.visible=false;town.fog.color.copy(TINT[zone])};
let upTo=null; // 地上へ戻るときの場所 [x,y,向き]。店の中から降りたら、その店の前
let fromShop=null;const markUp=()=>{if(!below())fromShop=inside?.s||null;if(!below())upTo=inside?[inside.s.fx,inside.s.fy,Math.atan2(inside.s.fx-inside.s.x,inside.s.y-inside.s.fy)]:[Math.round(me.x),Math.round(me.y),me.yaw]};
async function moveTo(x,y,yaw){const was=below();me.x=x;me.y=y;me.yaw=yaw;me.pitch=0;me.free=performance.now();push=-.6;auto=null;look=null;placeDog(dp,me);dogDir=null;stream(60);lastCell='';label();if(was!==below())snapSky()}
async function descend(s){if(busy)return;busy=true;await fade(1);if(inside){upTo=null;markUp();const u=upTo;outOfShop();me.x=u[0];me.y=u[1]}try{await loadCellar();const d=cellar.down(s.x,s.y);markUp();const[x,y]=d.to;await moveTo(x,y,Math.atan2(d.stair[0]-x>0?1:d.stair[0]-x<0?-1:0,y-d.stair[1]));caption();toast('地下街です。間に下がる札は、隣どうしの屋台に共通する強みです。',4600)}catch(e){console.error(e);toast('地下街を読み込めませんでした。もう一度お試しください。')}await fade(0);busy=false;save()}
async function climb(s){if(busy&&s)return;busy=true;await fade(1);const u=s&&cellar.up(s.x,s.y),n=u&&DIR.map(([a,b])=>[u[0]+a,u[1]+b]).filter(([x,y])=>path.has(key(x,y))&&path.get(key(x,y))!=='stairs')[0],go=n?[...n,Math.atan2(u[0]-n[0],n[1]-u[1])]:upTo||[DATA.station[0],DATA.station[1],0];upTo=null;await moveTo(...go);look=findLook();caption();await fade(0);busy=false;save()}
const outOfShop=()=>{inside=null;drawInfo(null);size();$('item').hidden=true};
// 屋台の前へ移る。k があれば、その学びを開いて見せる
const visitStall=async(i,k)=>{if(busy)return;busy=true;await fade(1);try{await loadCellar();markUp();const o=cellar.stalls[i];if(inside)outOfShop();await moveTo(o.x,o.y-1,0);look=findLook();caption();if(k!=null)showStall(o.s,null,k)}catch(e){console.error(e);toast('地下街を読み込めませんでした。もう一度お試しください。')}await fade(0);busy=false;save()};
// 学び → 屋台。店の中からも使うので、並びだけ先に読んでおく
let stallOf=new Map();const bunchP=fetch('under.json?v=68cd6e0365').then(r=>r.json()).then(D=>{D.stalls.forEach((s,i)=>s.cards.flat().forEach(k=>stallOf.set(k,i)));return D});bunchP.catch(()=>{});
const toStall=k=>{const i=stallOf.get(k);return i==null?null:{name:bunch.stalls[i].name,go:()=>{if(ride)endRide('車を降りました。');visitStall(i,k)}}};let bunch=null;bunchP.then(D=>bunch=D).catch(()=>{});
const drawTown=async()=>{const b=$('under');try{await loadCellar()}catch(e){b.textContent='地下街を読み込めませんでした。もう一度「地下」を押してください。';console.error(e);return}
 const D=cellar.D;if(!b.children.length)drawUnder(b,D,{STR,stallPic,open:s=>showStall(s,ride||!below()?null:async()=>{$('map').hidden=true;view.focus();await visitStall(D.stalls.indexOf(s))})});
 const n=below()?cellar.stalls.map(o=>[Math.hypot(o.x-me.x,o.y-me.y),o]).sort((a,b)=>a[0]-b[0])[0][1]:null;b.querySelectorAll('.stall').forEach(e=>{const on=e.dataset.name===n?.name;e.classList.toggle('now',on);if(on){e.setAttribute('aria-current','location');e.scrollIntoView({block:'center'})}else e.removeAttribute('aria-current')})};
const layer=down=>{const m=$('map');$('mup').setAttribute('aria-pressed',!down);$('mdown').setAttribute('aria-pressed',down);mc.hidden=down;$('under').hidden=!down;$('stall').hidden=true;if(down)drawTown();m.querySelector('p').textContent=down?'屋台を押すと、中身を見られます。隣り合う屋台は、間の絵の強みを共有します。強みを押すと、活かせる屋台が灯ります。':'道を押すと、そこへ移ります。紫の印は、地下街への階段です。白い店は、もう入った店です。'};
$('mup').onclick=()=>layer(false);$('mdown').onclick=()=>layer(true);$('bmap').onclick=()=>{keys.clear();$('map').hidden=false;drawMap();layer(below())};
mc.onclick=async e=>{if(busy)return;if(ride)endRide('車を降りました。');const r=mc.getBoundingClientRect(),x=(e.clientX-r.left)/r.width*mc.width/MP+MX-.5,y=MY+.5-(e.clientY-r.top)/r.height*mc.height/MP;const c=DATA.paths.filter(p=>p[2]!=='stairs').map(p=>[Math.hypot(p[0]-x,p[1]-y),p]).sort((a,b)=>a[0]-b[0])[0];if(c[0]>2)return;const[a,b]=c[1],d=DIR.find(([i,j])=>path.has(key(a+i,b+j)));$('map').hidden=true;view.focus();await jump({x:a+d[0],y:b+d[1],fx:a,fy:b,special:1});look=null;caption()};
document.querySelectorAll('[data-close]').forEach(b=>b.onclick=()=>{b.closest('.sheet').hidden=true;view.focus()});
// ---- 毎フレーム
// 店内の犬は、画面の幅に入る位置に座らせる。棚が下まで埋まっていて幅も狭いときは、台から降りて手前へ
let dogY=.42;function seatDog(o){const half=Math.tan(cam.fov*Math.PI/360)*cam.aspect,fit=half*(o.D/2-.5)-.32,down=o.low&&fit<o.dogX;dogY=down?0:.42;o.dog.position.z=down?1.15:.5;o.dog.position.x=Math.min(o.dogX,down?half*(o.D/2-1.15)-.28:fit);o.stand.visible=!down;o.stand.position.x=o.dog.position.x}
let bobT=0;
// 視線の上向き加減。店の前でも変えない（急に動くと酔いやすい）
const TILT=.09,EYE=.31;
function size(){const w=view.clientWidth,h=view.clientHeight;R.setPixelRatio(Math.min(devicePixelRatio,quality));R.setSize(w,h,false);cam.aspect=w/h;cam.fov=clamp(2*Math.atan(Math.tan(31*Math.PI/180)/cam.aspect)*180/Math.PI,56,86);cam.updateProjectionMatrix();sky3.lens()}
new ResizeObserver(size).observe(view);size();
// 界隈ごとの霞の色と遠景
const TINT={'ことばと歴史':['#ffe2c8','#8a4f7a'],'人と表現':['#ffd6f4','#8a4596'],'計算とものづくり':['#c9d2ff','#4f4a9a'],'自然の法則':['#b9dcff','#3f5a9c'],'いのちと環境':['#e2ffd6','#5f5f94'],'社会のしくみ':['#ffe9b8','#94546a'],'中央広場':['#ffffff','#6a3f8e'],'地下街':['#ffffff','#2c1c46']};for(const k in TINT)TINT[k]=new THREE.Color(TINT[k][1]);let zone='中央広場';
const loadSky=z=>{if(skies[z]===undefined){skies[z]=null;image(`art/sky_${PAPER[z]}.webp`).then(i=>skies[z]=skyTex(i)).catch(()=>{})}};
// 遠景に使う界隈。塔の上と中央広場では、正面に見えている界隈にする
let ahead='中央広場',aheadT=0;const skyZone=dt=>{const tw=sky3.state()?.phase==='tower';if(!tw&&(sky3.on()||zone!=='中央広場'))return zone;if((aheadT-=dt)<0){aheadT=.25;front()}return ahead};
// 塔から見て正面の左右20度に入る店を近いほど重く数え、いちばん多い界隈と通りを選ぶ。境目でちらつかないよう、いまの界隈を少し優先する
function front(){const z=new Map(),g=new Map();for(const s of shops){if(G[s.g][2]==='中央広場')continue;const x=s.x-DATA.tower[0],y=s.y-DATA.tower[1],w=1-Math.abs(angle(Math.atan2(-x,y)-me.yaw))/.35;if(w<=0)continue;const v=w/Math.sqrt(Math.hypot(x,y)+1),n=G[s.g][2];z.set(n,(z.get(n)||0)+v);g.set(s.g,(g.get(s.g)||0)+v)}
 const top=(m,f)=>[...m].sort((a,b)=>f(b)-f(a))[0]?.[0];ahead=top(z,([n,v])=>n===ahead?v*1.25:v)||ahead;const st=top(new Map([...g].filter(([i])=>G[i][2]===ahead)),([,v])=>v);return st??G.findIndex(q=>q[2]===ahead)}
function skyStep(dt){const zone=skyZone(dt);town.fog.color.lerp(TINT[zone],Math.min(1,dt*.9));if(skyNext){sky2.material.opacity=Math.min(1,sky2.material.opacity+dt/(calm?.1:sky3.on()?.7:1.2));if(sky2.material.opacity>=1){sky.material.map=sky2.material.map;skyNow=skyNext;skyNext=null;sky2.visible=false}return}
 if(zone===skyNow)return;const t=skies[zone];if(t===undefined)loadSky(zone);else if(t){skyNext=zone;sky2.material.map=t;sky2.material.opacity=0;sky2.visible=true}}
function dogStep(dt,t){stepDog(dp,me,speed,!!look,open,dt);const v=dogView(dp,me.x,me.y,dogDir),a=Math.abs(v),side=v<0?1:0,f=dp.step|0,on=dp.moving||dp.turning||dp.v>.2;
 if(v!==dogDir){dogDir=v;dogWide=dogB?.9:.76}dogWide+=(1-dogWide)*Math.min(1,dt*9);
 let m;if(!on&&a===4&&dp.idle>.35){const s=[...signs.keys()].some(q=>{const[x,y]=q.split(',');return Math.abs(x-me.x)+Math.abs(y-me.y)<1.6});const z=dp.idle%7;m=dogB&&dp.idle<.62?dogB[13][0]:s&&dp.idle<4?dogA[13][0]:dp.idle>18?dogA[15][0]:dogB&&dp.idle>3&&z>3&&z<4.3?dogB[14][dp.idle%14<7?0:1]:dogB&&dp.idle>3&&z>5.4&&z<6.6?dogB[15][0]:dogA[12][0]}
 else if(dogB)m=on?[dogA[f%4],dogB[f%4],dogA[4+f%4],dogB[4+f%4],dogA[8+f%4]][a][side]:dogB[8+a][side];
 else m=dogA[[0,0,4,8,8][a]+(on?f%4:0)][side];
 const p=petStep(dt,{x:dp.x,z:-dp.y},.24);if(p){m=dogA[p.f][0];dogWide=1;dp.idle=.4}
 dog.material=m;dog.scale.set(.24*dogWide,.24,1);dog.position.set(dp.x,p?.y||0,-dp.y);dog.visible=!ride&&Math.hypot(dp.x-me.x,dp.y-me.y)>.3}
function tick(dt,t){pollPad(t);zoom?.(t);const stop=busy||!!sheet()||!$('stall').hidden;
 if(sky3.on()){speed=0}else if(!stop){if(inside)walkRoom(dt);else{const i=walk(dt);if(ride)rideStep(dt,i);else{const l=findLook();if(l!==look){look=l;caption()}push=look&&i.block?push+dt:Math.min(push+dt,0);if(push>.22&&look){push=0;enter(look)}}}}else speed=0;
 bobT+=dt*speed*7;const bob=calm?0:Math.sin(bobT)*.006*Math.min(1,speed);
 if(inside){seatDog(inside);const g=inside.dog,p=petStep(dt,{x:g.position.x,y:dogY,z:g.position.z},.5);g.material=dogA[p?p.f:12][0];g.position.y=dogY+(p?.y||0);cam.position.set(inside.x,1.32+bob*2,inside.z);cam.rotation.set(inside.pitch,inside.yaw,0);R.render(room,cam);hintStep(dt);return}
 if(sky3.on()&&!sheet()){const up=sky3.step(dt,t,input(),pad.look);if(!sky3.on())return;const tw=sky3.state().phase==='tower';towerP.userData.away=!!sky3.state().over;if(tw){stream(4,18);rim()}label();skyStep(dt);const f=town.fog;f.near=6+up*26;f.far=24+up*62;sky.position.set(me.x,SKYY+cam.position.y*.12,-me.y);sky2.position.copy(sky.position);for(const p of props){const d=Math.hypot(p.position.x-me.x,p.position.z+me.y);p.visible=!p.userData.away&&d<(p.userData.h>=.6?26:tw?16:9)}for(const g of gates)g.visible=Math.hypot(g.position.x-me.x,g.position.z+me.y)<(tw?40:24);R.render(town,cam);return}
 if(sky3.on()){R.render(town,cam);return}
 label();skyStep(dt);stream();rim();dogStep(dt,t);const eye=ride?.36:EYE;cam.position.set(me.x,eye+bob,-me.y);cam.rotation.set(me.pitch+TILT,me.yaw,0);sky.position.set(me.x,SKYY,-me.y);sky2.position.copy(sky.position);
 for(const p of props){const d=Math.hypot(p.position.x-me.x,p.position.z+me.y);p.visible=d<p.userData.far&&d>(p.userData.near??Math.max(.34,p.scale.y*.55))}for(const g of gates)g.visible=Math.hypot(g.position.x-me.x,g.position.z+me.y)<16;bal.forEach(b=>b.position.y=.06+Math.sin(t/900+b.userData.b)*.04);
 if(!$('guide').hidden)drawGuide(t,1);if(t-saved>4000&&speed)save();R.render(town,cam);hintStep(dt)}
stream(90);label();caption();tick(.016,performance.now());$('load').remove();view.focus();
toast(matchMedia('(pointer:coarse)').matches?'左下のスティックで歩きます。画面をなぞると見回せます。':'矢印キーかWASDを押している間、歩きます。画面をなぞると見回せます。',5200);
let last=performance.now();R.setAnimationLoop(t=>{const raw=t-last;last=t;if(raw>40&&raw<400&&!busy){if(++slow>45&&quality>1){quality=quality>1.5?1.5:1;slow=0;size()}}else slow=Math.max(0,slow-1);tick(Math.min(.05,Math.max(.001,raw/1000)),t)});
window.__walk={cam,U,streets:DATA.streets,path,below,loadCellar,descend,climb,cellar:()=>cellar,zone:()=>[zone,skyNow],propAt:p=>{const v=p.position.clone();v.y+=p.userData.h*.35;v.project(cam);return[(v.x+1)/2*cv.clientWidth,(1-v.y)/2*cv.clientHeight,v.z]},hints,props,tellProp,pet,dp,dogAt:()=>{const v=(inside?inside.dog:dog).position.clone();v.y+=inside?.2:.1;v.project(cam);return[(v.x+1)/2*cv.clientWidth,(1-v.y)/2*cv.clientHeight]},toggleInfo,me,shops,jump,enter,leave,look:()=>look,inside:()=>inside,ride:()=>ride,info:()=>R.info.render,pick,signs,sky:sky3,boardAt};
}
main().catch(e=>{const m=$('loadmsg');if(m)m.textContent='街を開けませんでした。ページを読み込み直してください。（'+e.message+'）';throw e});
