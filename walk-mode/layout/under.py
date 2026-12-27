# 地下街の地図。強み28個を、同じ学びに一緒に付きやすいものどうしで4つの区画にまとめ、強みごとの部屋にカリキュラムの屋台を並べた断面図にする
# python3 walk-mode/layout/under.py → under-map.png と、まとまりの検査結果
import json, pathlib, re
import numpy as np
from PIL import Image, ImageDraw, ImageFont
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
NAME=['人と関わる','掘り下げて表す','確かめて解く','見渡して組み立てる']; KS=96; COL=['#e06767','#bd46b7','#79bee0','#a7d950']
assert sorted(sum(G,[]))==list(range(n)),'まとまりが変わった。名前と並びを見直す'
if __name__=='__main__':
    pairs=[(lift[i,j],l[i]==l[j]) for i in range(n) for j in range(i)]
    print('まとまり',len(set(l)),'個 モジュラリティ',round(Q,3),'一緒に付く度合い 内',round(np.mean([a for a,b in pairs if b]),2),'外',round(np.mean([a for a,b in pairs if not b]),2))
    for g,nm in zip(G,NAME): print(nm,[(S[i],int(k[i]),len(field[i])) for i in sorted(g,key=lambda i:-k[i])])
    # 部屋に並べる見本の屋台3つ: その強みを先頭に挙げている学びのうち、多くの学科にあり、分野が重ならず、ほかの部屋に出ていないもの
    cnt=[0]*len(C); grp=[set() for _ in C]
    for s in D['shops']:
        for c in set(s[7]+s[8]): cnt[c]+=1; grp[c].add(s[6])
    num=[len({C[c][0] for c in range(len(C)) if i in C[c][4] and cnt[c]}) for i in range(n)]; used=set(); ex={}
    for i in sorted(range(n),key=lambda i:num[i]):
        o=[]; g=set()
        for c in sorted(range(len(C)),key=lambda c:(C[c][4].index(i) if i in C[c][4] else 9,-cnt[c])):
            nm=re.sub(r'（.*?）','',C[c][0])
            if i in C[c][4] and C[c][2] and C[c][2][0] in D['kicon'] and len(nm)<=10 and nm not in used and not grp[c]&g and not re.search('必修|ゼミ|卒業|選ぶ|入門|概論|基礎|実習|演習|プログラミング$|全員|集中|^[0-9]|^語圏',nm): o.append((nm,C[c][2][0])); used.add(nm); g|=grp[c]
            if len(o)==3: break
        ex[i]=o
    CW,RH,GY,TOP=600,204,240,120; X,Y=CW*4,GY+TOP+RH*8+30
    im=Image.open(A/'sky_town.webp').convert('RGB').resize((X,int(X*1024/1536))); bg=Image.new('RGB',(X,Y),'#1b1530'); bg.paste(im.crop((0,im.height-GY-230,X,im.height-230)),(0,0))
    br=Image.open(A/'slab.webp').convert('RGB').resize((170,170)); soil=Image.new('RGB',(X,Y-GY))
    for x in range(0,X,170):
        for y in range(0,Y,170): soil.paste(br,(x,y))
    bg.paste(Image.eval(soil,lambda v:int(v*.32+10)),(0,GY)); wall=Image.open(A/'brick.webp').convert('RGB').resize((110,110))
    def spr(sheet,i,h,x,base):
        x0,y0,w,hh=SP[sheet][i]['box']; s=Image.open(A/f'{sheet}.webp').convert('RGBA').crop((x0,y0,x0+w,y0+hh)); s=s.resize((int(w*h/hh),h),Image.LANCZOS); bg.paste(s,(int(x-s.width/2),int(base-h)),s)
    F=lambda z:ImageFont.truetype(FONT,z); dr=ImageDraw.Draw(bg); INK='#1a1030'; stair=[]
    ST=[(0,-150),(0,150),(1,-150),(1,150),(2,0),(3,-150),(3,150)]   # 階段は地上の7か所を西から順に
    for j,x in enumerate(range(150,X,150)):
        if all(abs(x-(c*CW+CW/2+d))>76 for c,d in ST): spr(f'facade_{j%3+1}',j*3%4 if j%3<2 else j%2,170+j*37%26,x,GY+4)
    for c,(g,nm,col) in enumerate(zip(G,NAME,COL)):
        x0=c*CW+CW/2; g=sorted(g,key=lambda i:-num[i]); yb=GY+TOP+RH*len(g)-22
        for cc,d in ST:   # 地上の階段から区画の広間へ
            if cc!=c: continue
            for b in range(12): dr.rectangle([x0+d*(1-b/16)-26,GY+4+b*9,x0+d*(1-b/16)+26,GY+9+b*9],fill='#d9cf91')
            spr('landmarks',0,124,x0+d,GY+6)
        lx=c*CW+40; dr.rectangle([lx-22,GY+80,lx+22,yb],fill='#3a2a4a',outline=INK,width=5)   # 部屋をつなぐ縦の階段
        for y in range(GY+90,yb-6,13): dr.rectangle([lx-15,y,lx+15,y+5],fill='#b39a6a')
        w=F(36).getlength(nm); dr.rounded_rectangle([c*CW+16,GY+40,(c+1)*CW-16,GY+104],10,fill=col,outline=INK,width=5); dr.text((x0,GY+72),nm,font=F(36),fill=INK,anchor='mm')
        for r,i in enumerate(g):
            L,T,R,B=c*CW+62,GY+TOP+r*RH,(c+1)*CW-16,GY+TOP+r*RH+RH-18
            rm=Image.new('RGB',(R-L,B-T))
            for x in range(0,R-L,110):
                for y in range(0,B-T,110): rm.paste(wall,(x,y))
            t=tuple(int(col[k:k+2],16) for k in(1,3,5)); a=np.array(rm,float); xx=np.linspace(-1,1,R-L)[None,:,None]; yy=np.linspace(0,1,B-T)[:,None,None]
            a=(a*.45+np.array(t)*.12+np.array([92,58,30])*(1-xx**2*.6)*(1-abs(yy-.35))*.8).clip(0,255); rm=Image.fromarray(a.astype('uint8')); mk=Image.new('L',rm.size,0); ImageDraw.Draw(mk).rounded_rectangle([0,0,rm.width-1,rm.height+30],26,fill=255)
            bg.paste(rm,(L,T),mk); dr.rounded_rectangle([L,T,R,B],26,outline=INK,width=6); dr.rectangle([L+3,B-12,R-3,B],fill='#8d5b43',outline=INK,width=3); dr.rectangle([L-12,B-74,L+8,B-12],fill='#5a3a36',outline=INK,width=3)
            s=43; x,y=L+72,T+70; dr.ellipse([x-s-6,y-s-6,x+s+6,y+s+6],fill=INK); dr.ellipse([x-s-3,y-s-3,x+s+3,y+s+3],fill=col); ic=Image.open(W.parent/'assets'/'strengths'/f'{ids[i]}.png').convert('RGBA').resize((2*s-4,2*s-4),Image.LANCZOS); mk=Image.new('L',ic.size,0); ImageDraw.Draw(mk).ellipse([0,0,ic.width-1,ic.height-1],fill=255); base=Image.new('RGBA',ic.size,'#f3efdc'); base.alpha_composite(ic); bg.paste(base,(x-s+2,y-s+2),mk)
            dr.text((L+72,B-46),f'{num[i]}の学び',font=F(22),fill='#ffe9b0',anchor='mm',stroke_width=4,stroke_fill=INK)
            f=F(28); w=f.getlength(S[i]); px=L+140; dr.rounded_rectangle([px,T+12,px+w+24,T+50],7,fill='#f3efdc',outline=INK,width=3); dr.text((px+12+w/2,T+31),S[i],font=f,fill='#252945',anchor='mm')
            for q,(lb,code) in enumerate(ex[i]):
                sx=L+198+q*127; sh,kx,ky=D['kicon'][code]; k=Image.open(W.parent/'assets'/'kaken-icons'/f'kakenhi_icons_{sh:02d}.png').convert('RGB').crop((kx,ky,kx+KS,ky+KS)).resize((62,62),Image.LANCZOS)
                dr.rectangle([sx-37,T+70,sx+37,T+128],fill='#5a3a36',outline=INK,width=3); bg.paste(k,(sx-31,T+66)); dr.rectangle([sx-32,T+65,sx+31,T+128],outline=INK,width=3)
                for h in range(6): dr.rectangle([sx-48+h*16,T+56,sx-33+h*16,T+72],fill=(col if h%2 else '#f3efdc'),outline=INK,width=2)   # 日よけ
                z=20
                rows=[lb] if len(lb)<=5 else [lb[:(len(lb)+1)//2],lb[(len(lb)+1)//2:]]
                dr.rectangle([sx-60,T+130,sx+60,B-13],fill='#f3efdc',outline=INK,width=3)
                for h,t2 in enumerate(rows): dr.text((sx,(T+130+B-13)/2+(h-(len(rows)-1)/2)*20),t2,font=F(z),fill='#252945',anchor='mm')
    bg.save(H/'under-map.png'); bg.resize((2000,int(2000*Y/X)),Image.LANCZOS).save(A/'under_map.webp',quality=82)
    print({S[i]:(num[i],[e[0] for e in ex[i]]) for i in range(n)})
