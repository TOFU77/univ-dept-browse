// 地下街。地上と同じ場面の遠く離れた所（OFF だけ北）に建て、歩き方も犬も地上と同じものを使う
import * as THREE from 'three';
import {HALL} from './under.js?v=0175b8629f';
const OFF=400,PX=3,HW=12,HH=9,W=HW*2+1,H=HH*2+1;           // 屋台の間隔、広間1つの幅と奥行き、全体（間に壁を1マス）
const at=(x,y)=>[x+18,OFF+H-1-y];                          // 下書きの座標（左上が 0,0）から街の座標へ
// 地上の階段 → 下書きでの位置と、降りた人が立つ場所
const STAIRS=[[[2,20],[-1,3],[0,3]],[[26,26],[5,-1],[5,0]],[[42,24],[18,-1],[18,0]],[[58,26],[25,3],[24,3]],[[2,-26],[-1,13],[0,13]],[[30,-23],[5,19],[5,18]],[[56,-23],[18,19],[18,18]]];

export async function buildCellar(D,k){
  const {town,basic,tex,canvas,crop,floor,T,path,buildAt,prop,props,gates,gateArt,STR,mix,wrap,fit,FONT,key,sides,symmetric,conIcon,CON,strIcon,brick}=k;
  const hallAt=(x,y)=>D.halls[D.quad[(x>HW?1:0)+(y>HH?2:0)]],stalls=[],walls=[],spots=[];
  const cell=s=>[s.at[0]*PX+1+(s.at[0]>=D.cols?1:0),s.at[1]*PX+1+(s.at[1]>=D.rows?1:0)];
  const taken=new Set(D.stalls.map(s=>cell(s).join())),door=(x,y)=>x===HW?[5,6].includes(y%(HH+1)):y===HH&&[5,6].includes(x%(HW+1));
  for(let x=0;x<W;x++)for(let y=0;y<H;y++){const wall=x===HW||y===HH;if(wall&&!door(x,y)){walls.push([x,y]);continue}if(!taken.has(key(x,y)))path.set(key(...at(x,y)),'cellar')}
  for(const[,s]of STAIRS)path.set(key(...at(...s)),'stairs');
  const hole=new Set(STAIRS.map(s=>s[1].join()));for(let x=-1;x<=W;x++)for(const y of[-1,H])if(!hole.has(key(x,y)))walls.push([x,y]);for(let y=0;y<H;y++)for(const x of[-1,W])if(!hole.has(key(x,y)))walls.push([x,y]);
  for(const[x,y]of walls)buildAt.set(key(...at(x,y)),{special:'wall'});
  // 床は群の色を少し混ぜる
  D.quad.forEach((z,q)=>{const[x,y]=at((q%2)*(HW+1)+(HW-1)/2,(q>>1)*(HH+1)+(HH-1)/2);floor([[x,y,HW,HH]],T.slab,.004,mix('#d8c6e6',HALL[z],.3))});
  floor([[...at(HW,H/2-.5),1,H+2],[...at(W/2-.5,HH),W+2,1],...STAIRS.map(s=>[...at(...s[1]),1,1])],T.slab,.003,'#a99bc4');
  {const b=new THREE.BoxGeometry(1,1.3,1),uv=b.attributes.uv;for(let i=0;i<uv.count;i++)uv.setXY(i,uv.getX(i)*.9,uv.getY(i)*1.17);const m=new THREE.InstancedMesh(b,basic({map:tex(brick,1),color:'#d9b9c8'}),walls.length),o=new THREE.Object3D();walls.forEach(([x,y],i)=>{const[a,c]=at(x,y);o.position.set(a,.65,-c);o.updateMatrix();m.setMatrixAt(i,o.matrix)});m.frustumCulled=false;town.add(m)}
  // 屋台。正面と背面に同じ絵を張り、輪郭から奥行きを作る
  const base=symmetric(crop('landmarks',2,440)),SW=.9,SH=SW*base.height/base.width,SD=.34,rim=sides(base,SW,SH,SD,8),rimM=basic({vertexColors:true,side:THREE.DoubleSide}),plane=new THREE.PlaneGeometry(SW,SH).translate(0,SH/2,0),boardG=new THREE.BoxGeometry(SW*.98,.15,SD+.06);
  D.stalls.forEach((s,i)=>{const c0=cell(s),[x,y]=at(...c0),col=HALL[s.hall],g=new THREE.Group(),face=canvas(base.width,base.height,q=>q.drawImage(base,0,0)),t=tex(face),m=basic({map:t,alphaTest:.4});
    const a=new THREE.Mesh(plane,m),b=new THREE.Mesh(plane,m);a.position.z=SD/2;b.position.z=-SD/2;b.rotation.y=Math.PI;const r=new THREE.Mesh(rim,rimM);r.position.z=SD/2;
    const sign=tex(canvas(588,100,q=>{q.fillStyle='#252945';q.fillRect(0,0,588,100);q.fillStyle=col;q.fillRect(4,4,580,92);q.fillStyle='#f3efdc';q.fillRect(14,14,560,72);q.fillStyle='#252945';q.textAlign='center';const z=fit(q,s.name,540,56);q.fillText(s.name,294,50+z*.36)})),e=basic({color:mix(col,'#1a1030',.35)}),f=basic({map:sign}),bd=new THREE.Mesh(boardG,[e,e,e,e,f,f]);bd.position.y=SH-.075;
    g.add(a,b,r,bd);g.position.set(x,0,-y);town.add(g);buildAt.set(key(x,y),{special:'wall'});const o={special:'stall',i,s,x,y,name:s.name,mesh:g,parts:[a,b,bd]};for(const p of o.parts)p.userData.stall=o;stalls.push(o);
    // 窓に、多くの学科にある学びの絵を3つ飾る
    (async()=>{const ic=[];for(const v of s.cards){if(ic.length>2)break;const q=await conIcon(v[0]);if(q&&!ic.some(p=>p[0]===q[0]&&p[1]===q[1]&&p[2]===q[2]))ic.push(q)}const q=face.getContext('2d'),w=face.width,h=face.height,z=w*.19;q.globalCompositeOperation='destination-over';q.imageSmoothingEnabled=false;ic.forEach((p,j)=>q.drawImage(p[0],p[1],p[2],p[3],p[3],w*.5+(j-(ic.length-1)/2)*z*1.04-z/2,h*.695-z,z,z));q.fillStyle='#3a2a4a';q.fillRect(w*.16,h*.4,w*.68,h*.32);t.needsUpdate=true})().catch(()=>{})});
  // 隣り合う屋台の間に、共有する強みの札を下げる
  const tag=new Map(),tagOf=async n=>{if(!tag.has(n))tag.set(n,(async()=>{const im=await(strIcon[n]??=k.image(`../assets/strengths/${STR[n][0]}.png`));return new THREE.SpriteMaterial({map:tex(canvas(300,330,g=>{g.strokeStyle='#252945';g.lineWidth=8;g.beginPath();g.moveTo(150,0);g.lineTo(150,30);g.stroke();g.fillStyle='#252945';g.beginPath();g.arc(150,135,112,0,7);g.fill();g.fillStyle='#d9cf91';g.beginPath();g.arc(150,135,105,0,7);g.fill();g.save();g.beginPath();g.arc(150,135,94,0,7);g.clip();g.fillStyle='#f3efdc';g.fillRect(40,20,220,230);g.drawImage(im,56,41,188,188);g.restore();g.fillStyle='#252945';g.fillRect(0,250,300,76);g.fillStyle='#f3efdc';g.fillRect(6,256,288,64);g.fillStyle='#252945';g.textAlign='center';const z=fit(g,STR[n][1],272,40);g.fillText(STR[n][1],150,288+z*.36)})),alphaTest:.3})})());return tag.get(n)};
  await Promise.all(D.links.map(async([a,b,n])=>{const A=stalls[a],B=stalls[b],m=await tagOf(n),s=new THREE.Sprite(m);if(D.stalls[a].hall!==D.stalls[b].hall)return;s.center.set(.5,0);s.scale.set(.34,.374,1);s.position.set((A.x+B.x)/2,.4,-(A.y+B.y)/2);s.userData={n:'link',h:.374,far:7,say:()=>({t:'隣どうしに共通する強み',h:STR[n][1],p:`「${A.name}」と「${B.name}」は、どちらも「${STR[n][1]}」を活かせる学びが多い屋台です。`})};town.add(s);props.push(s)}));
  // 広間の境の門。くぐった先の群の名を書く
  const sideOf=(x,y)=>D.quad[(x>HW?1:0)+(y>HH?2:0)];
  for(const[x,y,turn]of[[HW,5.5,1],[HW,HH+6.5,1],[5.5,HH,0],[HW+6.5,HH,0]]){const g=gateArt(...(turn?[sideOf(x-1,y),sideOf(x+1,y)]:[sideOf(x,y-1),sideOf(x,y+1)]).map(z=>D.halls[z].name)),[X,Y]=at(x,y);g.position.set(X,0,-Y);if(turn)g.rotation.y=-Math.PI/2;town.add(g);gates.push(g)}
  // 階段と、屋台のない所の置物
  for(const[,s]of STAIRS)prop('stairs',...at(...s),.95);
  const talk=(p,h)=>p.userData.say=()=>{const n=h.strengths[Math.random()*h.strengths.length|0],l=D.stalls.filter(s=>s.strengths.includes(n)),c=CON.filter(c=>c[4].includes(n)).length;return{t:'強みのひとりごと',h:STR[n][1],p:`この強みを活かせる学びは、街に${c}あります。`,q:l.length?`特に活かせる屋台は、${l.slice(0,4).map(s=>`「${s.name}」`).join('、')}${l.length>4?'など':''}です。`:''}};
  let j=0;for(let x=0;x<D.cols*2;x++)for(let y=0;y<D.rows*2;y++){const c=cell({at:[x,y]});if(taken.has(key(...c)))continue;talk(prop(['fountain','books','bench','globe','cat','lab','gear'][j++%7],...at(...c)),hallAt(...c))}
  for(const x of[0,HW-1,HW+1,W-1])for(const y of[0,HH-1,HH+1,H-1])talk(prop('lamp',...at(x,y)),hallAt(x,y));
  return{stalls,has:(x,y)=>y>OFF-50,hall:(x,y)=>hallAt(Math.round(x)-18,OFF+H-1-Math.round(y)),
    down:(x,y)=>{const s=STAIRS.find(s=>s[0][0]===x&&s[0][1]===y);return s&&{stair:at(...s[1]),to:at(...s[2])}},up:(x,y)=>STAIRS.find(s=>key(...at(...s[1]))===key(x,y))?.[0]};
}
