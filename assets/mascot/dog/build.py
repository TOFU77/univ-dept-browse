# 原本2枚（walk-mode/assets/raw/dog.png、dog_2.png）から、全32コマの dog.webp と dog.json を作る
# python3 assets/mascot/dog/build.py  そのあと scripts/build_site.py で docs/ へコピーする
import json, pathlib
import numpy as np
from PIL import Image
H=pathlib.Path(__file__).resolve().parent; RAW=H.parents[2]/'walk-mode'/'assets'/'raw'
N=256; S=314; FOOT=25   # 出力の1コマ、原本の1コマ、足元の余白（原本の画素）
def cuts(al,ax):        # 升目の境目を、絵のない列（行）に寄せる
    p=al.sum(ax); o=[0]
    for i in range(1,4):
        m=round(i*len(p)/4); o.append(min(range(m-45,m+46),key=lambda v:(p[v]>0,p[v],abs(v-m))))
    return o+[len(p)]
sheet=Image.new('RGBA',(N*8,N*4)); f=0
for name in('dog','dog_2'):
    im=Image.open(RAW/f'{name}.png').convert('RGBA'); al=np.array(im)[...,3]>40; Y=cuts(al,1)
    for r in range(4):
        X=cuts(al[Y[r]:Y[r+1]],0)
        for q in range(4):
            a=al[Y[r]:Y[r+1],X[q]:X[q+1]]; ys,xs=np.where(a); x0,y0,w,h=int(X[q]+xs.min()),int(Y[r]+ys.min()),int(np.ptp(xs))+1,int(np.ptp(ys))+1
            # 足元の高さと左右の中心をそろえる。光の線が付くコマの左右と、跳ねるコマの高さは原本のまま
            c=Image.new('RGBA',(S,S)); own=f in(13,14,15); c.paste(im.crop((x0,y0,x0+w,y0+h)),(x0-X[q] if own else (S-w)//2, y0-Y[r] if f==14 else S-FOOT-h))
            sheet.paste(c.resize((N,N),Image.LANCZOS),(f%8*N,f//8*N)); f+=1
sheet.save(H/'dog.webp',quality=90,method=6)
names=[f'{a}-{i}' for a in('walk-back','walk-side','walk-front') for i in range(4)]+['sit','point','joy','sleep']+[f'{a}-{i}' for a in('walk-back-side','walk-front-side') for i in range(4)]+['stand-back','stand-back-side','stand-side','stand-front-side','stand-front','sit-down','sit-look','sit-tilt']
walk=lambda a:dict(loop=True,steps=[[a+i,130] for i in range(4)])
still=lambda a:dict(loop=True,steps=[[a,1000]])
anims={'idle':dict(loop=True,steps=[[12,3000],[30,1300],[12,2200],[31,1200],[12,3000],[30,1300,1],[12,2400]]),
 'walk-back':walk(0),'walk-back-side':walk(16),'walk-side':walk(4),'walk-front-side':walk(20),'walk-front':walk(8),
 'turn':dict(loop=True,steps=[[24,220],[25,160],[26,160],[27,160],[28,220],[27,160,1],[26,160,1],[25,160,1]]),
 'sit-down':dict(loop=False,steps=[[28,260],[29,220],[12,700]]),'joy':dict(loop=False,steps=[[14,1050]]),'point':dict(loop=False,steps=[[13,2400]]),
 'stand':still(28),'sit':still(12),'sleep':still(15)}
json.dump(dict(image='dog.webp',frame=[N,N],columns=8,rows=4,foot=round(1-FOOT/S,4),facing='right',note='steps は [コマ番号, 表示する長さ(ms), 1なら左右反転]。左向きは反転して使う',frames=names,anims=anims),open(H/'dog.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
assert f==len(names)==32
