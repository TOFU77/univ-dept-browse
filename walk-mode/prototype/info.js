// 店の中で開く、学科情報の文字パネル。数字は棒を先に、値と出典を後に出す
const el=(t,p={},...c)=>{const e=Object.assign(document.createElement(t),p);e.append(...c.filter(x=>x!=null&&x!==''));return e};
const SUBJ={外:'外国語',数:'数学',国:'国語',理:'理科',地公:'地歴・公民',情:'情報',小論:'小論文',総合:'総合問題',面接:'面接',実技:'実技',英検:'英語資格'};
const EMP={'メーカー':'#7994d4','情報通信':'#79bee0','金融・保険':'#a7d950','商社・小売':'#d9cf91','専門サービス':'#d4996a','建設・不動産':'#63b04f','運輸・旅行':'#bd46b7','インフラ':'#4e4cc7','マスコミ':'#e06767','教育':'#5d74cf','医療・福祉':'#a13567','公務':'#ffffff','その他':'#848fa1'};
const src=(u,t)=>u?el('a',{href:u,target:'_blank',rel:'noopener',textContent:t}):null;
const LEVEL=v=>Math.max(1,Math.min(7,Math.round((v-52.5)/2.5)+1)); // カタログの難易度と同じ7段階

export function renderInfo(root,s,d,{uni,group,CON,STR,toStall,leave,close,touch}){
 const sec=(t,...c)=>el('section',{},el('h3',{textContent:t}),...c),note=(...c)=>el('p',{},el('small',{},...c));
 const chips=[];
 const list=(ks,cls='')=>{const box=el('div',{className:'chips '+cls});
  for(const it of ks){const b=el('button',{textContent:it.k!=null?CON[it.k][0]:STR[it.t][1]});b.setAttribute('aria-expanded','false');
   b.onclick=()=>{const was=b.getAttribute('aria-expanded')==='true';root.querySelectorAll('.say').forEach(x=>x.remove());chips.forEach(c=>c.b.setAttribute('aria-expanded','false'));if(was)return;b.setAttribute('aria-expanded','true');
    const say=el('div',{className:'say'});if(it.k!=null){const c=CON[it.k];say.append(el('p',{textContent:c[1]}));if(c[3])say.append(el('p',{textContent:'社会での役立ち: '+c[3]}));if(c[4].length)say.append(el('p',{textContent:'活かせる強み: '+c[4].map(t=>STR[t][1]).join('、')}));const q=toStall(it.k);if(q){const g=el('button',{className:'dive',textContent:`地下の「${q.name}」の屋台へ`});g.onclick=q.go;say.append(g)}}
    else say.append(el('p',{textContent:'この学科で活かせる学び: '+s.all.filter(k=>CON[k][4].includes(it.t)).map(k=>CON[k][0]).join('、')}));b.after(say)};
   box.append(b);chips.push({...it,b})}return box};
 const learn=sec('学ぶ内容',s.main.length?el('h4',{textContent:'この学科ならではの学び'}):null,s.main.length?list(s.main.map(k=>({k}))):null,s.common.length?el('h4',{textContent:'同じ分野の学科と共通する学び'}):null,s.common.length?list(s.common.map(k=>({k})),'sub'):null);
 const cnt=new Map();for(const k of s.all)for(const t of CON[k][4])cnt.set(t,(cnt.get(t)||0)+1);const top=[...cnt].sort((a,b)=>b[1]-a[1]).slice(0,6).map(([t])=>({t}));
 if(top.length)learn.append(el('h4',{textContent:'ここで活かせる強み'}),list(top,'sub'));
 if(d.required.length)learn.append(el('details',{},el('summary',{textContent:'根拠にした科目'}),...d.required.map(r=>el('p',{textContent:r}))));
 // 見比べる棒
 const bar=(n,parts,v)=>el('div',{className:'m'},el('span',{textContent:n}),el('div',{},...parts.map(([w,c])=>{const i=el('i');i.style.cssText=`width:${w}%;background:${c}`;return i})),el('span',{textContent:v}));
 const st=d.students,pr=d.progress,b=d.border,num=sec('学科のようす');
 if(st){num.append(bar('学生数',[[Math.min(100,st.total/60),'#79bee0']],st.total.toLocaleString()+'人'));if(st.male!=null){const m=100*st.male/st.total;num.append(bar('男:女',[[m,'#5d74cf'],[100-m,'#e06767']],`${Math.round(m)}:${Math.round(100-m)}`))}}
 if(pr)num.append(bar('大学院進学',[[pr.rate,'#63b04f']],pr.rate+'%'));
 if(b){const lo=LEVEL(b.min??b.value),hi=LEVEL(b.max??b.value);num.append(bar('難易度',[[hi/7*100,'#d4996a']],lo===hi?`${hi}/7`:`${lo}〜${hi}/7`))}
 if(st)num.append(note(`学生数は${st.label}、${st.year}年度。`,src(st.source_url,'出典')));if(pr)num.append(note(`進学率は${pr.label}、${pr.year}年度の卒業者${pr.graduates.toLocaleString()}人のうち${pr.further_study.toLocaleString()}人。`,src(pr.source_url,'出典')));
 if(!st&&!pr&&!b)num.append(el('p',{textContent:'掲載された数値がありません。'}));
 // 入試
 const ex=sec('入試');if(b)ex.append(el('p',{},`ボーダー偏差値 ${b.min!=null&&b.min!==b.max?`${b.min}〜${b.max}`:b.value}（${b.label}） `,src(b.source_url,'Kei-Net')));
 const se=d.selection||{},sel=[se.ao?.length?'総合型: '+se.ao.join('、'):'',se.rec?.length?'公募推薦: '+se.rec.join('、'):''].filter(Boolean);
 ex.append(el('h4',{textContent:'選抜型入試'}),...(sel.length?sel:['総合型・公募推薦は掲載がありません。']).map(t=>el('p',{textContent:t})),note('指定校推薦は含みません。',src(se.ao_url||se.rec_url,'Kei-Net')));
 if(d.subjects){ex.append(el('h4',{textContent:'一般選抜の方式と科目'}));for(const g of d.subjects.groups){if(g.label)ex.append(el('h4',{textContent:g.label}));for(const m of g.methods)ex.append(el('div',{className:'w'},el('b',{textContent:m.name}),m.capacity?el('small',{textContent:` 募集 ${m.capacity}`}):null,...m.tabs.map(t=>{const f=v=>Object.entries(t.summary).filter(([,x])=>(x==='●')===v).map(([k])=>SUBJ[k]||k),q=f(true),o=f(false);return el('span',{textContent:`${t.kind.includes('共通')?'共通テスト':'個別試験'}: `+([q.length?'必須 '+q.join('・'):'',o.length?'選択 '+o.join('・'):''].filter(Boolean).join('／')||t.note||'科目の記載なし')})})))}ex.append(note((d.subjects.level!=='department'&&d.subjects.label?d.subjects.label+'。':''),src(d.subjects.source_url,'Kei-Net 入試科目')))}
 // 就職
 const em=sec('就職先の業種'),e=d.employment;
 if(e?.categories){em.append(el('div',{className:'emp'},...e.categories.map(x=>{const i=el('i',{title:`${x.category} ${x.share}%`});i.style.cssText=`width:${x.share}%;background:${EMP[x.category]||'#848fa1'}`;return i})),el('div',{className:'key'},...e.categories.slice(0,6).map(x=>{const i=el('i');i.style.background=EMP[x.category]||'#848fa1';return el('span',{},i,`${x.category} ${Math.round(x.share)}%`)})))}
 else if(e?.original)em.append(el('p',{textContent:Object.entries(e.original).map(([k,v])=>`${k} ${v}%`).join('、')}));else em.append(el('p',{textContent:'学部別の割合が公表されていません。'}));
 if(e)em.append(note(`${e.label||''}${e.year?`、${e.year}年度卒`:''}${e.top5_only?'、上位5業種の中の比率':''}。`,src(e.source_url,'出典')));
 const ot=sec('大学と資料');if(d.unit_note)ot.append(el('p',{textContent:d.unit_note}));for(const r of d.reorg)ot.append(el('p',{textContent:`${r[0]??'年不明'} ${r[1]}: ${r[2]}`}));
 if(d.top10.length)ot.append(el('p',{textContent:'研究の全国上位10（科研費・大学全体）: '+d.top10.join('、')}));if(d.focus.length)ot.append(el('p',{textContent:'研究の重点（科研費・大学全体）: '+d.focus.join('、')}));
 for(const [u,t]of[[d.page,'学部の公式ページ'],[d.source,`カリキュラムの資料${d.year?`（${d.year}年度）`:''}`],['https://tofu77.github.io/univ-dept-browse/?dept='+encodeURIComponent([uni[0],s.fac,s.dep].join('|')),'カタログで見る']])if(u)ot.append(el('p',{},src(u,t)));
 const x=el('button',{textContent:touch?'閉じる':'閉じる Enter'}),o=el('button',{textContent:'店を出る',className:'go big'});x.onclick=close;o.onclick=leave;
 const head=el('header',{},el('h2',{},el('small',{textContent:`${uni[1]}（${d.type||''}） ${s.fac}`}),s.dep),x,o);
 root.replaceChildren(head,learn,num,ex,em,ot);root.scrollTop=0;
 return{open(u){const c=chips.find(c=>u.k!=null?c.k===u.k:c.t===u.t);if(!c)return;if(c.b.getAttribute('aria-expanded')!=='true')c.b.click();root.scrollTop+=c.b.getBoundingClientRect().top-root.getBoundingClientRect().top-head.offsetHeight-12}}}
