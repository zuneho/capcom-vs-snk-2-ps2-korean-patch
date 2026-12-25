"""커맨드 영역 밖의 메뉴·안내 일본어 문자열. work/menu_ja.tsv (주소<TAB>원문), work/menu_uniq.txt (번호<TAB>원문)"""
import re, os, struct
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
x = open(os.path.join(W, "work/jp/1ST_READ.BIN"), "rb").read()
L = []
for lo, hi in ((0x185ea0, 0x186124), (0x188e84, 0x198b00), (0x1bb600, 0x1bc000)):
    for m in re.finditer(rb"[^\x00]+", x[lo:hi]):
        a = lo + m.start(); s = m.group()
        if not any(b >= 0x80 for b in s): continue
        try: t = s.decode("cp932")
        except: continue
        if any(ord(c) < 32 and c not in "\n\t\r" for c in t): continue
        if not any('\u3000' <= c <= '\u30ff' or '\u4e00' <= c <= '\u9fff' or '\uff00' <= c <= '\uff60' for c in t): continue
        L.append((a, t.replace("\n", "\\n").replace("\t", "\\t")))
U = list(dict.fromkeys(t for a, t in L))
open(os.path.join(W, "work/menu_ja.tsv"), "w", encoding="utf8").write("".join(f"{a:x}\t{t}\n" for a, t in L))
open(os.path.join(W, "work/menu_uniq.txt"), "w", encoding="utf8").write("".join(f"{i}\t{t}\n" for i, t in enumerate(U)))
ref = lambda a: x.count(struct.pack("<I", 0x8c010000 + a))
print("문자열", len(L), "고유", len(U), "글자", sum(map(len, U)), "포인터 없음", sum(ref(a) == 0 for a, t in L))
