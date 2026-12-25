"""1ST_READ.BIN: 커맨드 리스트(저장소 cmd.tsv, 풀 재배치+포인터 갱신)와 메뉴(translation/menu_ko.tsv, 제자리)."""
import os, re, struct, sys
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.dirname(W)
sys.path.insert(0, os.path.join(R, "tools"))
import codec, strings_ko as SK
d = open(os.path.join(W, "work/jp/1ST_READ.BIN"), "rb").read(); out = bytearray(d); BASE = 0x8c010000

# ── 커맨드 리스트
A0, LAST = 0x186164, 0x188e70
A1 = d.index(b"\0", LAST) + 1
while A1 % 4: assert d[A1] == 0; A1 += 1
K = [SK.parse(v) for a, v in SK.rows(os.path.join(R, "translation/cmd.tsv"))]
S = []   # (주소, 바이트)
for m in re.finditer(rb"[^\x00]+", d[A0:A1]):
    S.append((A0 + m.start(), m.group()))
ptr = {}
for o in range(0, len(d) - 3, 4):
    v = struct.unpack_from("<I", d, o)[0] - BASE
    if A0 <= v < A1: ptr.setdefault(v, []).append(o)
starts = {a for a, s in S}
assert set(ptr) <= starts, ("문자열 중간 포인터", [hex(v) for v in set(ptr) - starts][:10])
ja = [a for a, s in S if a != A0 and b"\xff" in s and 0x186228 <= a]
assert len(ja) == 528 - 0 or len(ja) == 527, len(ja)
tr = {A0: K[527]}
tr.update(zip(ja[:527], K[:527]))
noptr = [(hex(a), s) for a, s in S if a not in ptr]
print("문자열", len(S), "번역", len(tr), "포인터 없는 것", len(noptr), noptr[:6])
# ── 일시정지·트레이닝 메뉴(영문 → 전각 한글). 앞뒤 0xFF 로 감싸면 같은 출력 함수가 게임 글꼴로 그린다
PK = {int(a, 16): v for a, v in (l.rstrip("\r\n").split("\t") for l in open(os.path.join(W, "translation/pause_ko.tsv"), encoding="utf8") if l.strip("\r\n"))}
used = set()
for a, s in S:
    if a in PK: tr[a] = SK.parse(PK[a]); used.add(a)
fixed = {a: s for a, s in S if a not in ptr}   # 코드가 직접 가리키는 것: 제자리 유지
out[A0:A1] = bytes(A1 - A0)
blocks = []
for a, s in sorted(fixed.items()):
    b = tr.pop(a, s); cap = len(s); e = a + len(s)
    while (e + 1) % 4 and d[e + 1] == 0: e += 1; cap += 1
    assert len(b) <= cap, ("제자리 길이 초과", hex(a), len(b), cap)
    out[a:a+len(b)] = b; blocks.append((a, a + cap + 1))
free = []; p = A0
for s, e in blocks + [(A1, A1)]:
    if s > p: free.append([p, s])
    p = max(p, e)
pool = {}
for a, s in S:
    if a in fixed: continue
    b = tr.get(a, s)
    if b not in pool:
        for r in free:
            q = (r[0] + 3) & ~3
            if r[1] - q >= len(b) + 1: out[q:q+len(b)] = b; pool[b] = q; r[0] = q + len(b) + 1; break
        else: raise SystemExit("커맨드 영역 부족")
    for o in ptr[a]: struct.pack_into("<I", out, o, pool[b] + BASE)
print("커맨드 영역 여유", sum(max(0, e - s) for s, e in free))

# 커맨드 영역 밖의 메뉴 글자열: 포인터를 바꾸고, 원래 자리들은 모아서 다시 채운다
def all_refs(a):
    k = struct.pack("<I", a + BASE); return [o for o in range(0, len(d) - 3, 4) if d[o:o+4] == k]
def place(b):
    for r in free:
        q = (r[0] + 3) & ~3
        if r[1] - q >= len(b) + 1: out[q:q+len(b)+1] = b + b"\0"; r[0] = q + len(b) + 1; return q
    raise SystemExit("메뉴 공간 부족")
todo = []
for lo, hi in ((0x186124, 0x186154), (0x186154, 0x186158), (0x188f18, 0x189220), (0x189718, 0x1897a2)):
    p = lo
    while p < hi:
        e = d.index(b"\0", p)
        if e > p:
            r = all_refs(p); assert r, ("포인터 없는 메뉴 글", hex(p), d[p:e])
            nxt = e
            while d[nxt] == 0 and nxt < hi: nxt += 1
            if p in PK: used.add(p)
            todo.append((SK.parse(PK[p]) if p in PK else d[p:e], r))
            out[p:nxt] = bytes(nxt - p); free.append([p, nxt]); p = nxt
        else: p += 1
free.sort(); merged = []
for s0, e0 in free:
    if merged and s0 <= merged[-1][1]: merged[-1][1] = max(merged[-1][1], e0)
    else: merged.append([s0, e0])
free[:] = merged
for b, r in sorted(todo, key=lambda x: -len(x[0])):
    q = place(b)
    for o in r: struct.pack_into("<I", out, o, q + BASE)
print("일시정지·트레이닝 글", len(used), "/", len(PK), "못 찾음", [hex(a) for a in sorted(set(PK) - used)], "남는 공간", sum(max(0, e - s) for s, e in free))

# ── 메뉴
U = {int(l.split("\t")[0]): l.rstrip("\n").split("\t", 1)[1] for l in open(os.path.join(W, "work/menu_uniq.txt"), encoding="utf8")}
T = {}
for l in open(os.path.join(W, "translation/menu_ko.tsv"), encoding="utf8"):
    l = l.rstrip("\r\n")
    if l: i, v = l.split("\t", 1); T[U[int(i)]] = v
esc = lambda s: s.replace("\\n", "\n").replace("\\t", "\t")
long = []; n = 0; moved = 0
for l in open(os.path.join(W, "work/menu_ja.tsv"), encoding="utf8"):
    a, t = l.rstrip("\n").split("\t", 1); a = int(a, 16)
    if t not in T: continue
    s = d[a:d.index(b"\0", a)]; assert s == esc(t).encode("cp932"), (hex(a), t)
    ko = esc(T[t])
    m1 = re.search("\u3000{2,}| {4,}", t)
    if m1 and m1.start() > 1 and t[m1.end():].strip(" \u3000"):   # 게임이 숫자를 덧그리는 빈칸: 시작 위치를 원문과 같게
        m2 = re.search("\u3000{2,}| {4,}", ko); assert m2, ko
        d2 = int(round((m1.start() - codec.width(ko[:m2.start()])) * 2)); assert d2 >= 0, ko
        ko = ko[:m2.start()] + "\u3000" * (d2 // 2) + " " * (d2 % 2) + ko[m2.start():]
    b = codec.enc(ko)
    if t.startswith("\uf8f3"): b = b"\xff" + b + b"\xff"   # 앞뒤 0xFF = 전각 표시. 빠지면 글자가 깨진다
    cap = len(s)
    while (a + cap + 1) % 4 and d[a + cap + 1] == 0: cap += 1
    if 0x1bb6d8 <= a < 0x1bb900:   # 이름표는 12바이트 고정 칸
        assert (a - 0x1bb6d8) % 12 == 0 and not any(d[a+len(s):a+12]), hex(a); cap = 11
    if len(b) > cap:
        need = struct.pack("<I", a + BASE); refs = [o for o in range(0, len(d)-3, 4) if d[o:o+4] == need]
        if refs:   # 커맨드 영역 남는 곳으로 옮기고 포인터를 바꾼다
            for r in free:
                q = (r[0] + 3) & ~3
                if r[1] - q >= len(b) + 1:
                    out[q:q+len(b)] = b; r[0] = q + len(b) + 1
                    for o in refs: struct.pack_into("<I", out, o, q + BASE)
                    n += 1; moved += 1; break
            else: raise SystemExit("옮길 공간 부족")
            continue
        long.append((hex(a), len(b), cap, t, T[t])); continue
    out[a:a+cap+1] = b + bytes(cap + 1 - len(b)); n += 1
print("메뉴 적용", n, "옮김", moved, "길이 초과", len(long))
for x in long: print(" ", x)
# 공격 데이터 5줄: 전각 글자(높이 20)가 16 간격에 겹친다 → 96·116·136·156·176. 녹화 안내는 176 → 196 (x 는 그대로 208)
for o, a, b in ((0xf2b6, b"\x70\xe5", b"\x74\xe5"),    # mov #112,r5 → #116
                (0xf2d2, b"\x63\x65", b"\x10\xe5"),    # mov r6,r5 → mov #16,r5 (이어서 add #120 → 136)
                (0xf36a, b"\x90\x00", b"\x9c\x00"),    # 144 → 156
                (0xf372, b"\xa0\x00", b"\xb0\x00"),    # 160 → 176
                (0xf376, b"\xb0\x00", b"\xc4\x00"),    # 176 → 196
                (0xf362, b"\x20\x74", b"\x0c\x74")):   # add #32,r4 → #12
    assert d[o:o+2] == a, (hex(o), d[o:o+2]); out[o:o+2] = b
assert len(out) == len(d)
os.makedirs(os.path.join(W, "work/new_jp"), exist_ok=True)
open(os.path.join(W, "work/new_jp/1ST_READ.BIN"), "wb").write(bytes(out))
