"""순정 GDI + 글꼴 원본 → 한글판 track03.bin
python dreamcast/build.py --gdi <원본.gdi 가 있는 폴더> --font-donor <S20RM04.BIN> [--out <새 폴더>]
원본은 읽기만 한다."""
import argparse, glob, hashlib, os, shutil, subprocess, sys
W = os.path.dirname(os.path.abspath(__file__)); T = os.path.join(W, "tools"); sys.path.insert(0, T)
import gdi

SRC_MD5 = "ff8e199324fc11d4f638e5c99315cdbb"
FILES = (["1ST_READ.BIN", "S20RM04.BIN", "MESJ_WIN.BIN", "MESJ_DM.BIN", "SPR_FSH.BIN"]
         + [f"DC{i:02d}TEX.BIN" for i in (0, 1, 2, 3, 4, 5, 6, 7, 8, 11, 14, 16)]
         + [f"DM{i:02d}TEX.BIN" for i in range(4)])

def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""): h.update(b)
    return h.hexdigest()

def run(script):
    print("==", script, flush=True)
    env = dict(os.environ, PYTHONUTF8="1", PYTHONPATH=os.pathsep.join([os.path.join(T, "shim"), T, os.path.join(os.path.dirname(W), "tools")]))
    subprocess.run([sys.executable, os.path.join(T, script)], check=True, env=env)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--gdi", required=True); ap.add_argument("--font-donor", required=True)
    ap.add_argument("--out", default=os.path.join(W, "work", "out"))
    a = ap.parse_args()
    src = os.path.join(a.gdi, "track03.bin")
    assert md5(src) == SRC_MD5, "track03.bin 이 v1.001 (JP) 원본이 아닙니다"
    for d in ("jp", "new_jp", "donor", "tex"):
        shutil.rmtree(os.path.join(W, "work", d), ignore_errors=True); os.makedirs(os.path.join(W, "work", d))
    files, read = gdi.files_of(src)
    for n in FILES:
        lba, size = files[n]
        open(os.path.join(W, "work", "jp", n), "wb").write(read(lba, (size + 2047) // 2048)[:size])
    shutil.copy(a.font_donor, os.path.join(W, "work", "donor", "S20RM04.BIN"))
    for s in ("menu_extract.py", "build_font.py", "build_dm.py", "build_elf.py", "tex_ko.py"): run(s)
    assert os.path.abspath(a.out) != os.path.abspath(a.gdi), "원본 폴더에는 쓰지 않습니다"
    os.makedirs(a.out, exist_ok=True)
    for p in glob.glob(os.path.join(a.gdi, "*")):
        if os.path.isfile(p): shutil.copy(p, a.out)
    out = os.path.join(a.out, "track03.bin")
    gdi.replace(out, {os.path.basename(p): open(p, "rb").read() for p in sorted(glob.glob(os.path.join(W, "work", "new_jp", "*")))})
    print("완료:", out, md5(out))
