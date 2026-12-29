# raw/ の原本から ready/ の画像と、切り分け位置の一覧 sprites.json を作る。python3 walk-mode/assets/prepare.py
import json, pathlib
import numpy as np
from PIL import Image
H=pathlib.Path(__file__).resolve().parent; RAW,OUT=H/'raw',H/'ready'; OUT.mkdir(exist_ok=True)
GRID=dict(facade_1=2,facade_2=2,facade_3=2,landmarks=2,transport=2,props=4,guide_cart=4,room_props=4,back=2,facade_1_alt=2,facade_2_alt=2,facade_3_alt=2,back_alt=2)
# 犬は assets/mascot/dog/build.py で束ねる
M={}
def board(p,need,x0,y0):   # 明るい無地が横に長く続く行をまとめて看板とみなす
    ok=(p[...,3]>200)&(p[...,0]>205)&(p[...,1]>195)&(p[...,2]>150); L=[]
    for y,r in enumerate(ok):
        k=np.concatenate(([0],r,[0])); d=np.flatnonzero(np.diff(k)); s,e=d[::2],d[1::2]
        if len(s) and (e-s).max()>=need: i=(e-s).argmax(); L.append((y,s[i],e[i]))
    g=max(np.split(np.array(L),np.where(np.diff([l[0] for l in L])>2)[0]+1),key=len)
    return [int(x0+np.median(g[:,1])),int(y0+g[0,0]),int(np.median(g[:,2]-g[:,1])),int(g[-1,0]-g[0,0]+1)]
def cuts(al,k,c,ax):   # 升目の境目を、絵のない列（行）に寄せる
    p=al.sum(ax); o=[0]
    for i in range(1,k):
        m=round(i*c); r=range(max(0,m-45),min(len(p),m+46)); o.append(min(r,key=lambda v:(p[v]>0,p[v],abs(v-m))))
    return o+[len(p)]
for n,k in GRID.items():
    im=Image.open(RAW/f'{n}.png').convert('RGBA'); a=np.array(im); c=im.width/k; cells=[]; op=a[...,3]>40; Y=cuts(op,k,c,1)
    for r in range(k):
        X=cuts(op[Y[r]:Y[r+1]],k,c,0)
        for q in range(k):
            x0,y0,x1,y1=X[q],Y[r],X[q+1],Y[r+1]; al=a[y0:y1,x0:x1,3]>40
            ys,xs=np.where(al); e=dict(cell=[x0,y0,x1-x0,y1-y0],box=[int(x0+xs.min()),int(y0+ys.min()),int(np.ptp(xs)+1),int(np.ptp(ys)+1)])
            e['edge']=[int(al[:,0].sum()),int(al[:,-1].sum()),int(al[0].sum()),int(al[-1].sum())]
            if n.startswith('facade') or (n=='landmarks' and len(cells) in(1,2)):   # 無地の看板の位置
                e['sign']=board(a[y0:y1,x0:x1].astype(int),380 if n.startswith('facade') else 190,x0,y0)
            cells.append(e)
    M[n]=cells; im.save(OUT/f'{n}.webp',quality=90,method=4)
def seamless(t,b=48):   # 端どうしを重ねて、並べたときの継ぎ目を消す
    t=t.astype(float)
    for _ in(0,1):
        w=t.shape[1]; f=np.linspace(0,1,b)[None,:,None]; o=t[:,:w-b].copy(); o[:,:b]=t[:,:b]*f+t[:,w-b:]*(1-f); t=o.transpose(1,0,2)
    return t.clip(0,255).astype('uint8')
im=Image.open(RAW/'tiles.png').convert('RGB'); c=im.width//2
for i,n in enumerate(('cobble','grass','slab','brick')):
    t=np.array(im)[i//2*c+3:(i//2+1)*c-3,i%2*c+3:(i%2+1)*c-3]; Image.fromarray(seamless(t) if n in('cobble','grass') else t).resize((512,512),Image.LANCZOS).save(OUT/f'{n}.webp',quality=88,method=4)
# 第2便の模様。升目の縁に濃い線があるので少し内側で切る。名前は左上から右へ
for f,N in dict(wall_1=('w_brick','w_plaster','w_stone','w_plank'),wall_2=('w_slate','','w_hedge','w_ivy'),room_tiles=('r_floor','r_check','r_beam','r_panel'),
    room_wall_1=('p_kotoba','p_hyogen','p_keisan','p_shizen'),room_wall_2=('p_inochi','p_shakai','p_hiroba','')).items():
    a=np.array(Image.open(RAW/f'{f}.png').convert('RGB')); c=a.shape[0]//2
    for i,n in enumerate(N):
        if n: t=a[i//2*c+7:(i//2+1)*c-7,i%2*c+7:(i%2+1)*c-7]; Image.fromarray(t).resize((512,512),Image.LANCZOS).save(OUT/f'{n}.webp',quality=86,method=4)
for n in('sky_town','sky_under','sky_kotoba','sky_hyogen','sky_keisan','sky_shizen','sky_inochi','sky_shakai'):
    t=np.array(Image.open(RAW/f'{n}.png').convert('RGB')); print(n,'左右の端の差',np.abs(t[:,0].astype(int)-t[:,-1]).mean().round(1),'隣の列の差',np.abs(t[:,0].astype(int)-t[:,1]).mean().round(1)); Image.fromarray(t).save(OUT/f'{n}.webp',quality=88,method=4)
json.dump(M,open(OUT/'sprites.json','w'),separators=(',',':'))
for n,l in M.items(): print(n,[(e['box'][2:],e['edge'] if any(e['edge']) else '',e.get('sign')) for e in l])
import sides; sides.main()   # 店の側面と、背面の絵の番号、屋根の高さ
