"""한글판 ISO 빌드: python -X utf8 tools/build.py [출력이름]"""
import sys,os,struct,shutil,json,glob;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import codec,kfont,texts,images,mesh,faces,view,terms,strips
from afs import load
SRC='Capcom vs. SNK 2 - Millionaire Fighting 2001 (Japan).iso'
OUT='Capcom vs. SNK 2 - Millionaire Fighting 2001 (Japan) (Korean).iso'
ELF,AFS,SIZE=307,3984,95840256
def main():
    F,e=load('work/orig/AFS02.AFS')
    kfont.patch(F);texts.quotes(F);images.patch(F);mesh.patch(F);faces.patch(F,view.dec);F[222]=terms.model(F[222]);strips.model(F)
    elf=texts.elf(open('work/orig/SLPM_650.47','rb').read())
    shutil.copyfile(SRC,OUT)
    with open(OUT,'r+b') as f:
        f.seek(ELF*2048);f.write(elf)
        pos=e[0][0];toc=[];f.seek(AFS*2048+pos)
        for b in F:
            toc.append((pos,len(b)));pad=-len(b)%2048;f.write(b+bytes(pad));pos+=len(b)+pad
        assert pos<=SIZE,('AFS02 초과',pos-SIZE)
        f.write(bytes(SIZE-pos))
        f.seek(AFS*2048+8);f.write(b''.join(struct.pack('<II',*t) for t in toc))
    print('빌드 완료: AFS02 여유',SIZE-pos)
if __name__=='__main__': main()
