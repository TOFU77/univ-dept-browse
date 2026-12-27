// 平らな絵に厚みを付ける。輪郭のドットごとに、縁のすぐ内側の色で側面を張る
import * as THREE from 'three';
const SHADE={top:1.12,left:.86,right:.62,bottom:.42};

// c=絵、W,H=置いたときの大きさ（下端が y=0）、D=厚み。表面が z=0、裏が z=-D。cell=絵の何画素を1ドットとみなすか
export function sides(c,W,H,D,cell=4){
  const nx=Math.round(c.width/cell),ny=Math.round(c.height/cell),t=document.createElement('canvas');t.width=nx;t.height=ny;
  const g=t.getContext('2d',{willReadFrequently:true});g.drawImage(c,0,0,nx,ny);const p=g.getImageData(0,0,nx,ny).data;
  const on=(x,y)=>x>=0&&y>=0&&x<nx&&y<ny&&p[(y*nx+x)*4+3]>120,rgb=(x,y)=>{const i=(y*nx+x)*4;return[p[i],p[i+1],p[i+2]]};
  // 縁は濃い輪郭線なので、内側へ数ドットたどって面の色を拾う
  const ink=(x,y,dx,dy)=>{let b=rgb(x,y);for(let i=1;i<7&&on(x+dx*i,y+dy*i);i++){const q=rgb(x+dx*i,y+dy*i);if(q[0]+q[1]+q[2]>b[0]+b[1]+b[2]+24)b=q;if(b[0]+b[1]+b[2]>250)break}return b};
  const pos=[],col=[],ix=[],k=new THREE.Color();
  const quad=(x0,y0,x1,y1,[r,g2,b],s)=>{const n=pos.length/3,X=x=>(x/nx-.5)*W,Y=y=>(1-y/ny)*H;pos.push(X(x0),Y(y0),0,X(x1),Y(y1),0,X(x1),Y(y1),-D,X(x0),Y(y0),-D);
    for(const e of[1,1,.78,.78]){k.setRGB(Math.min(1,r/255*s*e),Math.min(1,g2/255*s*e),Math.min(1,b/255*s*e),THREE.SRGBColorSpace);col.push(k.r,k.g,k.b)}ix.push(n,n+1,n+2,n,n+2,n+3)};
  const same=(a,b)=>Math.abs(a[0]-b[0])+Math.abs(a[1]-b[1])+Math.abs(a[2]-b[2])<42;
  const scan=(dx,dy,s)=>{const v=dx!==0,A=v?nx:ny,B=v?ny:nx;for(let a=0;a<A;a++){let from=-1,c0=null;const end=b=>{if(from<0)return;const e=a+(dx+dy>0?1:0);v?quad(e,from,e,b,c0,s):quad(from,e,b,e,c0,s);from=-1};
    for(let b=0;b<B;b++){const x=v?a:b,y=v?b:a;if(!on(x,y)||on(x+dx,y+dy)){end(b);continue}const q=ink(x,y,-dx,-dy);if(from>=0&&!same(q,c0))end(b);if(from<0){from=b;c0=q}}end(B)}};
  scan(0,-1,SHADE.top);scan(-1,0,SHADE.left);scan(1,0,SHADE.right);scan(0,1,SHADE.bottom);
  const o=new THREE.BufferGeometry();o.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));o.setAttribute('color',new THREE.Float32BufferAttribute(col,3));o.setIndex(ix);return o;
}
// 左半分を右へ写す。表と裏で同じ絵を使っても輪郭がずれない
export function symmetric(c){const g=c.getContext('2d'),h=c.width/2,t=document.createElement('canvas');t.width=c.width;t.height=c.height;t.getContext('2d').drawImage(c,0,0);g.clearRect(h,0,h,c.height);g.save();g.beginPath();g.rect(h,0,h,c.height);g.clip();g.translate(c.width,0);g.scale(-1,1);g.drawImage(t,0,0);g.restore();return c}
