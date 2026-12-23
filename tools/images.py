"""일본어 그림 한글화. 원본 텍스처의 글자 자리를 지우고 같은 자리에 한글을 그린 뒤 원래 팔레트로 되돌린다."""
import numpy as np,struct,os,glob,hashlib
from PIL import Image,ImageDraw,ImageFont
import tim2,lz,draw
from view import dec
from multiprocessing import Pool
B,E,H='NanumSquareNeo-cBd.ttf','NanumSquareNeo-dEb.ttf','NanumSquareNeo-eHv.ttf'
W,K=(255,255,255),(0,0,0)
def mask(s,fn,size,w,h,stroke,maxw=None,align='c',yoff=0,ss=4):
    """(글자, 테두리) 농도. maxw를 넘으면 가로로만 줄인다."""
    f=ImageFont.truetype(fn,size*ss);bb=f.getbbox(s,anchor='ls');tw=bb[2]-bb[0];sp=stroke*ss
    ref=f.getbbox('한글',anchor='ls');mid=(ref[1]+ref[3])/2
    H_=h*ss;out=[]
    for st in (0,sp):
        im=Image.new('L',(int(tw+4*sp+8),H_));ImageDraw.Draw(im).text((2*sp+4-bb[0],H_/2-mid+yoff*ss),s,font=f,fill=255,stroke_width=round(st),anchor='ls')
        out.append(im)
    full=out[0].width;lim=(maxw or w)*ss;nw=min(full,lim)
    r=[]
    for im in out:
        if nw<full: im=im.resize((int(nw),H_),Image.LANCZOS)
        c=Image.new('L',(w*ss,H_));x={'c':(w*ss-im.width)//2,'l':0,'r':w*ss-im.width}[align];c.paste(im,(x,0))
        r.append(np.asarray(c.resize((w,h),Image.BOX)).astype(float)/255)
    return r
class Tex:
    def __init__(s,d,o): s.d=d;s.t=tim2.info(d,o);s.p=tim2.pal(d,s.t);s.a=tim2.idx(d,s.t).copy();s.p=tim2.pal128(s.p,s.a)
    def near(s,rgba,cand=None):
        cand=np.arange(256) if cand is None else cand
        c=rgba.reshape(-1,4);out=np.zeros(len(c),int);p=s.p[cand].astype(float)
        al=p[:,3:]/128
        for i in range(0,len(c),4096):
            q=c[i:i+4096];qa=q[:,3:]/128
            # 투명할수록 색 차이는 덜 중요
            dc=(((q[:,None,:3]-p[None,:,:3])**2).sum(2))*np.maximum(qa,al.T)**1+((q[:,None,3]-p[None,:,3])**2)*4
            out[i:i+4096]=dc.argmin(1)
        return cand[out].reshape(rgba.shape[:-1])
    def bounds(s,box,bg):
        x0,y0,x1,y1=box;r=s.a[y0:y1,x0:x1];m=(np.abs(s.p[r]-s.p[bg]).sum(2)>90)
        ys,xs=np.nonzero(m);return x0+xs.min(),y0+ys.min(),x0+xs.max()+1,y0+ys.max()+1
    def text(s,box,txt,size,font=E,fill=W,line=K,stroke=1,bg=None,rot=False,align='c',yoff=0,fit=True):
        x0,y0,x1,y1=box
        cnt=np.bincount(s.a[y0:y1,x0:x1].ravel(),minlength=256);cand=np.nonzero(cnt)[0]  # 그 자리에 원래 쓰인 색만 사용
        if bg is None:
            z=np.where(s.p[:,3]==0,cnt,0);bg=(z if z.any() else cnt).argmax()
        s.bg=bg;tx=s.bounds(box,bg)
        reg=np.broadcast_to(s.p[bg].astype(float),(y1-y0,x1-x0,4)).copy()
        bx=tx if fit else box
        w,h=bx[2]-bx[0],bx[3]-bx[1]
        if rot: w,h=h,w
        f,o=mask(txt,font,size,w,h+6,stroke,align=align,yoff=yoff)
        L=np.zeros((h+6,w,4))
        o=np.maximum(f,np.clip(o*1.1,0,1)) if line is not None else f
        col=np.array(fill,float)
        lc=np.array(line if line is not None else fill,float)
        rgb=lc+(col-lc)*np.clip(f/np.maximum(o,1e-6),0,1)[...,None]
        if rot: rgb=np.rot90(rgb,-1);o=np.rot90(o,-1);oy,ox=bx[1]-y0,bx[0]-3-x0
        else: oy,ox=bx[1]-3-y0,bx[0]-x0
        hh,ww=o.shape
        ya,yb=max(0,oy),min(y1-y0,oy+hh);xa,xb=max(0,ox),min(x1-x0,ox+ww)
        O=o[ya-oy:yb-oy,xa-ox:xb-ox,None];C=rgb[ya-oy:yb-oy,xa-ox:xb-ox];b=reg[ya:yb,xa:xb]
        ba=b[...,3:]/128;al=O+ba*(1-O);c=(C*O+b[...,:3]*ba*(1-O))/np.maximum(al,1e-6)
        reg[ya:yb,xa:xb]=np.concatenate([c,al*128],2)
        r=s.near(reg,cand);r[reg[...,3]<1]=bg if s.p[bg][3]<1 else r[reg[...,3]<1]
        s.a[y0:y1,x0:x1]=r
    def save(s):
        i=s.t['img'];b=s.a.astype('u1').tobytes();s.d[i:i+len(b)]=b
SRC=['images.py','strings_ko.py','mesh.py','terms.py','../translation/terms.txt','strips.py']
def cells(x):
    """소문자 자리(정체·기울임체)에 16×16 한글. 화면이 홀짝 줄을 번갈아 그리므로 원본 영문처럼 회색 단계로 부드럽게 그린다"""
    from strings_ko import CELL,CODE
    from PIL import ImageFilter
    f=ImageFont.truetype(B,14.6*8);u=np.unique(x.a[0:112]);u=u[(x.p[u,3]>=100)&(np.ptp(x.p[u,:3],1)<12)];z=x.a[230,200];v=x.p[u,:3].mean(1)
    for c,k in zip(CELL+'위'*4,CODE+[0x82,0x83,0x84,0x85]):   # 뒤 네 칸은 st·nd·rd·th
        k-=0x20
        for oy,sl in ((0,0),(112,.2))[:1 if k>=0x60 else 2]:   # 마지막 줄은 기울임체가 없다(그 아래는 커맨드 기호)
            im=Image.new('L',(128,128));ImageDraw.Draw(im).text((64,68),c,font=f,fill=255,anchor='mm',stroke_width=1)
            if sl: im=im.transform((128,128),Image.AFFINE,(1,sl,-64*sl,0,1,0),Image.BICUBIC)
            g=np.asarray(im.resize((16,16),Image.BOX)).astype(float)/255;g=np.clip(g*1.25,0,1)
            p=np.pad(g>.3,1);o=np.zeros_like(p)
            for dy in(-1,0,1):
                for dx in(-1,0,1): o|=np.roll(p,(dy,dx),(0,1))
            o=o[1:-1,1:-1];y=oy+(k>>4)*16;X=(k&15)*16;b=x.a[y:y+16,X:X+16];b[:]=z
            b[o]=u[np.abs(g[o][:,None]*255-v[None]).argmin(1)]
HALO={270:(0,269,[((0,),(17,7,107,29)),((3,),(7,33.5,121,55))]),272:(1,271,[((0,),(4,4,251,28.5))]),
      273:(8,295,[((1,2),(5,5.6,122,26))]),275:(8,295,[((1,2),(5,5.6,122,26))]),296:(0,295,[((1,2),(5,5.6,122,26))])}
def halo(n,d,T,src):
    """모형 글자 뒤에 겹치는 후광 그림: 모형과 같은 외곽선으로 다시 그린다. 272.1은 한 줄을 두 줄로 나눈 그림"""
    import mesh,cv2
    k,m,L=HALO[n];x=Tex(d,T[k]);Z=8;two=n==272;w=256 if two else 128;h=32 if two else 58 if n==270 else 31
    M=np.zeros((h*Z,w*Z),'u1')
    for ps,(x0,y0,x1,y1) in L:
        G,(a,b,c,e)=mesh.outline(m,src,ps)
        for g in G:
            for p in getattr(g,'geoms',[g]):
                q=lambda r:np.array([((X-a)/(c-a)*(x1-x0)+x0,(e-Y)/(e-b)*(y1-y0)+y0) for X,Y in r.coords])*Z
                cv2.fillPoly(M,[np.round(q(p.exterior)).astype(int)]+[np.round(q(r)).astype(int) for r in p.interiors],255)
    f=lambda a:np.asarray(Image.fromarray(a.astype('u1')).resize((w,h),Image.BOX)).astype(float)/255
    D=lambda r:cv2.GaussianBlur(cv2.dilate(M,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(2*r*Z)+1,)*2)),(0,0),.5*Z)
    white=max(x.p[np.unique(x.a[:h//2+16]),:3].max(),1) if n!=296 else 205
    if n in(273,275): white=205
    A=np.zeros((h,w,4))
    if two: A[...,:3]=255;A[...,3]=f(D(3))*128
    else: A[...,:3]=np.minimum(1,f(cv2.GaussianBlur(M,(0,0),1.1*Z))*1.7)[...,None]*white;A[...,3]=np.minimum(1,f(D(4))*1.5)*128
    if two: A=np.concatenate([A[:,:128],A[:,128:]]);h=64
    cand=np.unique(x.a[:h]);r=x.near(A,cand);r[A[...,3]<2]=x.a[0,0];x.a[:h,:128]=r;x.save()
EX=[15,227,0,211,213,223,*HALO]
def patch(F):
    """images.txt대로 그린 뒤 특수한 그림(경고문·그루브 설명·글자판)을 고치고 다시 압축한다. 결과는 work/cache에 보관."""
    os.makedirs('work/cache',exist_ok=True);D={};raw={}
    def get(n):
        if n not in D: raw[n]=not lz.packed(F[n]);D[n]=dec(n)
        return D[n]
    R,E=draw.patch(get)
    assert not E,E
    me=b''.join(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),n),'rb').read() for n in SRC);todo=[];keep=set()
    for n in sorted(set(R)|set(EX)):
        d=bytes(R.get(n) or get(n));c='work/cache/z_'+hashlib.md5((me if n in EX else b'')+bytes([raw[n]])+d).hexdigest();keep.add(c)
        if n in EX and not os.path.exists(c): todo.insert(0,(n,d,raw[n],c,bytes(F[HALO[n][1]]) if n in HALO else None))
        elif not os.path.exists(c) and c not in [t[3] for t in todo]: todo.append((n,d,raw[n],c,None))
        R[n]=c
    if todo:
        with Pool(4) as p:
            for i,_ in enumerate(p.imap_unordered(one,todo,1)): print('\r압축',i+1,'/',len(todo),end='',flush=True)
        print()
    for n,c in R.items(): F[n]=open(c,'rb').read()
def one(a):
    num,src,rw,out,ms=a;R=[]
    if num in HALO: d=bytearray(src);halo(num,d,[t['o'] for t in tim2.find(d)],ms);R.append(bytes(d))
    def edit(n,fn,z=True):
        if n!=num: return
        d=bytearray(src);T=[t['o'] for t in tim2.find(d)]
        fn(d,T);R.append(bytes(d))
    def notice(d,T):
        im=Image.new('L',(512*4,512*4));g=ImageDraw.Draw(im)
        L=[(58,'주의!'),(114,'이 소프트웨어를 사용할 때는 방을 밝게 하고,'),(142,'눈에 부담이 가지 않도록 TV 화면에서 충분히 떨어져 주십시오.'),
           (198,'또한 건강을 위해 1시간마다 10~20분의 휴식을 취하고,'),(226,'피곤할 때나 수면이 부족할 때는 사용하지 마십시오.'),
           (254,'아주 드물게 강한 빛의 자극이나 점멸, TV 화면을 보다가'),(282,'일시적인 근육 경련·의식 상실 등의 증상을 겪는 분이 있습니다.'),
           (338,'이러한 경험이 있는 분은'),(366,'이 소프트웨어를 사용하기 전에 반드시 의사와 상담하십시오.'),
           (422,'또한 사용 중에 이러한 증상이 나타나면'),(450,'즉시 사용을 중지하고 의사의 진찰을 받으십시오.')]
        for y,s in L:
            for z in (19,18.5,18,17.5,17,16.5,16,15.5,15):
                f=ImageFont.truetype(B,z*4)
                if f.getlength(s)<504*4: break
            g.text((256*4,y*4),s,font=f,fill=255,anchor='mm')
        a=np.asarray(im.resize((512,512),Image.BOX)).astype(float)
        for i,o in enumerate(T):
            x=Tex(d,o);q=a[i//2*256:i//2*256+256,i%2*256:i%2*256+256]
            bg=s0=x.a[0,0];p=x.p.astype(float)
            g=q[...,None];used=np.unique(x.a);lum=p[used,:3].mean(1)  # 흑백 글자: 밝기만 맞춘다
            x.a=used[np.abs(g-lum).argmin(2)];x.save()
    edit(15,notice)
    def groove(d,T):
        x=Tex(d,T[0]);bg=x.a[2,2]
        for i,(a,b) in enumerate([('3단계로 공격력 UP','「슈퍼 콤보」'),('테크니컬한 연속 공격','「오리지널 콤보」'),('모든 공격을 받아넘기는','「블로킹」'),
            ('파워를 모아 「초필살기」','KO 직전에 저력 발휘'),('「파워 MAX」 발동으로','공격력 UP & 「MAX 초필살기」'),('공격 무효화 「저스트 디펜스」','「분노 폭발」로 공격력 UP'),
            ('에디트 모드에서 만든','「오리지널 그루브」')]):
            y=36*i
            for k,s in ((0,a),(1,b)):
                bx=(2,y+18*k,210,y+18*k+18)
                x.text(bx,s,16,bg=bg,fit=False,stroke=1)
        x.save()
    edit(227,groove)
    def tame(d,T):
        x=Tex(d,T[0]);bg=x.a[230,200];x.a[237:253,120:146]=bg
        im=Image.new('1',(26,16));ImageDraw.Draw(im).text((1,4),'모으기',font=ImageFont.truetype('Galmuri7.ttf',8),fill=1)
        m=np.asarray(im);w=x.near(np.array([[255,255,255,128.]]))[0];x.a[237:253,120:146][m]=w;cells(x);x.save()
    edit(0,tame,False)
    if num in(211,213):
        import strips
        edit(num,lambda d,T:strips.tex(num,d,T))
    if num==223:
        import terms
        edit(223,terms.tex)
    b=R[0] if R else src
    open(out+'.tmp','wb').write(b if rw else lz.enc(b));os.replace(out+'.tmp',out)
