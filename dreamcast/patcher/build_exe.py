"""패처 exe 빌드 (윈도우 .NET Framework 4 의 csc.exe 사용).
python dreamcast/patcher/build_exe.py <track03.xdelta> --xdelta3 <xdelta3.exe 3.1.0> --out <Patcher.exe>"""
import argparse, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
CSC = r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
ap = argparse.ArgumentParser(); ap.add_argument("patch"); ap.add_argument("--xdelta3", required=True); ap.add_argument("--out", required=True)
a = ap.parse_args()
assert not os.path.exists(a.out), "이미 있는 배포물은 덮어쓰지 않습니다"
sys.exit(subprocess.run([CSC, "-nologo", "-target:winexe", "-codepage:65001", "-optimize+", "-out:" + a.out,
    "-r:System.Windows.Forms.dll", "-r:System.Drawing.dll",
    f"-resource:{os.path.abspath(a.patch)},patch.xdelta", f"-resource:{os.path.abspath(a.xdelta3)},xdelta3.exe",
    os.path.join(HERE, "Patcher.cs")]).returncode)
