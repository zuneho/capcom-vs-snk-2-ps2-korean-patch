"""순정 S20RM04 의 JIS 48구~72구(2,350자 자리)에 기존 한글패치 글꼴의 같은 칸을 옮긴다."""
import os, sys, collections
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(W), "tools"))
import codec
jp = open(os.path.join(W, "work/jp/S20RM04.BIN"), "rb").read()
kr = open(os.path.join(W, "work/donor/S20RM04.BIN"), "rb").read()
assert len(jp) == len(kr)
ku = lambda i: jp[i*116+1] - 0x20
ten = lambda i: jp[i*116] - 0x20
assert all(jp[i*116:i*116+2] == kr[i*116:i*116+2] for i in range(len(jp)//116))
d = collections.Counter(ku(i) for i in range(len(jp)//116) if jp[i*116:(i+1)*116] != kr[i*116:(i+1)*116])
print("기존판이 바꾼 칸(구: 개수)", dict(sorted(d.items())))
out = bytearray(jp); n = 0
for i in range(len(jp)//116):
    k = (ku(i) - 48)*94 + ten(i) - 1
    if 0 <= k < len(codec.HAN):
        out[i*116:(i+1)*116] = kr[i*116:(i+1)*116]; n += 1
assert n == 2350, n
os.makedirs(os.path.join(W, "work/new_jp"), exist_ok=True)
open(os.path.join(W, "work/new_jp/S20RM04.BIN"), "wb").write(bytes(out))
print("옮긴 칸", n)
