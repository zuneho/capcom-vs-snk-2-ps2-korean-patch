"""DC ??TEX.BIN: 캡콤 16비트 LZ → 256x256 16비트 트위들 텍스처 연속. fmt: 4444 / 1555 / 565."""
import os, sys, numpy as np
from PIL import Image
T = os.path.dirname(os.path.abspath(__file__)); W = os.path.dirname(T)
sys.path[:0] = [os.path.join(T, "shim"), os.path.join(os.path.dirname(W), "tools")]
import lz

def _order(n=256):
    y, x = np.mgrid[0:n, 0:n]; r = np.zeros((n, n), np.int64)
    for i in range(8): r |= ((y >> i) & 1) << (2*i) | ((x >> i) & 1) << (2*i+1)
    return r
ORD = _order()

def unpack(v, fmt):
    v = v.astype(np.int64)
    if fmt == 4444: c = [(v >> 8 & 15)*17, (v >> 4 & 15)*17, (v & 15)*17, (v >> 12)*17]
    elif fmt == 1555: c = [(v >> 10 & 31)*255//31, (v >> 5 & 31)*255//31, (v & 31)*255//31, (v >> 15)*255]
    else: c = [(v >> 11)*255//31, (v >> 5 & 63)*255//63, (v & 31)*255//31, np.full_like(v, 255)]
    return np.stack(c, -1).astype(np.uint8)

def load(name, sub="jp"):
    a = open(os.path.join(W, "work", sub, name), "rb").read()
    d = lz.dec(a)[0]
    return np.frombuffer(d, "<u2").copy()

def tex(data, k): return data[k*65536:(k+1)*65536][ORD]        # (256,256) u16, 화면 좌표

def image(data, k, fmt=4444): return Image.fromarray(unpack(tex(data, k), fmt), "RGBA")

if __name__ == "__main__":
    out = os.path.join(W, "work/tex"); os.makedirs(out, exist_ok=True)
    for n in sys.argv[1:]:
        d = load(n + ".BIN"); k = len(d)//65536
        sheet = Image.new("RGB", (min(k, 3)*512 + 0, ((k + 2)//3)*512), (60, 0, 90))
        for i in range(k):
            im = image(d, i).resize((512, 512), Image.NEAREST); sheet.paste(im, ((i % 3)*512, (i//3)*512), im)
        sheet.save(os.path.join(out, n + ".png")); print(n, k)
