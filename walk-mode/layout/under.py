# 地下道の下描き。強み28個を、同じ学びに一緒に付きやすいものどうしで4つにまとめ、木の根の形の地図にする
# python3 walk-mode/layout/under.py → under-map.png と、まとまりの検査結果
import json, math, pathlib, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FONT='/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf'
H=pathlib.Path(__file__).resolve().parent; W=H.parent; A=W/'assets'/'ready'
D=json.load(open(W/'prototype'/'walk-data.json')); SP=json.load(open(A/'sprites.json'))
ids=[s[0] for s in D['strengths']]; S=[s[1] for s in D['strengths']]; C=D['concepts']; n=len(S)
M=np.array([[t in c[4] for t in range(n)] for c in C],float); k=M.sum(0); co=M.T@M; np.fill_diagonal(co,0)
lift=co*len(C)/np.outer(k,k); field=[set() for _ in S]
for s in D['shops']:
    for c in s[7]+s[8]:
        for t in C[c][4]: field[t].add(s[6])
r=co.sum(1); m=r.sum(); B=co-np.outer(r,r)/m
def q(l): l=np.array(l); return (B*(l[:,None]==l)).sum()/m
best=(-1,None)
for seed in range(60):   # モジュラリティを上げる局所移動
    g=np.random.default_rng(seed); l=list(g.integers(0,8,n)); go=True
    while go:
        go=False
        for i in g.permutation(n):
            v=[sum(B[i,j] for j in range(n) if j!=i and l[j]==c) for c in range(8)]; c=int(np.argmax(v))
            if v[c]>v[l[i]]+1e-9: l[i]=c; go=True
    if q(l)>best[0]: best=(q(l),l)
Q,l=best; at={s:i for i,s in enumerate(S)}
# 左から右へ、つながりの強いまとまりを隣に置く。名前は中身を見て付けた
G=[[at[x] for x in S if l[at[x]]==l[at[a]]] for a in('気持ちに寄り添う','じっくり掘り下げる','数字で確かめる','全体を見渡す')]
NAME=['人と関わる','掘り下げて表す','確かめて解く','見渡して組み立てる']; COL=['#e06767','#bd46b7','#79bee0','#a7d950']
assert sorted(sum(G,[]))==list(range(n)),'まとまりが変わった。名前と並びを見直す'
if __name__=='__main__':
    pairs=[(lift[i,j],l[i]==l[j]) for i in range(n) for j in range(i)]
    print('まとまり',len(set(l)),'個 モジュラリティ',round(Q,3),'一緒に付く度合い 内',round(np.mean([a for a,b in pairs if b]),2),'外',round(np.mean([a for a,b in pairs if not b]),2))
    for g,nm in zip(G,NAME): print(nm,[(S[i],int(k[i]),len(field[i])) for i in sorted(g,key=lambda i:-k[i])])
    random.seed(4); X,Y=2000,1430; GY=330; Z=2
    im=Image.open(A/'sky_town.webp').convert('RGB').resize((X,int(X*1024/1536))); im=im.crop((0,im.height-GY-190,X,im.height-190)); bg=Image.new('RGB',(X,Y),'#1b1530'); bg.paste(im,(0,0))
    t=Image.open(A/'sky_under.webp').convert('RGB'); br=Image.open(A/'slab.webp').convert('RGB').resize((170,170))
    soil=Image.new('RGB',(X,Y-GY))
    for x in range(0,X,170):
        for y in range(0,Y,170): soil.paste(br,(x,y))
    a=np.array(soil,float); dep=np.linspace(0,1,a.shape[0])[:,None,None]; a=a*np.array([.34,.25,.42])*(1-.55*dep)+np.array([22,12,34])*(.6+.4*dep); bg.paste(Image.fromarray(a.clip(0,255).astype('uint8')),(0,GY))
    def spr(sheet,i,h,x,base):
        x0,y0,w,hh=SP[sheet][i]['box']; s=Image.open(A/f'{sheet}.webp').convert('RGBA').crop((x0,y0,x0+w,y0+hh)); s=s.resize((int(w*h/hh),h),Image.LANCZOS); bg.paste(s,(int(x-s.width/2),int(base-h)),s)
    ST=[90,330,560,1000-190,1000+330,1580,1850]   # 階段は地上の7か所を西から順に
    for j,x in enumerate(range(190,X,118)):
        if abs(x-1000)>150 and all(abs(x-u)>70 for u in ST): spr(f'facade_{j%3+1}',j*3%4 if j%3<2 else j%2,150+j*37%26,x,GY+4)
    spr('props',2,330,1000,GY+14)
    for x in ST: spr('landmarks',0,112,x,GY+6)
    # 強みの位置: 学びの多いものほど浅い
    pos={}; cx=[285,775,1265,1755]
    slot=[(-120,0),(125,45),(-10,165),(-150,265),(150,275),(5,380),(-140,500),(135,520)]
    for g,x0 in zip(G,cx):
        for i,(dx,dy) in zip(sorted(g,key=lambda i:-k[i]),slot): pos[i]=(x0+dx*(1 if len(g)>5 else .72),560+dy*1.42)
    big=Image.new('RGBA',(X*Z,Y*Z)); dr=ImageDraw.Draw(big)
    def root(p,c,w0,w1,wob=16,tint=None):   # 先細りのうねる根
        (x0,y0),(x1,y1)=p,c; ph=random.random()*6; d=math.hypot(x1-x0,y1-y0); nx,ny=-(y1-y0)/d,(x1-x0)/d; N=int(d/2.5); pts=[]
        for a in range(N+1):
            u=a/N; e=u*u*(3-2*u); x=x0+(x1-x0)*(u*.55+e*.45); y=y0+(y1-y0)*(u**.85); o=math.sin(u*math.pi)*math.sin(u*7+ph)*wob; pts.append((x+nx*o,y+ny*o,w0+(w1-w0)*u))
        for col,ex in((('#1a1030'),7),('#5a3a36',0)) if not tint else (('#1a1030',4),(tint,0)):
            for x,y,w in pts: w+=ex; dr.ellipse([(x-w/2)*Z,(y-w/2)*Z,(x+w/2)*Z,(y+w/2)*Z],fill=col)
        for x,y,w in pts[::2]:
            if w>7: dr.ellipse([(x-w*.32)*Z,(y-w*.36)*Z,(x+w*.12)*Z,(y+w*.02)*Z],fill='#8d5b43' if not tint else None)
        return pts
    for g,x0,c in zip(G,cx,COL):
        o=sorted(g,key=lambda i:-k[i]); hub=(x0,GY+130); root((1000,GY-4),hub,64,34,20); done=[('h',hub)]
        for i in o:   # すでにある根のうち、近くて縁の深いものから伸びる
            b=min(done,key=lambda d:math.dist(d[1],pos[i])*(1.25-.25*min(2,lift[i,d[0]] if d[0]!='h' else 1))+(0 if d[1][1]<pos[i][1] else 900)); root(b[1],pos[i],26 if b[0]=='h' else 18,13,14); done.append((i,pos[i]))
        for i in o:
            for a in range(len(field[i])):   # ひげ根の先の灯り1つが、学びに出会える分野1つ
                an=(a+.5)/len(field[i])*math.pi*2; R=78+(a%3)*13; x,y=pos[i]; p=(x+math.cos(an)*R,y+math.sin(an)*R*.86); dr.line([x*Z,y*Z,p[0]*Z,p[1]*Z],fill='#5a3a36',width=5); dr.ellipse([(p[0]-4.5)*Z,(p[1]-4.5)*Z,(p[0]+4.5)*Z,(p[1]+4.5)*Z],fill='#ffd98a',outline='#a8642e',width=2)
    X2=sorted(((lift[i,j],i,j) for i in range(n) for j in range(i) if l[i]!=l[j] and co[i,j]>=8 and math.dist(pos[i],pos[j])<720),reverse=True)[:8]
    for v,i,j in X2:   # 抜け道: まとまりをまたいで一緒に付きやすい強み
        N=int(math.dist(pos[i],pos[j])/15)
        for a in range(N+1):
            u=a/N; x=pos[i][0]*(1-u)+pos[j][0]*u; y=pos[i][1]*(1-u)+pos[j][1]*u+math.sin(u*math.pi)*34; dr.ellipse([(x-3.4)*Z,(y-3.4)*Z,(x+3.4)*Z,(y+3.4)*Z],fill='#fff6d8')
    for a,x in enumerate(ST):   # 階段から近いまとまりへ
        h=min(cx,key=lambda c:abs(c-x)); N=26
        for b in range(N): dr.rectangle([(x+(h-x)*b/N*.8-9)*Z,(GY+8+b*5)*Z,(x+(h-x)*b/N*.8+9)*Z,(GY+11+b*5)*Z],fill='#d9cf91')
    glow=big.filter(ImageFilter.GaussianBlur(9)); bg=bg.convert('RGBA'); big=big.resize((X,Y),Image.LANCZOS); bg.alpha_composite(big)
    F=lambda z:ImageFont.truetype(FONT,z); dr=ImageDraw.Draw(bg)
    for g,c in zip(G,COL):
        for i in g:
            x,y=pos[i]; s=44; dr.ellipse([x-s-6,y-s-6,x+s+6,y+s+6],fill='#1a1030'); dr.ellipse([x-s-2,y-s-2,x+s+2,y+s+2],fill=c); ic=Image.open(W.parent/'assets'/'strengths'/f'{ids[i]}.png').convert('RGBA').resize((2*s-8,2*s-8),Image.LANCZOS); mk=Image.new('L',ic.size,0); ImageDraw.Draw(mk).ellipse([0,0,ic.width-1,ic.height-1],fill=255); base=Image.new('RGBA',ic.size,'#f3efdc'); base.alpha_composite(ic); bg.paste(base,(int(x-s+4),int(y-s+4)),mk)
    for g in G:
        for i in g:
            x,y=pos[i]; f=F(23); w=f.getlength(S[i]); dr.rounded_rectangle([x-w/2-10,y+44,x+w/2+10,y+78],6,fill='#f3efdc',outline='#1a1030',width=3); dr.text((x,y+61),S[i],font=f,fill='#252945',anchor='mm')
    for x,nm,c in zip(cx,NAME,COL): f=F(32); w=f.getlength(nm); dr.rounded_rectangle([x-w/2-18,GY+104,x+w/2+18,GY+156],8,fill=c,outline='#1a1030',width=4); dr.text((x,GY+130),nm,font=f,fill='#1a1030',anchor='mm')
    bg=bg.convert('RGB'); bg.save(H/'under-map.png'); bg.resize((1400,int(1400*Y/X)),Image.LANCZOS).save(A/'under_map.webp',quality=84); print('抜け道',[(S[i],S[j],round(v,1)) for v,i,j in X2])
