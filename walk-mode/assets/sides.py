# 店の側面を、正面の絵から組む。python3 walk-mode/assets/sides.py（prepare.py の最後にも流れる）
# 上の階: 正面の端から柱までを切り出し、裏返して二間にする。下の階: 正面の柱と足元のあいだに、壁の素材をはめる。
# 座標は、正面1軒を余白なしで切り出した絵の画素。手順は design.md の「建物の側面」
import json, pathlib
import numpy as np
from PIL import Image
H = pathlib.Path(__file__).resolve().parent; RAW, OUT = H/'raw', H/'ready'
W, WALL, COLS = 376, 406, 6          # 側面1枚の幅と高さ。店の奥行き .68、壁の高さ .74 を正面と同じ細かさにした画素数
LINE = np.array([37, 41, 69.])       # 絵の輪郭線の色
# 店: up=上の階の[左, 右の柱の中心]、post=飾りのない柱を写して端に足す[左, 右, 続きの左]、top=上端、sign=看板の[上, 下]、
#     pier=下の階の柱[左, 右, 上, 下]、wall=素材、tone=壁の色を拾う所[左, 上, 幅, 高さ]か色
SPEC = {
 'facade_1,0': dict(up=[30, 206], sign=[300, 356], pier=[30, 56, 412, 480], wall='brick', tone=[192, 205, 28, 80]),
 'facade_1,1': dict(up=[28, 205], sign=[288, 348], pier=[28, 55, 405, 470], wall='plaster', tone=[200, 185, 22, 60]),
 'facade_1,2': dict(up=[78, 190], post=[172, 208, 78], sign=[312, 372], pier=[35, 70, 385, 480], wall='stone', tone=[90, 378, 100, 14]),
 'facade_1,3': dict(up=[80, 190], post=[176, 204, 80], sign=[324, 380], pier=[28, 62, 448, 490], wall='stone', tone=[134, 124, 166]),
 'facade_2,0': dict(up=[207, 363], post=[28, 55, 207], sign=[315, 372], pier=[28, 55, 427, 498], wall='brick', tone=[206, 210, 16, 80]),
 'facade_2,1': dict(up=[30, 203], sign=[314, 372], pier=[212, 240, 470, 555], wall='ivy'),
 'facade_2,2': dict(up=[80, 195], post=[177, 212, 80], sign=[312, 372], pier=[35, 70, 385, 480], wall='stone', tone=[90, 378, 100, 14]),
 'facade_2,3': dict(up=[72, 195], post=[180, 210, 72], sign=[318, 374], pier=[28, 62, 438, 482], wall='stone', tone=[158, 146, 172]),
 'facade_3,0': dict(up=[30, 218], sign=[318, 376], pier=[30, 58, 430, 500], wall='plaster', tone=[185, 205, 14, 60]),
 'facade_3,1': dict(up=[28, 205], sign=[290, 348], pier=[28, 55, 405, 470], wall='plaster', tone=[200, 185, 22, 60]),
 'facade_3,2': dict(up=[80, 195], post=[177, 212, 80], sign=[312, 372], pier=[35, 70, 385, 480], wall='stone', tone=[90, 378, 100, 14]),
 'facade_3,3': dict(up=[82, 197], post=[180, 214, 82], sign=[334, 392], pier=[28, 52, 400, 500], wall='stone', tone=[172, 235, 8, 70]),
 'facade_1_alt,0': dict(up=[30, 205], sign=[324, 380], pier=[28, 55, 430, 492], wall='brick', tone=[180, 250, 30, 50]),
 'facade_1_alt,1': dict(up=[20, 203], sign=[274, 330], pier=[22, 50, 380, 440], wall='plaster', tone=[230, 206, 192]),
 'facade_1_alt,2': dict(up=[78, 197], post=[180, 214, 78], sign=[322, 380], pier=[30, 68, 425, 490], wall='stone', tone=[100, 382, 90, 12]),
 'facade_1_alt,3': dict(up=[72, 194], post=[179, 209, 72], sign=[338, 394], pier=[28, 62, 455, 495], wall='stone', tone=[166, 235, 9, 70]),
 'facade_2_alt,0': dict(up=[207, 352], post=[20, 48, 207], top=208, sign=[324, 382], pier=[20, 50, 430, 495], wall='brick', tone=[204, 215, 14, 100]),
 'facade_2_alt,1': dict(up=[20, 215], sign=[322, 380], pier=[232, 260, 472, 560], wall='ivy'),
 'facade_2_alt,2': dict(up=[20, 214], sign=[335, 394], pier=[26, 62, 402, 505], wall='plaster', tone=[204, 230, 20, 80]),
 'facade_2_alt,3': dict(up=[25, 215], sign=[336, 394], pier=[214, 246, 495, 550], wall='plaster', tone=[234, 212, 196]),
 'facade_3_alt,0': dict(up=[25, 235], sign=[320, 378], pier=[28, 60, 435, 505], wall='plaster', tone=[228, 230, 6, 70]),
 'facade_3_alt,1': dict(up=[25, 200], sign=[322, 378], pier=[28, 48, 435, 508], wall='plaster', tone=[183, 215, 20, 50]),
}
# 背面の絵の番号。正面の素材に合わせる
BACK = {'brick': 0, 'plaster': 1, 'stone': 2, 'ivy': 3}
# 素材: [絵, 正面のドットに合わせる1枚の幅, 切り出す所（512角の中。飾りや梁を外す）]
MAT = {'brick': ('w_brick', 300, None), 'stone': ('w_stone', 250, None), 'ivy': ('w_ivy', 330, None), 'plaster': ('w_plaster', 512, (160, 114, 232, 200))}


def material(name, w, h, rgb):
    f, size, box = MAT[name]; t = Image.open(OUT/f'{f}.webp').convert('RGB')
    if box: t = t.crop(box)
    else: t = t.resize((size, size), Image.LANCZOS)
    t = np.array(t).astype(float)
    if box: t = np.concatenate([t, t[:, ::-1]], 1); t = np.concatenate([t, t[::-1]], 0)
    t = np.tile(t, (h//t.shape[0]+1, w//t.shape[1]+1, 1))[:h, :w]
    if rgb is None: return t
    g = t.mean(2, keepdims=True); g = 1+(g/g.mean()-1)*.7   # 明暗の差を弱めて、正面の色へ寄せる。元の色を4分の1残す
    return (g*np.array(rgb)*.75+t*.25).clip(0, 255)


def fit(a, w, h): return np.array(Image.fromarray(a.clip(0, 255).astype('uint8')).resize((w, h), Image.LANCZOS)).astype(float)


def solid(a):   # 絵の外側の透明な所を、輪郭のすぐ内側の色でうめる
    a = a.copy()
    for r in a:
        o = np.flatnonzero(r[:, 3] > 200)
        if len(o): r[:o[0]+7] = r[min(o[0]+7, len(r)-1)]; r[o[-1]-6:] = r[max(o[-1]-7, 0)]
    return a[..., :3].astype(float)


def side(a, s):
    h = a.shape[0]; top = s.get('top', h-WALL); t, b = s['sign']; p = solid(a); out = np.zeros((WALL, W, 3))
    q = s.get('tone'); rgb = None if q is None else q if len(q) == 3 else np.median(a[q[1]:q[1]+q[3], q[0]:q[0]+q[2], :3].reshape(-1, 3), 0)
    y1, y2 = t-(h-WALL), b-(h-WALL)
    # 上の階
    u, k = s['up'], s.get('post'); z = p[top:t, u[0]:u[1]]
    if k: z = np.concatenate([p[top:t, k[0]:k[1]], p[top:t, k[2]:u[1]]], 1)
    out[:y1] = fit(np.concatenate([z, z[:, ::-1]], 1), W, y1)
    # 看板の跡から足元まで。素材をはめ、上と左に影を付ける
    out[y1:] = material(s['wall'], W, WALL-y1, rgb); l, r, c, d = s['pier']; w = r-l; mid = (W-w)//2
    foot = p[h-46:h-2, 108:166]; foot = np.concatenate([foot, foot[:, ::-1]], 1); foot = np.tile(foot, (1, 4, 1))[:, :W]; f = WALL-44
    post = p[c:d, l:r]; post = np.concatenate([post, post[::-1]], 0); post = np.tile(post, (4, 1, 1))[:WALL-y2]
    for x, e in ((w, mid), (mid+w, W-w)):
        g = out[y2+9:f, x:e]; g[:12] *= np.linspace(.55, 1, 12)[:, None, None]; g[:, :9] *= np.linspace(.6, 1, 9)[None, :, None]
        for o in (np.s_[:, :3], np.s_[:, -3:], np.s_[-3:]): g[o] = LINE
    out[f:] = foot; out[y1:y1+3] = LINE
    for x in (0, mid, W-w): out[y2:, x:x+w] = post if x < W-w else post[:, ::-1]
    # 看板の高さの帯。柱の色で横に通す
    m = np.median(post.reshape(-1, 3), 0)
    for i, (n, v) in enumerate(((3, 0), (9, 1.12), (5, .82), (3, 0))): y = y2-10+(0, 3, 12, 17)[i]; out[y:y+n] = m*v if v else LINE
    return Image.fromarray(out.clip(0, 255).astype('uint8'))


def ridge(ims, width=1.03, eave=.74, half=.5, flat=.16):   # 寄棟の棟の高さ。正面と背面の輪郭からはみ出さない、いちばん高い所
    best = 9
    for im in ims:
        a = np.array(im)[..., 3] > 120; h, w = a.shape; u = width/w; t = np.array([(h-np.flatnonzero(c)[0])*u if c.any() else 0 for c in a.T]); x = abs((np.arange(w)+.5)*u-width/2); m = x <= half-.03; top = eave+.03
        for R in np.arange(eave+.03, 1.12, .01):
            if (t[m] < np.where(x <= flat, R, eave+(R-eave)*(half-x)/(half-flat))[m]-.005).mean() < .02: top = R
        best = min(best, top)
    return round(float(best), 2)


def main():
    M = json.loads((OUT/'sprites.json').read_text()); n = len(SPEC); S = Image.new('RGB', (W*COLS, WALL*-(-n//COLS))); at = {}; ims = {}
    for i, (k, s) in enumerate(SPEC.items()):
        f, j = k.split(','); x, y, w, h = M[f][int(j)]['box']; im = ims.setdefault(f, Image.open(RAW/f'{f}.png').convert('RGBA'))
        x0, y0 = i % COLS*W, i//COLS*WALL; front = im.crop((x, y, x+w, y+h)); S.paste(side(np.array(front), s), (x0, y0))
        b = BACK[s['wall']]; g = 'back'+('_alt' if 'alt' in f else ''); X, Y, C, D = M[g][b]['box']; back = ims.setdefault(g, Image.open(RAW/f'{g}.png').convert('RGBA')).crop((X, Y, X+C, Y+D))
        at[k.replace('facade_', '')] = dict(at=[x0, y0, W, WALL], back=b, ridge=ridge([front, back]))
    S.save(OUT/'sides.webp', quality=80, method=4); M['sides'] = at; (OUT/'sprites.json').write_text(json.dumps(M, separators=(',', ':'))); print('sides', S.size, {k: v['ridge'] for k, v in at.items()})


if __name__ == '__main__': main()
