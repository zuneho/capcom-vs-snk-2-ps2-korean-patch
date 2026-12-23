"""view.py 출력.png 배율 번호.그림[,번호.그림…]  — 원본과 한글판을 위아래로 비교"""
import sys,struct,os;sys.path.insert(0,'tools')
import tim2,lz
from PIL import Image
KO='Capcom vs. SNK 2 - Millionaire Fighting 2001 (Japan) (Korean).iso'
def ent(p,base,n):
    f=open(p,'rb');f.seek(base+8+8*n);o,s=struct.unpack('<II',f.read(8));f.seek(base+o);return f.read(s)
def tex(b,k):
    T=tim2.find(b)
    if b[:4]!=b'TIM2': b=lz.dec(b)[0];T=tim2.find(b)
    return tim2.image(b,T[k])
def dec(n):
    """원본 그림을 한 번만 풀어 work/dec에 둔다"""
    c=f'work/dec/{n}'
    if not os.path.exists(c):
        os.makedirs('work/dec',exist_ok=True);b=ent('work/orig/AFS02.AFS',0,n);b=lz.dec(b)[0] if lz.packed(b) or not tim2.find(b) else b;open(c,'wb').write(b)
    return open(c,'rb').read()
def pair(a):
    n,k=map(int,a.split('.'));I=[tex(ent('work/orig/AFS02.AFS',0,n),k),tex(ent(KO,3984*2048,n),k)]
    w,h=I[0].size;S=Image.new('RGB',(w,h*2+2),(70,70,110))
    for i,m in enumerate(I): S.paste(m,(0,i*(h+2)),m)
    return S
if __name__=='__main__':
    P=[pair(a) for a in sys.argv[3].split(',')];S=Image.new('RGB',(sum(p.width+2 for p in P),max(p.height for p in P)));x=0
    for p in P: S.paste(p,(x,0));x+=p.width+2
    z=float(sys.argv[2]);S.resize((int(S.width*z),int(S.height*z)),0 if z>=1 else 1).save(sys.argv[1])
