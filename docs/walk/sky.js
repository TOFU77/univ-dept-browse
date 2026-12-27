// 街の上から見る2つの場所。
// 気球: KAKENの系統樹（大区分・中区分・小区分）を枝分かれにたどって、学べる店の前に降りる
// 展望塔: 気球より少し低い所に立ち、画面をなぞって街を見渡す
import * as THREE from 'three';
export function createSky(k,cb){
const{DATA,CON,U,G,shops,distOf,town,basic,tex,canvas,cam,view,me,el,wrap,fit,FONT,clamp,mix,frontPos,COL,calm,image,balloon}=k;
const box=document.getElementById('fly'),TR=DATA.tree;
// 小区分 → 学べる店 → その店の学び
const has=new Map();for(const s of shops)for(const c of s.all)for(const f of CON[c][2]){const m=has.get(f)||has.set(f,new Map()).get(f);if(!m.has(s))m.set(s,[]);m.get(s).push(c)}
const node=(lv,name,icon,kids,up,fields)=>({lv,name,icon,kids,up,set:new Set(fields.flatMap(f=>[...has.get(f)?.keys()||[]]))});
const root=node(0,'研究分野の空',null,[],null,[]);
for(const[name,icon,mids]of TR.L){const l=node(1,name,icon,[],root,mids.flatMap(m=>TR.M[m][1]));root.kids.push(l);
 for(const m of mids){const[n,fs]=TR.M[m],q=node(2,n,fs[0],[],l,fs);l.kids.push(q);q.kids=fs.map(f=>Object.assign(node(3,DATA.fields[f],f,[],q,[f]),{f}))}}
const ALT=[17,14,11,8.5],xs=shops.map(s=>s.x),ys=shops.map(s=>s.y),lim=[Math.min(...xs),Math.max(...xs),Math.min(...ys)-8,Math.max(...ys)];
// ---- 空に出すもの
const grp=new THREE.Group();grp.visible=false;town.add(grp);
const sprite=(c,o={})=>new THREE.Sprite(new THREE.SpriteMaterial({map:tex(c),fog:false,...o}));
const ship=sprite(balloon,{alphaTest:.35}),SH=2.7;ship.center.set(.5,0);ship.scale.set(SH*balloon.width/balloon.height,SH,1);ship.renderOrder=4;grp.add(ship);
const shade=new THREE.Mesh(new THREE.CircleGeometry(.75,20).rotateX(-Math.PI/2),basic({color:'#1a1030',transparent:true,opacity:.34,depthTest:false,fog:false}));shade.renderOrder=1;grp.add(shade);
// 学べる店に立つ光の柱
const ray=canvas(32,128,g=>{const a=g.createLinearGradient(0,0,0,128);a.addColorStop(0,'#fff0');a.addColorStop(.55,'#fff8');a.addColorStop(1,'#fff');g.fillStyle=a;g.fillRect(0,0,32,128);g.globalCompositeOperation='destination-in';const b=g.createLinearGradient(0,0,32,0);b.addColorStop(0,'#fff0');b.addColorStop(.5,'#fff');b.addColorStop(1,'#fff0');g.fillStyle=b;g.fillRect(0,0,32,128)});
const one=new THREE.PlaneGeometry(.7,3.4).translate(0,2,0),two=one.clone().rotateY(Math.PI/2),cross=new THREE.BufferGeometry();
for(const n of['position','uv'])cross.setAttribute(n,new THREE.Float32BufferAttribute([...one.attributes[n].array,...two.attributes[n].array],n==='uv'?2:3));cross.setIndex([...one.index.array,...[...two.index.array].map(i=>i+4)]);
const beams=new THREE.InstancedMesh(cross,basic({map:tex(ray),color:'#ffe9a0',transparent:true,blending:THREE.AdditiveBlending,depthWrite:false,side:THREE.DoubleSide,fog:false}),shops.length),dm=new THREE.Object3D();beams.frustumCulled=false;beams.count=0;beams.renderOrder=2;grp.add(beams);
// 界隈の名前。どこの上を飛んでいるか分かるように、いつも出しておく
const names=[],zones=new Map();for(const s of shops){const z=G[s.g][2];(zones.get(z)||zones.set(z,[]).get(z)).push(s)}
for(const[z,l]of zones){const c=canvas(512,96,g=>{g.font=`700 58px ${FONT}`;g.textAlign='center';g.lineWidth=14;g.lineJoin='round';g.strokeStyle='#1f2233';fit(g,z,480,58);g.strokeText(z,256,68);g.fillStyle=mix(COL[z],'#ffffff',.45);g.fillText(z,256,68)}),o=sprite(c,{depthTest:false});o.scale.set(6.4,1.2,1);o.position.set(l.reduce((a,s)=>a+s.x,0)/l.length,2.6,-l.reduce((a,s)=>a+s.y,0)/l.length);o.renderOrder=3;grp.add(o);names.push([z,o])}
// 塔は低いので、界隈の名前は小さくして屋根の上に置く
const nameAt=at=>{for(const[z,o]of names){const w=at?4*Math.min(1,Math.hypot(o.position.x-at.x,o.position.z+at.y)/16):6.4;o.visible=!at||z!=='中央広場';o.position.y=at?3.3:2.6;o.scale.set(w,w*.1875,1)}};
// 枝の先の札。その分野を学ぶ店がいちばん多い通りの上に浮かべる
let tags=[];const sheets={},sheetOf=n=>sheets[n]??=image(`../assets/kaken-icons/kakenhi_icons_0${n}.png`);
function placeTags(n){for(const t of tags){grp.remove(t.o);t.o.material.map.dispose();t.o.material.dispose()}tags=[];const used=new Set(),kids=n.kids.filter(q=>q.set.size).sort((a,b)=>b.set.size-a.set.size);
 for(const q of kids){const m=new Map();for(const s of q.set)m.set(s.g,[...(m.get(s.g)||[]),s]);const r=[...m].sort((a,b)=>b[1].length-a[1].length),[g,l]=r.find(([g])=>!used.has(g))||r[0];used.add(g);
  const x=l.reduce((a,s)=>a+s.x,0)/l.length,y=l.reduce((a,s)=>a+s.y,0)/l.length+(r[0][0]!==g&&used.has(g)?0:0),c=canvas(208,200),o=sprite(c,{depthTest:false});o.position.set(x,3.1,-y);o.renderOrder=5;o.center.set(.5,0);grp.add(o);tags.push({o,q,x,y});
  const paint=ic=>{const g=c.getContext('2d');g.clearRect(0,0,208,200);g.fillStyle='#252945';g.fillRect(52,0,104,104);g.fillStyle='#d9cf91';g.fillRect(55,3,98,98);if(ic){g.imageSmoothingEnabled=false;g.drawImage(ic[0],ic[1],ic[2],96,96,58,6,92,92)}g.textAlign='center';let z=30,L;do{g.font=`700 ${z}px ${FONT}`;L=wrap(g,q.name,196,3)}while(L.length>(z>27?1:2)&&--z>23);const h=L.length*z*1.14+10;g.fillStyle='#252945';g.fillRect(0,102,208,h);g.fillStyle='#fff';L.forEach((t,i)=>g.fillText(t,104,102+z+i*z*1.14));o.material.map.needsUpdate=true};
  paint();const i=DATA.kicon[q.icon];if(i)sheetOf(i[0]).then(im=>paint([im,i[1],i[2]])).catch(()=>{})}}
function light(set,only){let i=0;for(const s of set){const[x,y]=frontPos(s,-.35),k=only&&s!==only?.55:1;dm.position.set(x,0,-y);dm.scale.set(k*(only===s?1.7:1),k*(only===s?1.3:1),k*(only===s?1.7:1));dm.updateMatrix();beams.setMatrixAt(i++,dm.matrix)}beams.count=i;beams.material.opacity=clamp(1.25-i/220,.34,1);beams.instanceMatrix.needsUpdate=true}
// ---- 展望塔のてっぺんの手すり
const HIGH=3.4,DOWN=-.2,rail=new THREE.Group();rail.visible=false;town.add(rail);
{const c=canvas(64,96,g=>{const b=(x,y,w,h,c)=>{g.fillStyle='#252945';g.fillRect(x-3,y-3,w+6,h+6);g.fillStyle=c;g.fillRect(x,y,w,h)};b(24,14,16,70,'#9a93bd');b(19,40,26,18,'#b3acd2');g.fillStyle='#d6d0ee';g.fillRect(26,16,4,66);b(-6,3,76,12,'#c4bde0');b(-6,82,76,11,'#8780ab')}),t=tex(c,1);t.repeat.set(26,1);
 const bars=new THREE.Mesh(new THREE.CylinderGeometry(1,1,.46,52,1,true),basic({map:t,color:'#cfc8e6',alphaTest:.5,side:THREE.DoubleSide,fog:false})),top=new THREE.Mesh(new THREE.TorusGeometry(1,.028,6,52).rotateX(Math.PI/2),basic({color:'#9a93bd',fog:false}));top.position.y=.24;rail.add(bars,top)}
// ---- 空の人力車。上から見ているときだけ、大きな通りをときどき走る
const ways=new Map(DATA.paths.filter(p=>['prom','street','pocket','square','forum'].includes(p[2])).map(p=>[p[0]+','+p[1],p[2]]));
// ある場所から、離れた回遊路までの道のり
function trip(x,y){const from=new Map([[x+','+y,null]]),q=[[x,y,0]],far=[];for(const[a,b,d]of q){if(d>=22&&d<=60&&ways.get(a+','+b)==='prom')far.push(a+','+b);if(d<60)for(const[i,j]of[[1,0],[0,1],[-1,0],[0,-1]]){const n=(a+i)+','+(b+j);if(ways.has(n)&&!from.has(n)){from.set(n,a+','+b);q.push([a+i,b+j,d+1])}}}
 let c=far[Math.random()*far.length|0];const o=[];while(c){o.push(c.split(',').map(Number));c=from.get(c)}return o.reverse()}
const flip=c=>canvas(c.width,c.height,(g,w)=>{g.translate(w,0);g.scale(-1,1);g.drawImage(c,0,0)}),frames=k.carts.map(c=>[tex(c),tex(flip(c))]),CH=.48;
const carts=calm?[]:[0,1].map(i=>{const o=sprite(k.carts[0],{transparent:true,alphaTest:.05,depthWrite:false});o.center.set(.5,.04);o.scale.set(CH*k.carts[0].width/k.carts[0].height,CH,1);o.visible=false;o.renderOrder=1;grp.add(o);return{o,wait:1.5+i*11,on:false,face:0}});
const spot=(c,s)=>{const i=Math.min(s|0,c.way.length-2),a=c.way[i],b=c.way[i+1],t=Math.min(1,s-i);return[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t]};
function runCarts(dt,t){for(const c of carts){
 if(!c.on){c.wait-=dt;if(c.wait>0)continue;
  // いま見えている道から走り出す。回遊路が見えないときは、通りから
  const see=k=>[...ways].filter(([,n])=>n===k).map(([q])=>q.split(',').map(Number)).filter(([x,y])=>{const p=screen(x,.5,y);return p&&p[0]>0&&p[0]<view.clientWidth&&p[1]>60&&p[1]<view.clientHeight-box.offsetHeight-24});
  let l=see('prom');if(l.length<8)l=see('street');c.way=l.length?trip(...l[Math.random()*l.length|0]):[];if(c.way.length<2){c.wait=2;continue}c.s=0;c.len=c.way.length-1;c.on=true}
 c.s+=dt*3.2;const[x,y]=spot(c,c.s),[x2,y2]=spot(c,c.s+.8),a=screen(x,.3,y),b=screen(x2,.3,y2);if(a&&b&&Math.abs(b[0]-a[0])>1.5)c.face=b[0]>a[0]?0:1;
 c.o.visible=true;c.o.position.set(x,.02+Math.abs(Math.sin(t/110))*.012,-y);c.o.material.map=frames[(t/110|0)%4][c.face];c.o.material.opacity=clamp(Math.min(c.s,c.len-c.s)/2,0,1);
 if(c.s>c.len){c.on=c.o.visible=false;c.wait=7+Math.random()*12}}}
// ---- 動き
let f=null; // {phase, node, shop, alt, goal:[x,y], from:{x,y,yaw}, spot}
const fwd=()=>[-Math.sin(me.yaw),Math.cos(me.yaw)];
// 見せたい場所が画面の真ん中に来る位置まで流れる
const drift=(x,y,alt)=>{const[a,b]=fwd(),d=alt*.8;f.goal=[clamp(x-a*d,lim[0]-9,lim[1]+9),clamp(y-b*d,lim[2]-9,lim[3]+9)]};
const middle=l=>{let b=null,m=-1;for(const s of l){let n=0;for(const t of l)if(Math.abs(t.x-s.x)+Math.abs(t.y-s.y)<9)n++;if(n>m){m=n;b=s}}return b};
function go(n){f.node=n;f.shop=null;f.moreShops=false;f.want=ALT[n.lv];placeTags(n);light(n.lv?n.set:[]);if(n.lv){const m=middle([...n.set]);drift(m.x,m.y,f.want)}else drift((lim[0]+lim[1])/2,(lim[2]+lim[3])/2,f.want);draw()}
function choose(s){f.shop=s;light(f.node.set,s);drift(s.x,s.y,f.want);draw()}
const icon=c=>{const i=DATA.kicon[c],e=el('i');if(i)e.style.cssText=`background-image:url(../assets/kaken-icons/kakenhi_icons_0${i[0]}.png);background-position:-${i[1]/3}px -${i[2]/3}px`;return e};
const button=(t,fn,c='')=>{const b=el('button',{className:c});b.append(...[t].flat());b.onclick=()=>{fn();if(!box.contains(document.activeElement)||!box.querySelector(':focus'))view.focus()};return b};
const short=s=>s.dep.replace('（学科区分なし）','')||s.fac;
function draw(){const n=f.node,h=el('header'),b=el('div',{className:'kids'}),t=el('div');if(n.icon)h.append(icon(n.icon));
 const trail=[];for(let q=n.up;q&&q.lv;q=q.up)trail.unshift(q.name);t.append(el('small',{textContent:n.lv?trail.join('、')||'研究分野':'KAKENの分野からたどる'}),el('b',{textContent:n.lv?n.name:'どの分野の空へ行きますか。'}));h.append(t);
 if(n.up)h.append(button('高く上がる',()=>go(n.up)));h.append(button('降りる',home));box.replaceChildren(h);
 if(f.shop){const s=f.shop,l=[...new Set(has.get(n.f).get(s).map(c=>CON[c][0]))];box.append(el('p',{},el('b',{textContent:`${U[s.u][1]} ${short(s)}`}),`${G[s.g][1]}の通り。この分野の学びは「${l.slice(0,3).join('」「')}」${l.length>3?`など${l.length}つ`:''}。`));b.append(button('この店の前へ降りる',()=>land(s,has.get(n.f).get(s)[0]),'go'),button('ほかの店を見る',()=>{f.shop=null;light(n.set);draw()}))}
 else if(n.lv<3)b.append(...n.kids.filter(q=>q.set.size).map(q=>button([icon(q.icon),el('span',{textContent:q.name}),el('small',{textContent:q.set.size+'軒'})],()=>go(q))));
 else{box.append(el('p',{textContent:`光の柱が、この分野を学べる${n.set.size}軒です。柱か名前を押すと、降りる店を選べます。`}));const l=[...n.set].map(s=>[(s.x-me.x)**2+(s.y-me.y)**2,s]).sort((a,b)=>a[0]-b[0]).map(a=>a[1]),m=f.moreShops?l:l.slice(0,8);b.append(...m.map(s=>button(`${U[s.u][1]} ${short(s)}`,()=>choose(s))));if(l.length>m.length)b.append(button(`ほか${l.length-m.length}軒`,()=>{f.moreShops=true;draw()}))}
 box.append(b);box.hidden=false;box.scrollTop=0}
// 下の枠に隠れない範囲の真ん中に、景色の中心を合わせる
let off=0;function lens(){if(f)cam.setViewOffset(view.clientWidth,view.clientHeight,0,off,view.clientWidth,view.clientHeight)}
// 枠の高さが変わっても景色が飛ばないように、少しずつ寄せる
function ease(dt){const h=view.clientHeight,p=box.hidden||f.phase==='tower'?0:Math.min(box.offsetHeight,h*.6)/2-16;off+=(p-off)*Math.min(1,dt*(calm?20:3));lens()}
function board(spot){f={phase:'fly',alt:.3,v:[0,0],from:{x:me.x,y:me.y,yaw:me.yaw},spot};me.x=spot[0]+.45;me.y=spot[1]+.2;me.pitch=0;ship.visible=shade.visible=grp.visible=true;nameAt(null);go(root)}
// 塔に登る。tilt は地上での視線の上向き加減。地上の視線からつながるように、少しずつ高さと向きを変える
function climb(x,y,eye,tilt){f={phase:'tower',node:root,k:0,to:1,x,y,eye,tilt:tilt+me.pitch,from:{x:me.x,y:me.y,yaw:me.yaw,pitch:me.pitch},seen:0};me.pitch=0;for(const t of tags)t.o.visible=false;tags=tags.filter(t=>{grp.remove(t.o);return false});light([]);nameAt({x,y});ship.visible=shade.visible=false;grp.visible=true;rail.visible=false;rail.position.set(x,0,-y);
 const h=el('header');h.append(el('div',{},el('small',{textContent:'画面をなぞると、街を見渡せます'}),el('b',{textContent:'展望塔'})),button('塔を降りる',leaveTower));box.replaceChildren(h);box.hidden=false}
function leaveTower(){if(f?.phase!=='tower'||!f.to)return;f.to=0;f.k0=f.k;f.yaw1=me.yaw;box.hidden=true}
const turn=a=>Math.atan2(Math.sin(a),Math.cos(a));
function tower(dt,i,look){f.k=clamp(f.k+(f.to?1:-1)*dt/(calm?.3:2.4),0,1);const ease=v=>{v=clamp(v,0,1);return v*v*(3-2*v)},e=ease(f.k/.75),g=ease((f.k-.6)/.4),q=f.from; // 塔の前をまっすぐ上がり、てっぺんを越えてから真上へ寄る
 rail.visible=g>.05;rail.position.y=HIGH-1.12-(1-g)*.8;
 if(f.to){me.yaw-=(i.t+(look||0))*dt*1.4;me.pitch=clamp(me.pitch+i.f*dt*.7,-.5,.6)}else{const r=f.k/(f.k0||1);me.yaw=q.yaw+turn(f.yaw1-q.yaw)*r*r*(3-2*r)}
 me.x=q.x+(f.x-q.x)*g;me.y=q.y+(f.y-q.y)*g;f.over=e>.95&&Math.hypot(f.x-me.x,f.y-me.y)<.45;const p=f.tilt+(DOWN+me.pitch-f.tilt)*e,h=f.eye+(HIGH-f.eye)*e;f.high=e;
 cam.rotation.set(p,me.yaw,0);cam.position.set(me.x,h,-me.y);
 // 正面に見えている通りの名前
 if((f.seen-=dt)<0){f.seen=.25;const d=p<-.2?Math.min(46,h/Math.tan(-p)):46,[a,b]=fwd(),s=distOf(me.x+a*d,me.y+b*d);f.note=e>.6?`正面は「${G[s.g][2]}」、${G[s.g][1]}の通り`:'';cb.note(f.note)}
 if(!f.to&&!f.k)cb.ground(q);return e}
const down=(x,y,done)=>{f.phase='down';f.goal=[x,y];f.want=.5;f.done=done;box.hidden=true;for(const t of tags)t.o.visible=false};
function land(s,c){light([s],s);down(s.fx,s.fy,()=>cb.land(s,c))}
function home(){light([]);const q=f.from;down(f.spot[0]+.45,f.spot[1]+.2,()=>cb.home(q))}
function stop(){f=null;off=0;grp.visible=rail.visible=false;box.hidden=true;cam.clearViewOffset()}
const v=new THREE.Vector3(),screen=(x,h,y)=>{v.set(x,h,-y).project(cam);return v.z>1?null:[(v.x+1)/2*view.clientWidth,(1-v.y)/2*view.clientHeight]};
// 札、光の柱、地面の順に、押したものを探す
function tap(px,py,ray){if(!f||f.phase!=='fly')return;
 for(const t of [...tags].reverse()){const p=screen(t.x,3.1,t.y);if(p&&Math.abs(px-p[0])<t.w/2+3&&p[1]-py>-4&&p[1]-py<t.h+3){go(t.q);return}}
 if(f.node.lv===3){let b=null,m=30;for(const s of f.node.set){const[x,y]=frontPos(s,-.35),a=screen(x,.3,y),c=screen(x,2.6,y);if(!a||!c)continue;const q=clamp(((px-a[0])*(c[0]-a[0])+(py-a[1])*(c[1]-a[1]))/((c[0]-a[0])**2+(c[1]-a[1])**2||1),0,1),d=Math.hypot(px-a[0]-q*(c[0]-a[0]),py-a[1]-q*(c[1]-a[1]));if(d<m){m=d;b=s}}if(b){choose(b);return}}
 const{origin:o,direction:d}=ray;if(d.y<-.05){const q=-o.y/d.y;drift(o.x+d.x*q,-(o.z+d.z*q),f.want)}}
function step(dt,t,i,look){ease(dt);runCarts(dt,t);if(f.phase==='tower')return tower(dt,i,look);const[a,b]=fwd(),go2=Math.abs(i.f)>.05||Math.abs(i.s)>.05;
 if(f.phase==='fly'){me.yaw-=(i.t+(look||0))*dt*1.4;if(go2){f.goal=null;const w=7*(1+i.run*.6);f.v[0]+=((a*i.f+b*i.s)*w-f.v[0])*Math.min(1,dt*3);f.v[1]+=((b*i.f-a*i.s)*w-f.v[1])*Math.min(1,dt*3)}}
 if(f.goal){const x=f.goal[0]-me.x,y=f.goal[1]-me.y,d=Math.hypot(x,y),w=Math.min(calm?40:13,d*1.6);for(const j of[0,1])f.v[j]+=((d?[x,y][j]/d*w:0)-f.v[j])*Math.min(1,dt*4);if(d<.05&&f.phase==='fly')f.goal=null}else if(!go2)for(const j of[0,1])f.v[j]*=1-Math.min(1,dt*2.5);
 me.x=clamp(me.x+f.v[0]*dt,lim[0]-9,lim[1]+9);me.y=clamp(me.y+f.v[1]*dt,lim[2]-9,lim[3]+9);
 const near=f.phase!=='down'?1:clamp(1.4-Math.hypot(f.goal[0]-me.x,f.goal[1]-me.y)/9,0,1),to=f.phase==='down'?f.alt+(f.want-f.alt)*near:f.want;f.alt+=(to-f.alt)*Math.min(1,dt*(calm?5:f.phase==='down'?2.6:1.3));
 const up=clamp((f.alt-.5)/8,0,1),bob=calm?0:Math.sin(t/800)*.07*up;ship.position.set(me.x,f.alt+bob,-me.y);shade.position.set(me.x,.03,-me.y);shade.scale.setScalar(1+f.alt*.05);
 // 気球の少し後ろの上から見下ろす。低いときは水平に近づける
 const p=clamp(-.1-.54*up+me.pitch*.8,-1.25,.1),d=5.4+up*2.2,mid=f.alt+1.1+bob;cam.rotation.set(p,me.yaw,0);cam.position.set(me.x-a*d*Math.cos(p),Math.max(.6,mid-d*Math.sin(p)),-(me.y-b*d*Math.cos(p)));
 cam.updateMatrixWorld();const H=view.clientHeight,k2=2*Math.tan(cam.fov*Math.PI/360)/H,small=view.clientWidth<600,W=small?84:120,used=[];
 // 札は画面上で同じ大きさにし、重なったら上へよける
 for(const g of tags){g.w=W;g.h=W*200/208;const z=v.set(g.x,3.1,-g.y).applyMatrix4(cam.matrixWorldInverse).z;g.o.visible=f.phase==='fly'&&z<-1;if(g.o.visible)g.o.scale.set(-z*k2*g.w,-z*k2*g.h,1)}
 if(f.phase==='down'&&Math.hypot(f.goal[0]-me.x,f.goal[1]-me.y)<.25&&f.alt<1){const g=f.done;f.phase='end';g()}
 return up}
return{board,climb,step,tap,stop,lens,note:()=>f.phase==='tower'?f.note||'':'気球',up:()=>{if(f?.phase==='tower')leaveTower();if(f?.phase!=='fly')return;if(f.shop){f.shop=null;light(f.node.set);draw()}else f.node.up?go(f.node.up):home()},on:()=>!!f,state:()=>f,root,go,choose,tagAt:q=>{const t=tags.find(t=>t.q===q);return t&&screen(t.x,3.1,t.y)},beamAt:s=>{const[x,y]=frontPos(s,-.35);return screen(x,1.6,y)},carts,place:()=>f.phase==='tower'?'展望塔':`${G[distOf(me.x,me.y).g][2]}の上空`}}
