# 配置図 town-map.png と座標 town-layout.json を作る（Node と Playwright が必要）
from town import *
import subprocess,html
S=26;x0,x1,y0,y1=-5,65,min(ys)-3,max(ys)+3
X=lambda x:(x-x0)*S; Y=lambda y:(y1-y)*S
COL={'ことばと歴史':'#e06767','人と表現':'#bd46b7','計算とものづくり':'#7994d4','自然の法則':'#79bee0','いのちと環境':'#63b04f','社会のしくみ':'#d4996a','中央広場':'#d9cf91'}
gd={g:k for k,v in DI.items() for g in v}; gd['liberal-arts-interdisciplinary']='中央広場'
o=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{X(x1+1)}" height="{Y(y0-1)+150}" font-family="IPAPGothic"><rect width="100%" height="100%" fill="#1f2233"/>']
pc=dict(street='#515369',pocket='#6f7d5c',prom='#848fa1',square='#d9d9cc',forum='#d9d9cc',lane='#454860',alley='#63b04f',end='#454860',stairs='#7d309c')
for (x,y),k in path.items(): o.append(f'<rect x="{X(x)}" y="{Y(y)}" width="{S}" height="{S}" fill="{pc[k]}"/>')
for (x,y),(i,f) in shops.items(): o.append(f'<rect x="{X(x)+2}" y="{Y(y)+2}" width="{S-4}" height="{S-4}" rx="3" fill="{COL[gd[D[i]["group_id"]]]}"/>')
def t(x,y,s,z=22,c='#fff',a='middle',v=False,bg=True):
    st=f'paint-order:stroke;stroke:#1f2233;stroke-width:{6 if bg else 0}px;stroke-linejoin:round;font-weight:bold'
    if v: 
        for n,ch in enumerate(s):
            ro=f' transform="rotate(90 {x} {y+n*z-z*.35})"' if ch in 'ー（）→' else ''
            o.append(f'<text x="{x}" y="{y+n*z}" font-size="{z}" fill="{c}" text-anchor="middle" style="{st}"{ro}>{ch}</text>')
    else: o.append(f'<text x="{x}" y="{y}" font-size="{z}" fill="{c}" text-anchor="{a}" style="{st}">{html.escape(s)}</text>')
for (x,y),k in path.items():
    if k=='stairs': t(X(x)+S/2,Y(y)+S-6,'階',18,'#fff',bg=False)
# 通りの名前: その分野の最初の店の脇から縦書き
seen={}
for (x,y),(i,f) in sorted(shops.items(),key=lambda z:-z[0][1]):
    g=D[i]['group_id']
    if g=='liberal-arts-interdisciplinary':continue
    sx=x+(1 if f=='E' else -1); seen.setdefault((g,sx),[]).append(y)
for (g,sx),yy in seen.items():
    n=N[g]; top,bot=max(yy),min(yy); h=(top-bot+1)*S
    n={'総合政策・学際社会科学':'総合政策','人文学（総合）':'人文学総合','文化・国際文化研究':'国際文化','日本語・日本文学・日本文化':'日本語・文学','外国語・外国文学・異文化':'外国語・外国文学'}.get(n,n)
    z=min(22,max(14,h/len(n))); 
    if h<len(n)*14: n=n.split('・')[0]; z=min(20,max(13,h/len(n)))
    t(X(sx)+S/2,Y(top)+(h-len(n)*z)/2+z*.85,n,z,v=True)
t(X(29),Y(1)+8,'中央広場',26); t(X(29),Y(0)+8,'教養・学際',18,'#d9cf91')
t(X(tower[0])+S/2,Y(tower[1])+S+16,'展望塔',16,'#d9cf91'); o.append(f'<rect x="{X(tower[0])+2}" y="{Y(tower[1])+2}" width="{S-4}" height="{S-4}" fill="#fff"/>')
t(X(36)+6,Y(station[1])+S-4,'駅（入口）',22,a='start')
sq=[(9,5.7),(9,-5.3),(29,7.7),(29,-6.7),(50,6.7),(50,-5.3)]
for a,b in sq+[(31.4,-0.6)]: o.append(f'<circle cx="{X(a)}" cy="{Y(b)+S/2}" r="13" fill="#a13567"/>'); t(X(a),Y(b)+S/2+6,'空',16,'#fff',bg=False)
for n,x,y in[('ことばと歴史',8.5,max(ys)-.0),('人と表現',29,max(ys)+1.3),('計算とものづくり',50.5,max(ys)+1.3),('社会のしくみ',12,-25.6),('いのちと環境',28,-25.6),('自然の法則',50,-25.6)]: t(X(x),Y(y),n,34,COL[n])
yb=Y(y0-1)+20;xx=X(-3)
for c,s in[('#d4996a','店（1マス=1学科、色は界隈）'),('#848fa1','回遊路'),('#6f7d5c','ひと息つく場所'),('#63b04f','裏道（異分野へ抜ける）'),('#454860','通りの奥の道'),('#7d309c','地下への階段'),('#a13567','気球の乗り場（系統樹）')]:
    o.append(f'<rect x="{xx}" y="{yb}" width="26" height="26" fill="{c}"/>'); t(xx+36,yb+21,s,22,'#e4e3d8','start'); xx+=70+len(s)*22
t(X(-3),yb+75,'1マス=1歩=約5m。26校・608学科の実データで配置。大学のスキップタイルは、どの店の前でも足元に開く。',22,'#a3abbb','start')
o.append('</svg>'); open('/tmp/town-map.svg','w').write(''.join(o))
W,H=X(x1+1),Y(y0-1)+150
open('/tmp/town-map.js','w').write(f"const{{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();const p=await b.newPage({{viewport:{{width:{W},height:{H}}}}});await p.setContent('<body style=\"margin:0\">'+require('fs').readFileSync('/tmp/town-map.svg','utf8'));await p.screenshot({{path:'{HERE}/town-map.png'}});await b.close()}})()")
json.dump(dict(cell_m=5,paths=[[x,y,k] for (x,y),k in path.items()],signs=[[list(s_[0]),s_[3][:3]] for s_ in SIGNS if s_[3]],balloons=[[round(a),round(b)] for a,b in sq]+[[31,-1]],tower=tower[:2],streets=streets,station=station,shops=[dict(x=x,y=y,facing=f,university=D[i]['university'],faculty=D[i]['faculty'],department=D[i]['department'],group=D[i]['group_id']) for (x,y),(i,f) in shops.items()]),open(HERE/'town-layout.json','w'),ensure_ascii=False)
print(C.Counter(path.values()))

subprocess.run(['node','/tmp/town-map.js'],check=True)
