// 置物に触れると出る短い話。カタログの中で、タップを重ねないと見えない文から選ぶ
//   郵便受け=国家資格の仕事、木=別の界隈にいる親戚の学び、花=近くで1軒だけの学び、自転車=遠くの1軒だけの学び
//   街灯・提灯=大学の新設と改組、椅子と荷車など=学びが役立つ場面、猫=近くの店、噴水と塔=街の数字、黒板=両側の通りに共通する学び
export function createHints({DATA,CON,G,U,shops,topic,signs}){
  const seen=new Set(),name=s=>`${U[s.u][1]} ${s.dep.replace('（学科区分なし）','')}`,dist=s=>G[s.g][2];
  const byLabel=new Map(),areas=new Map(),byCode=new Map();
  for(const s of shops)for(const k of new Set(s.all)){const l=CON[k][0];if(!byLabel.has(l))byLabel.set(l,new Set());byLabel.get(l).add(s);if(!areas.has(k))areas.set(k,new Set());areas.get(k).add(dist(s))}
  for(const k of areas.keys())if(topic(k)){const c=CON[k][2][0];if(!byCode.has(c))byCode.set(c,[]);byCode.get(c).push(k)}
  const only=s=>s.main.filter(k=>topic(k)&&byLabel.get(CON[k][0]).size===1);
  // まだ話していないものを先に選ぶ。全部話し終えたら、また初めから
  const pick=(kind,l,id)=>{if(!l.length)return null;let r=l.filter(o=>!seen.has(kind+id(o)));if(!r.length){l.forEach(o=>seen.delete(kind+id(o)));r=l}const o=r[Math.random()*r.length|0];seen.add(kind+id(o));return o};
  const near=(x,y,n)=>shops.map(s=>[Math.hypot(s.x-x,s.y-y),s]).sort((a,b)=>a[0]-b[0]).slice(0,n).map(q=>q[1]),studies=l=>[...new Set(l.flatMap(s=>s.main))].filter(topic),self=k=>k;
  // 名前が似ているものは、親戚でも意外ではない
  const alike=(a,b)=>{const A=new Set(a.replace(/[（）・と]/g,'')),B=new Set(b.replace(/[（）・と]/g,''));return[...A].filter(c=>B.has(c)).length/Math.min(A.size,B.size)>.34};
  const say={
    job(x,y){const ks=studies(near(x,y,24)),l=DATA.quals.filter(q=>ks.some(k=>CON[k][2].some(c=>q[3].includes(c)))),q=pick('job',l.length?l:DATA.quals,o=>o[0]),k=ks.find(k=>CON[k][2].some(c=>q[3].includes(c)));
      return{t:'仕事からのたより',h:q[0],p:q[1],q:k!=null?`近くの店の「${CON[k][0]}」とつながる国家資格です。${q[2]}`:q[2]}},
    kin(x,y){const at=dist(near(x,y,1)[0]),l=studies(near(x,y,24)).flatMap(a=>byCode.get(CON[a][2][0]).filter(b=>!alike(CON[a][0],CON[b][0])&&!areas.get(b).has(at)).map(b=>[a,b])),o=pick('kin',l,o=>o.join());if(!o)return null;
      const[a,b]=o;return{t:'意外な親戚',h:`${CON[a][0]} と ${CON[b][0]}`,p:`「${at}」と「${[...areas.get(b)][0]}」に離れていますが、同じ研究分野「${DATA.fields[CON[a][2][0]]}」につながる学びです。`,q:CON[b][1]}},
    one(x,y,far){const at=dist(near(x,y,1)[0]),pool=far?shops.filter(s=>dist(s)!==at):near(x,y,20),l=pool.flatMap(s=>only(s).map(k=>[k,s])),o=pick('one',l,o=>o[0]);if(!o)return null;
      return{t:far?`遠くの「${dist(o[1])}」で1軒だけ`:'この街で1軒だけの学び',h:CON[o[0]][0],p:CON[o[0]][1],q:`並べているのは、${name(o[1])}の店です。`,go:o[1],far}},
    use(x,y){const k=pick('use',studies(near(x,y,16)).filter(k=>CON[k][3]),self);return k==null?null:{t:'学びのその先',h:CON[k][0],p:CON[k][3]}},
    news(){const e=pick('news',DATA.events,o=>o.join());return{t:'大学のあゆみ',h:U[e[0]][1],p:e[3],q:(e[1]?`${e[1]}年、`:'')+e[2]}},
    cat(x,y){const l=near(x,y,14),s=pick('cat',l,o=>o.i),k=s.main.find(topic);return{t:'猫',h:'にゃあ。',p:`${name(s)}の店の方を見ています。`+(k!=null?`「${CON[k][0]}」が並ぶ店です。`:''),go:s}},
    town(){const o=pick('town',[['1軒だけの学び',`この街には${shops.length}軒の店があります。そのうち${shops.filter(s=>only(s).length).length}軒には、ほかの店にない名前の学びが並んでいます。`],
      ['いちばん多くの店に並ぶ学び',(([l,s])=>`「${l}」です。${s.size}軒に並んでいます。`)([...byLabel].filter(([l])=>topic(CON.findIndex(c=>c[0]===l))).sort((a,b)=>b[1].size-a[1].size)[0])],
      ['いちばん広くつながる研究分野',(([c,n])=>`「${DATA.fields[c]}」です。${n}つの界隈の学びがつながっています。`)([...byCode].map(([c,l])=>[c,new Set(l.flatMap(k=>[...areas.get(k)])).size]).sort((a,b)=>b[1]-a[1])[0])]],o=>o[0]);return{t:'街の数字',h:o[0],p:o[1]}},
    board(n){const l=signs.find(o=>o[0]===n)?.[1];return l&&{t:'つながる学び',h:l[0][0].replace(/関連$/,''),p:'裏道の両側の通りが、どちらも学ぶ研究分野です。',q:l.length>1?'ほかに、'+l.slice(1,4).map(o=>o[0].replace(/関連$/,'')).join('、')+'もつながります。':''}}
  };
  const KIND={post:'job',tree:'kin',thin:'kin',flower:'one',bike:'far',lamp:'news',lantern:'news',cat:'cat',fountain:'town',tower:'town',bench:'use',books:'use',gear:'use',lab:'use',globe:'use'};
  const has=n=>n in KIND||/^s-?\d/.test(n);
  return{has,tell(n,x,y){if(!has(n))return null;const k=KIND[n];return k?(k==='far'?say.one(x,y,true):say[k](x,y))||say.use(x,y):say.board(n.slice(1))}};
}
