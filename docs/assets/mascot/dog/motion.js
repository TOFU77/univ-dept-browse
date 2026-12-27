// 案内役の犬の動き。描画とは切り離してある（単位はマスと秒）
const TAU=Math.PI*2,wrap=a=>a-TAU*Math.round(a/TAU),clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const LAG=.3,TURN_WAIT=.55,WALK_WAIT=.12,NEAR=.62; // 追いつくまでの遅れ、振り向き・歩き出しを待つ時間、近づきすぎない距離

export function createDog(x,y){return{x,y,vx:0,vy:0,face:0,yaw:0,lead:0,wait:0,moving:false,idle:0,step:0}}
export function placeDog(d,me){d.yaw=me.yaw;d.lead=d.vx=d.vy=d.wait=d.idle=0;d.moving=false;d.x=me.x-Math.sin(me.yaw)*.95+Math.cos(me.yaw)*.24;d.y=me.y+Math.cos(me.yaw)*.95+Math.sin(me.yaw)*.24;d.face=me.yaw+Math.PI}

// me={x,y,yaw}、speed=人の速さ、beside=店の前では横に寄る、open(x,y)=歩ける場所か。向き face は yaw と同じ測り方
export function stepDog(d,me,speed,beside,open,dt){
  // 見回しただけでは動かず、向きが落ち着いてから弧を描いて前へ回る
  const turn=wrap(me.yaw-d.yaw);d.yaw+=clamp(turn*Math.min(1,dt*2.4),-1.9*dt,1.9*dt);
  d.lead+=(speed*LAG-d.lead)*Math.min(1,dt*(speed>d.lead/LAG?2.2:9));
  const s=Math.sin(d.yaw),c=Math.cos(d.yaw),at=(f,r)=>[me.x-s*f+c*r,me.y+c*f+s*r];
  let[tx,ty]=beside?at(.12,.62):at(.95+d.lead,.24);
  if(!open(tx,ty))[tx,ty]=at(.62,.26);
  if(!open(tx,ty))[tx,ty]=at(.5,0);
  let dx=tx-d.x,dy=ty-d.y,dist=Math.hypot(dx,dy);
  if(dist>4){placeDog(d,me);return}
  if(!d.moving){
    d.idle+=dt;d.wait=dist>.28?d.wait+dt:0;
    if(d.wait>(speed>.2?WALK_WAIT:TURN_WAIT)){d.moving=true;d.wait=0}
  }
  if(d.moving){
    d.idle=0;const w=2/LAG,k=Math.exp(-w*dt),far=Math.min(1,(speed>.2?speed+1.5:1.7)*LAG/(dist||1)); // 行き過ぎないばね。速さに上限を置く
    tx=d.x+dx*far;ty=d.y+dy*far;
    for(const[p,v,t]of[['x','vx',tx],['y','vy',ty]]){const e=d[p]-t,q=(d[v]+w*e)*dt;d[v]=(d[v]-w*q)*k;d[p]=t+(e+q)*k}
    if(dist<.05&&Math.hypot(d.vx,d.vy)<.12&&speed<.2){d.moving=false;d.vx=d.vy=0}
  }
  // 人が追いついたら、押されるように先へ出る
  const rx=d.x-me.x,ry=d.y-me.y,r=Math.hypot(rx,ry)||1,near=beside?.4:NEAR;
  if(r<near&&speed>.2){const px=me.x+rx/r*near,py=me.y+ry/r*near,k=Math.min(1,dt*8);if(open(px,py)){d.x+=(px-d.x)*k;d.y+=(py-d.y)*k}}
  const v=Math.hypot(d.vx,d.vy);
  // 進む方へ、止まったら人の方へ、体をゆっくり回す
  const want=d.moving&&v>.25?Math.atan2(-d.vx,d.vy):Math.atan2(d.x-me.x,me.y-d.y),a=wrap(want-d.face);
  d.turning=Math.abs(a)>.12;d.face+=clamp(a*Math.min(1,dt*9),-4.2*dt,4.2*dt);
  d.step+=dt*Math.max(v*5.2,d.turning?5:0);d.v=v;
}

// カメラから見た体の向き。0=後ろ姿、±1=斜め後ろ、±2=横、±3=斜め前、4=正面（＋が画面の右向き）
export function dogView(d,cx,cy,prev){
  const see=Math.atan2(-(d.x-cx),d.y-cy),a=-wrap(d.face-see)/(Math.PI/4);
  if(prev!=null){let e=a-prev;e-=8*Math.round(e/8);if(Math.abs(e)<.62)return prev} // 境目でちらつかせない
  const v=Math.round(a);return v===-4?4:v;
}
