"""드캐 텍스처의 그림 글자를 한글로 바꿔 work/new_jp/ 에 다시 압축해 쓴다.
좌표·문구는 PS2 저장소 translation/images.txt 를 그대로 쓰고(배치가 같다), 그리기도 저장소 draw.py 를 쓴다.
python tools/tex_ko.py [파일이름 ...]     미리보기: work/tex/ko_*.png"""
import os, sys, hashlib, types
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import texio
import draw as DR
from multiprocessing import Pool

W = texio.W; R = os.path.dirname(W)
FONT = os.environ.get("CVS2DC_FONT", "C:/Windows/Fonts/NotoSansKR-VF.ttf")
WEIGHT = {"B": "Bold", "E": "Black", "H": "Black"}

def font(key, size):
    f = ImageFont.truetype(FONT, size); f.set_variation_by_name(WEIGHT[key]); return f
DR.FN = {k: k for k in "BEH"}; DR.FN["G"] = "B"
DR.ImageFont = types.SimpleNamespace(truetype=font)

def pack(rgba, fmt):
    r, g, b = (np.clip(rgba[..., i], 0, 255) for i in range(3)); a = np.clip(rgba[..., 3] / 128, 0, 1)
    q = lambda v, n: np.round(v * n / 255).astype(np.int64)
    if fmt == 565: return q(r, 31) << 11 | q(g, 63) << 5 | q(b, 31)
    return np.round(a * 15).astype(np.int64) << 12 | q(r, 15) << 8 | q(g, 15) << 4 | q(b, 15)

def rgba128(v, fmt):
    c = texio.unpack(v, fmt).astype(float); c[..., 3] = np.round(c[..., 3] * 128 / 255); return c

class Tex:
    """draw.py 의 T 흉내: a = 색 번호, p = 색표(알파 0~128). 새 색은 색표에 덧붙인다."""
    def __init__(s, v, fmt):
        s.fmt = fmt; s.vals, inv = np.unique(v, return_inverse=True)
        s.a = inv.reshape(v.shape).astype(int); s.o = s.a.copy(); s.p = rgba128(s.vals, fmt); s.log = []
    def pix(s, box): x0, y0, x1, y1 = box; return s.p[s.a[y0:y1, x0:x1]]
    def index(s, v):
        new = np.setdiff1d(v, s.vals)
        if len(new):
            s.vals = np.concatenate([s.vals, new.astype(s.vals.dtype)]); s.p = np.concatenate([s.p, rgba128(new, s.fmt)])
        order = np.argsort(s.vals); return order[np.searchsorted(s.vals[order], v)]
    def put(s, box, rgba, cand, m=None):
        x0, y0, x1, y1 = box; r = s.index(pack(rgba, s.fmt)); v = s.a[y0:y1, x0:x1]
        if m is None: v[:] = r
        else: v[m] = r[m]
    def values(s): return s.vals[s.a].astype("<u2")

def bgof(t, box, o=None):
    if o and o["B"]: return DR.near(t, o["B"])
    x0, y0, x1, y1 = box; a = t.a[y0:y1, x0:x1].ravel(); n = np.bincount(a, minlength=len(t.p))
    z = n * (t.p[:, 3] <= 4)
    return int(z.argmax()) if z.sum() > .04 * len(a) else int(n.argmax())
DR.bgof = bgof

LAY = DR.load(os.path.join(R, "translation/images.txt"))

def layout(num, k=None, keep=None, drop=None):
    """images.txt 의 @num.k 구역(여러 개면 모두) → [(줄, 옵션)]"""
    out = []
    for kk, lines, o in LAY[num]:
        if k is not None and kk != k: continue
        L = [l for l in lines if (keep is None or keep(l)) and (drop is None or not drop(l))]
        out.append((L, o))
    assert out, (num, k)
    return out

def run(t, num, k=None, keep=None, drop=None):
    """draw.run 의 줄 처리부를 Tex 에 적용"""
    import re
    for lines, base in layout(num, k, keep, drop):
        for ln in lines:
            h, b = ln.split("|", 1); b = b.strip(); h = h.split()
            b = b.replace("98 컨트롤러", "98 컨트롤 208 ''")   # 게임이 L 자리(208~224)를 두 번 겹쳐 그린다
            if b.startswith("해당_버튼"): h.append("R")        # 두 조각이 이어지도록
            if b.startswith("변경할_수"): h.append("L"); b = "_" + b
            # AUTO 는 오디오 줄의 앞부분(AU) + 마지막 줄의 TO 칸을 이어 그린다 → 오 + 토
            b = b.replace("오디오 87", "오 42 디오 87").replace("불러오기 128 저장 201 -", "불러오기 128 저장 201 토 237 -")
            o = DR.opts(" ".join(h[(2 if h[0] in ("V", "U", "D") else 1):]), base)
            q = re.fullmatch(r"(\d+)-(\d+)(?::(\d+)-(\d+))?", h[0])
            if q:
                a = [int(v) if v else None for v in q.groups()]
                DR.row(t, a[0], a[1], a[2] or 0, a[3] or t.a.shape[1], b, o); continue
            box = tuple(map(int, h[1].split(","))); b = b.replace("_", " ")
            if h[0] in "VU": bg = bgof(t, box, o); DR.draw(t, box, DR.inkmask(t, box, bg), b, o, bg, 1 if h[0] == "V" else 2)
            elif h[0] == "D": DR.diag(t, box, "안전/낙법" if b == "낙법" else b, o)
            else: raise ValueError(ln)

# ── 특수 그림 ────────────────────────────────────────────
GROOVE = [("3단계로 공격력 UP", "「슈퍼 콤보」"), ("테크니컬한 연속 공격", "「오리지널 콤보」"), ("모든 공격을 받아넘기는", "「블로킹」"),
          ("파워를 모아 「초필살기」", "KO 직전에 저력 발휘"), ("「파워 MAX」 발동으로", "공격력 UP & 「MAX 초필살기」"),
          ("공격 무효화 「저스트 디펜스」", "「분노 폭발」로 공격력 UP"), ("에디트 모드에서 만든", "「오리지널 그루브」")]

def groove_text(t):
    """노란 말풍선의 그루브 설명 7개(36px 간격, 두 줄씩). 원본처럼 흰 글자 + 진한 테두리."""
    v = t.values(); bg = np.bincount(v.ravel()).argmax(); line = 0x0841
    big = Image.new("RGB", (256 * 4, 256 * 4), tuple(int(c) for c in texio.unpack(np.array(bg), t.fmt)[:3]))
    d = ImageDraw.Draw(big); dark = tuple(int(c) for c in texio.unpack(np.array(line), t.fmt)[:3])
    for i, pair in enumerate(GROOVE):
        for j, s in enumerate(pair):
            size = 16
            while font("E", size * 4).getlength(s) > 200 * 4: size -= .5
            d.text((106 * 4, (36 * i + 18 * j + 9) * 4), s, font=font("E", int(size * 4)), fill=(255, 255, 255),
                   anchor="mm", stroke_width=6, stroke_fill=dark)
    c = np.asarray(big.resize((256, 256), Image.BOX)).astype(float)
    pal = np.array([np.array(dark) + (np.array(x) - dark) * f for x in ((255, 255, 255), big.getpixel((0, 0))) for f in (0, .34, .67, 1)])
    c = pal[((c[..., None, :] - pal[None, None]) ** 2).sum(-1).argmin(-1)]   # 색 단계를 줄여 압축 크기를 섹터 안에
    c = np.concatenate([c, np.full((256, 256, 1), 128.)], 2)
    t.put((0, 0, 210, 252), c[0:252, 0:210], None)

def notice(tiles):
    """주의 화면: 256×256 타일 4장 = 512×512 한 장(흑백)."""
    im = Image.new("L", (512 * 4, 512 * 4)); g = ImageDraw.Draw(im)
    L = [(58, "주의!"), (114, "이 소프트웨어를 사용할 때는 방을 밝게 하고,"), (142, "눈에 부담이 가지 않도록 TV 화면에서 충분히 떨어져 주십시오."),
         (198, "또한 건강을 위해 1시간마다 10~20분의 휴식을 취하고,"), (226, "피곤할 때나 수면이 부족할 때는 사용하지 마십시오."),
         (254, "아주 드물게 강한 빛의 자극이나 점멸, TV 화면을 보다가"), (282, "일시적인 근육 경련·의식 상실 등의 증상을 겪는 분이 있습니다."),
         (338, "이러한 경험이 있는 분은"), (366, "이 소프트웨어를 사용하기 전에 반드시 의사와 상담하십시오."),
         (422, "또한 사용 중에 이러한 증상이 나타나면"), (450, "즉시 사용을 중지하고 의사의 진찰을 받으십시오.")]
    for y, s in L:
        z = 19
        while font("B", int(z * 4)).getlength(s) > 500 * 4: z -= .5
        g.text((256 * 4, y * 4), s, font=font("B", int(z * 4)), fill=255, anchor="mm")
    a = np.asarray(im.resize((512, 512), Image.LANCZOS)).astype(float)
    for i, t in enumerate(tiles):
        q = a[i // 2 * 256:i // 2 * 256 + 256, i % 2 * 256:i % 2 * 256 + 256]
        t.put((0, 0, 256, 256), np.dstack([q, q, q, np.full((256, 256), 128.)]), None)

# ── 어느 그림에 무엇을 ───────────────────────────────────
jp_only = lambda *keys: (lambda l: any(x in l for x in keys))
OPT = {  # 원본 텍스처 해시(상하 뒤집기 전, 화면 좌표) → 배치
    "0a03c2": [(174, 0)], "ab7705": [(174, 1)], "31dbfc": [(174, 2, lambda l: "옵션_모드" in l)], "75bb71": [(174, 2, lambda l: "옵션_모드" in l)],
    "ecba9b": [(174, 2)], "90f243": [(178, 2)], "c16f50": [(178, 2)], "2ae41d": [(182, 3)], "60c4b6": [(182, 3)],
    "5fcdb2": [(184, 3)], "47e75e": [(184, 4)], "8d1106": [(184, 4)],
}
FILES = {f"DC{i:02d}TEX": None for i in (0, 1, 2, 3, 4, 5, 6, 7, 8, 16)}
FILES.update({
    "DC11TEX": {0: ("4444", [(197, 0, jp_only("빈_용량"))])},
    "DC14TEX": {0: ("4444", [(205, 0, None, jp_only("-그루브"))]), 1: ("4444", [(205, 1)])},
    "DM00TEX": {0: ("565", "groove"), 2: ("565", [(224, 2)])},
    "DM01TEX": {1: ("4444", [(231, 1, None, jp_only("U 236"))])},
    "DM02TEX": {0: ("4444", [(234, 0, jp_only("팀_멤버의", "레시오를_배분"))])},
    "DM03TEX": {0: ("4444", [(237, 0, jp_only("버튼을_눌러", "오더_체인지", "변경할_수"))])},
})

def unpack_file(name):
    raw = open(os.path.join(W, "work/jp", name + ".BIN"), "rb").read()
    return raw, bytearray(texio.lz.dec(raw)[0])

def one(name):
    import lzpack, struct
    raw, data = unpack_file(name); spec = FILES.get(name); shown = []
    def get(off):   # 트위들 → 화면 좌표(상하 뒤집기)
        v = np.frombuffer(bytes(data[off:off + 131072]), "<u2"); return v[texio.ORD][::-1].copy()
    def setv(off, v):
        out = np.empty(65536, "<u2"); out[texio.ORD] = v[::-1]; data[off:off + 131072] = out.tobytes()
    if name == "SPR_FSH":
        offs = [struct.unpack_from("<I", data, e * 16 + 8)[0] for e in range(4)]
        ts = [Tex(get(o), 565) for o in offs]; notice(ts)
        for o, t in zip(offs, ts): setv(o, t.values()); shown.append(t)
    else:
        for k in range(len(data) // 131072):
            v = get(k * 131072)
            if spec is None:
                h = hashlib.md5(v[::-1].tobytes()).hexdigest()[:6]
                if h not in OPT: continue
                fmt, jobs = 4444, OPT[h]
            else:
                if k not in spec: continue
                fmt, jobs = int(spec[k][0]), spec[k][1]
            t = Tex(v, fmt)
            if jobs == "groove": groove_text(t)
            else:
                for j in jobs:
                    try: run(t, *j)
                    except Exception as e: raise RuntimeError((name, k, j[:2], repr(e)[:200]))
            setv(k * 131072, t.values()); shown.append(t)
    packed = lzpack.enc(bytes(data))
    assert texio.lz.dec(packed)[0] == bytes(data), name
    open(os.path.join(W, "work/new_jp", name + ".BIN"), "wb").write(packed)
    sheet = Image.new("RGB", (516 * min(len(shown), 4), 516 * ((len(shown) + 3) // 4)), (255, 255, 255))
    for i, t in enumerate(shown):
        im = Image.fromarray(texio.unpack(t.values(), t.fmt), "RGBA"); bg = Image.new("RGB", (256, 256), (70, 0, 110)); bg.paste(im, (0, 0), im)
        sheet.paste(bg.resize((512, 512), Image.NEAREST), (516 * (i % 4), 516 * (i // 4)))
    sheet.save(os.path.join(W, "work/tex", "ko_" + name + ".png"))
    return f"{name} 그림 {len(shown)} 압축 {len(raw)} → {len(packed)} (섹터 여유 {(len(raw) + 2047) // 2048 * 2048 - len(packed)})"

if __name__ == "__main__":
    names = sys.argv[1:] or list(FILES) + ["SPR_FSH"]
    with Pool(6) as p:
        for r in p.imap(one, names): print(r, flush=True)
