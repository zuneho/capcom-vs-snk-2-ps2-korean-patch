"""캡콤 16비트 LZ 압축(순수 파이썬). 형식은 저장소 lz.py 와 같고 numba 없이 돌게 짝 해시로 찾는다."""
import texio

def enc(b, window=2047, chain=1024):
    s = memoryview(b).cast("H").tolist(); n = len(s)
    bl = [0] * n; bd = [0] * n; head = {}; prev = [-1] * n
    run = [1] * (n + 1)
    for i in range(n - 2, -1, -1):
        if s[i] == s[i + 1]: run[i] = run[i + 1] + 1
    for i in range(n):
        best = 0; dist = 0
        if i and s[i] == s[i - 1]:                     # 같은 값 반복
            best = min(run[i], 60000); dist = 1
        if i and bl[i - 1] > 64 and bl[i - 1] - 1 > best: best = bl[i - 1] - 1; dist = bd[i - 1]
        key = (s[i], s[i + 1]) if i + 1 < n else (s[i], -1)
        if best < 64:
            j = head.get(key, -1); c = 0
            while j >= 0 and i - j <= window and c < chain:
                if i + best < n and s[j + best] == s[i + best]:
                    L = 0
                    while i + L < n and L < 60000 and s[j + L] == s[i + L]: L += 1
                    if L > best: best = L; dist = i - j
                j = prev[j]; c += 1
        if not best and i and s[i - 1] == s[i]: best, dist = 1, 1
        bl[i] = best; bd[i] = dist
        prev[i] = head.get(key, -1); head[key] = i
    cost = [0] * (n + 1); ch = [0] * n
    for i in range(n - 1, -1, -1):
        c = 17 + cost[i + 1]; k = 0; m = bl[i]
        if m:
            t = min(m, 31); seg = cost[i + 1:i + t + 1]; lo = min(seg)
            if 17 + lo < c: c = 17 + lo; k = len(seg) - seg[::-1].index(lo)
            if m > 31 and 33 + cost[i + m] < c: c = 33 + cost[i + m]; k = m
        cost[i] = c; ch[i] = k
    out = []; i = 0; bit = 0; fp = 0
    while True:
        if bit % 16 == 0: fp = len(out); out.append(0)
        flag = 1 << (15 - bit % 16); bit += 1
        if i >= n: out[fp] |= flag; out += [0, 0]; break
        k = ch[i]
        if not k: out.append(s[i]); i += 1
        else:
            out[fp] |= flag
            if k <= 31: out.append(k << 11 | bd[i])
            else: out += [bd[i], k]
            i += k
    return b"".join(v.to_bytes(2, "little") for v in out)
