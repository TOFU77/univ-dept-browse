// 地下街の地図。4つの群に、内容で束ねたカリキュラムの屋台を並べる。強みを共有する屋台どうしが隣り合う
const el=(t,p={},...c)=>{const e=Object.assign(document.createElement(t),p);e.append(...c.filter(x=>x!=null&&x!==''));return e};
export const HALL=['#e06767','#bd46b7','#79bee0','#a7d950'];
export function drawUnder(root,D,{STR,stallPic,open}){
 const icon=t=>el('img',{src:`../assets/strengths/${STR[t][0]}.png`,alt:'',loading:'lazy'});
 const by=new Map(D.stalls.map(s=>[s.at.join(),s])),all=[],chips=[];let lit=null;
 const light=t=>{lit=lit===t?null:t;root.classList.toggle('lit',lit!=null);for(const[s,b]of all)b.classList.toggle('on',s.strengths.includes(lit));for(const[q,b]of chips)b.setAttribute('aria-pressed',q===lit)};
 const kids=D.quad.map((z,q)=>{const h=D.halls[z],g=el('div',{className:'stalls'}),ox=q%2*D.cols,oy=(q>>1)*D.rows,put=(e,x,y)=>{e.style.gridArea=`${y+1}/${x+1}`;g.append(e)};
  for(let y=0;y<D.rows;y++)for(let x=0;x<D.cols;x++){const s=by.get([ox+x,oy+y].join());if(!s)continue;const b=el('button',{className:'stall'},el('span',{textContent:s.name}));stallPic(s.cards.flat()).then(c=>{c.setAttribute('aria-hidden',true);b.prepend(c)}).catch(()=>{});b.onclick=()=>open(s,b);b.dataset.name=s.name;all.push([s,b]);put(b,x*2,y*2)}
  for(const[a,b,t]of D.links){const[x,y]=D.stalls[a].at,[X,Y]=D.stalls[b].at;if(X>=ox+D.cols||Y>=oy+D.rows||x<ox||y<oy)continue;const i=el('i',{className:x===X?'v':'h',title:`どちらも「${STR[t][1]}」を活かせます`},icon(t));put(i,(x-ox)+(X-ox),(y-oy)+(Y-oy))}
  const c=h.strengths.map(t=>{const b=el('button',{},icon(t),STR[t][1]);b.setAttribute('aria-pressed',false);b.onclick=()=>light(t);chips.push([t,b]);return b}),e=el('section',{className:'hall'},el('h3',{textContent:h.name}),el('div',{className:'pick'},...c),g);e.style.setProperty('--c',HALL[z]);return e});
 root.replaceChildren(...kids);
}
// 屋台の中身。visit があれば「この屋台へ行く」を出す
export function openStall(panel,s,{k,from,back,CON,STR,U,shops,jump,visit,close}){
 const icon=t=>el('img',{src:`../assets/strengths/${STR[t][0]}.png`,alt:''}),name=k=>CON[k][0].replace(/（.*?）/g,''),say=el('div',{className:'say',hidden:true}),bs=[],list=el('div',{className:'chips'}),chip=v=>{const b=el('button',{textContent:name(v[0])});b.setAttribute('aria-expanded',false);b.onclick=()=>{const was=b.getAttribute('aria-expanded')==='true';bs.forEach(q=>q.setAttribute('aria-expanded',false));say.hidden=was;if(was)return;b.setAttribute('aria-expanded',true);
    const l=shops.filter(q=>q!==from&&v.some(k=>q.all.includes(k))),m=l.map(q=>[v.some(k=>q.main.includes(k))?0:1,Math.random(),q]).sort((a,b)=>a[0]-b[0]||a[1]-b[1]).slice(0,3).map(q=>q[2]),c=CON[v[0]];
    say.replaceChildren(el('p',{textContent:c[1]}),c[3]?el('p',{textContent:'社会での役立ち: '+c[3]}):null??'',el('b',{textContent:!l.length?'この学びは、いま来た学科だけにあります。':(from&&v.some(k=>from.all.includes(k))?'ほかに':'')+(l.length>3?`学べる${l.length}学科のうち3つ（押すと棚へ）`:'学べる学科（押すと棚へ）')}),...m.map(q=>{const g=el('button',{className:'go',textContent:`${U[q.u][1]} ${q.dep.replace('（学科区分なし）','')}`});g.onclick=()=>{panel.hidden=true;jump(q,v.find(k=>q.all.includes(k)))};return g}));b.after(say)};bs.push(b);return b};
  list.append(...s.cards.slice(0,6).map(chip));if(s.cards.length>6){const m=el('button',{className:'more',textContent:`ほかの${s.cards.length-6}の学びも見る`});m.onclick=()=>{m.replaceWith(...s.cards.slice(6).map(chip));bs[6].focus()};list.append(m)}
  const x=el('button',{textContent:'閉じる'});x.onclick=()=>{panel.hidden=true;close()};
  panel.replaceChildren(el('header',{},el('h2',{textContent:s.name}),visit?Object.assign(el('button',{textContent:'この屋台へ行く'}),{onclick:()=>{panel.hidden=true;visit()}}):null,x),el('div',{className:'has'},...s.strengths.map(t=>el('span',{},icon(t),STR[t][1]))),list,back?Object.assign(el('button',{className:'back',textContent:`来た店（${back.name}）へ戻る`}),{onclick:()=>{panel.hidden=true;back.go()}}):null??'');panel.hidden=false;panel.scrollTop=0;x.focus({preventScroll:true});if(k!=null){const i=s.cards.findIndex(v=>v.includes(k));if(i>5)list.querySelector('.more').click();if(i>=0){bs[i].click();panel.scrollTop=bs[i].offsetTop-panel.offsetTop-60}}}
