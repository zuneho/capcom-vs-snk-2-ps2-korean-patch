"""모든 TIM2를 번호와 함께 시트로 모은다(전수 검사용). python gal.py 출력폴더 [ISO에서 뽑은 AFS02]"""
import sys,os,hashlib;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from afs import load
import tim2,lz
from PIL import Image,ImageDraw
def main(out,src='work/orig/AFS02.AFS'):
    os.makedirs(out,exist_ok=True);F,_=load(src);F=dict(enumerate(F))
    F['E']=open('work/orig/SLPM_650.47','rb').read()
    for i,b in enumerate(load('work/orig/AFS03.AFS')[0]): F[f'3_{i}']=b
    seen={};L=[]
    for i,b in F.items():
        try: x,p,ok=lz.dec(b)
        except Exception: ok=False
        c=[(0,b)]+([(1,x)] if ok and len(x)>1000 else [])
        for z,d in c:
            for k,t in enumerate(tim2.find(d)):
                try: im=tim2.image(d,t)
                except Exception as e: print('실패',i,k,e);continue
                h=hashlib.md5(im.tobytes()).digest()
                if h in seen: continue
                seen[h]=1;L.append((f'{i}.{k}',im,t))
    print(len(L))
    L.sort(key=lambda v:-1)
    W,H=1536,1536;n=0;S=None;x=y=rh=0;big=[]
    def new():
        S=Image.new('RGB',(W,H),(70,70,110));return S,ImageDraw.Draw(S)
    S,D=new()
    for name,im,t in L:
        w,h=im.size
        if x+w>W: x=0;y+=rh;rh=0
        if y+h+12>H: S.save(f'{out}/{n:02d}.png');n+=1;S,D=new();x=y=rh=0
        S.paste(im,(x,y+12),im);D.text((x+1,y),f'{name} {w}x{h}',fill=(255,255,0));x+=w+2;rh=max(rh,h+13)
    S.save(f'{out}/{n:02d}.png');print(n+1,'장')
main(*sys.argv[1:])
