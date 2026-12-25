"""드캐 MESJ_WIN/DM 에 저장소 번역을 넣는다(저장소 texts.patch 그대로). 결과 work/new/."""
import os, sys, types
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.dirname(W)
sys.path.insert(0, os.path.join(R, "tools"))
import texts
import inspect
src = inspect.getsource(texts.patch)
mark = "    for a,b in free: out[a:b]=bytes(b-a)\n"
assert src.count(mark) == 1
src = src.replace(mark, "    end = min(p+4*j for k,p,cp,n in ptrs for j in range(n)); assert not any(d[free[-1][1]:end]); free[-1][1] = end\n" + mark)
exec(src, texts.__dict__)   # 문자열 뒤 0 채움 구간(표 앞)까지 쓴다
os.makedirs(os.path.join(W, "work", "new_jp"), exist_ok=True)
for kind, fn, pat in (("win", "MESJ_WIN.BIN", "win/*.tsv"), ("dm", "MESJ_DM.BIN", "dm.tsv")):
    d = open(os.path.join(W, "work", "jp", fn), "rb").read()
    out = texts.patch(d, kind, texts.loadtr(os.path.join(R, "translation", pat)))
    assert len(out) == len(d)
    open(os.path.join(W, "work", "new_jp", fn), "wb").write(out)
    print(fn, "바뀐 바이트", sum(a != b for a, b in zip(d, out)))
