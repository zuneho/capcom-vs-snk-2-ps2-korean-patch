"""translation/images.txt에 적힌 대로 그림 속 글자를 한글로 바꾼다.
원본 글자 덩어리의 실제 테두리 상자를 재서 지우고, 같은 상자·색·테두리·기울기로 한글을 그린다.
  @번호.그림[,번호.그림] 옵션…      옵션: o테두리 s그림자 i기울기(%) b번짐 f글꼴(B/E/H) g(세로 색변화) L(왼쪽 맞춤)
  y0-y1[:x0-x1] | 글자 분할x 글자 분할x …   ('-'는 원본 유지, _는 빈칸, ''는 지우기만)
  V x0,y0,x1,y1 | 글자        위→아래로 읽는 90도 돌린 글자 (U는 아래→위)
  D x0,y0,x1,y1 | 글자/글자    45도 스티커 글자
  K x0,y0,x1,y1 | 글자        가로줄마다 바탕색이 다른 단추 (KV=세로)
  A x0,y0,x1,y1 | 글자        원본을 지우지 않고 얹기(자막)
  N x0,y0,x1,y1 | sx,sy       원본의 다른 자리 무늬로 덮기
  J x0,y0,x1,y1+x0,y0,x1,y1 | 글자   둘로 나뉜 긴 글자"""
import re,os,hashlib
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import tim2
FN={'B':'NanumSquareNeo-cBd.ttf','E':'NanumSquareNeo-dEb.ttf','H':'NanumSquareNeo-eHv.ttf','G':'Galmuri7.ttf'}
SS=6
def comps(m):
    """8방향 연결 덩어리 번호"""
    import cv2
    return cv2.connectedComponents(m.astype('u1'),connectivity=8)
def blob(txt,w,h,opt):
    """w×h 상자(테두리·그림자 포함)에 꽉 차는 글자 농도, 테두리 농도"""
    o,s,sh,b=opt['o'],opt['s'],opt['i']/100,opt['b'];iw=w-2*o-s-b*2;ih=h-2*o-s-b*2
    iw,ih=max(iw,4),max(ih,4);fn=FN[opt['f']]
    lines=txt.split('/');n=len(lines);lh=ih/(n+(n-1)*.12)
    f=ImageFont.truetype(fn,200);r=f.getbbox('한글을',anchor='ls');k=200*lh*SS/(r[3]-r[1]);f=ImageFont.truetype(fn,max(4,round(k)));r=f.getbbox('한글을',anchor='ls')
    W=w*SS;H=h*SS;F=Image.new('L',(W,H))
    lean=sh*lh*SS
    nat=[f.getlength(t) for t in lines];lim=iw*SS-lean
    for j,t in enumerate(lines):
        em=k;gap=0;c=1
        q=max(nat) if opt['same'] else nat[j]
        if q>lim: c=lim/q
        else:
            c=min(opt['x'],lim/q)
            ng=sum(1 for q in t[:-1] if q!=" ")
            if ng: gap=min((lim-nat[j]*c)/ng,em*opt["t"])

        x=0
        hh=int(r[3]-r[1])+SS*4;T=Image.new('L',(int(W+em*2),hh))
        for ch in t:
            a=f.getlength(ch);g=Image.new('L',(int(a+em*.6),hh));ImageDraw.Draw(g).text((em*.3,SS*2-r[1]),ch,font=f,fill=255,anchor='ls')
            gw=max(1,int(g.width*c));g=g.resize((gw,g.height),Image.LANCZOS)
            X=int(x-em*.3*c+em*.3);T.paste(Image.new('L',g.size,255),(X,0),g);x+=a*c+(gap if ch!=" " else 0)
        x-=gap if len(t)>1 else 0
        if sh: T=T.transform(T.size,Image.AFFINE,(1,sh,-sh*T.height,0,1,0),Image.BICUBIC)
        px={'c':(o+b)*SS+(iw*SS-lean-x)/2,'l':(o+b)*SS,'r':(o+b)*SS+iw*SS-lean-x}[opt['al']]-em*.3
        y=(o+b)*SS+j*lh*1.12*SS-SS*2
        F.paste(Image.new('L',T.size,255),(int(round(px)),int(round(y))),T)
    a=np.asarray(F).astype(float)/255
    def down(v): return v.reshape(h,SS,w,SS).mean((1,3))
    if not o and not s: return down(a),down(a)
    L=F
    if o: L=L.filter(ImageFilter.MaxFilter(3)) if o*SS<2 else Image.fromarray(dil(np.asarray(F),o*SS))
    l=np.asarray(L).astype(float)/255
    if s:
        for d in range(SS//2,s*SS+1,SS//2): l=np.maximum(l,np.pad(np.asarray(L).astype(float)/255,((d,0),(d,0)))[:H,:W])
    if b:
        l=np.asarray(Image.fromarray((l*255).astype('u1')).filter(ImageFilter.GaussianBlur(b*SS*.55))).astype(float)/255;l=np.clip(l*1.5,0,1)
    if opt['soft']:
        a=np.asarray(F.filter(ImageFilter.GaussianBlur(opt['soft']*SS*.5))).astype(float)/255;a=np.clip(a*1.25,0,1)
    return down(a),np.maximum(down(l),down(a))
def dil(a,r):
    import cv2
    r=int(round(r));return cv2.dilate(a,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)))
class T:
    def __init__(s,d,k):
        s.d=d;s.t=tim2.find(d)[k];s.p=tim2.pal(d,s.t).astype(float);s.a=tim2.idx(d,s.t).astype(int).copy();s.p=tim2.pal128(s.p,s.a);s.o=s.a.copy();s.log=[]
    def pix(s,box): x0,y0,x1,y1=box;return s.p[s.a[y0:y1,x0:x1]]
    def put(s,box,rgba,cand,m=None):
        x0,y0,x1,y1=box;c=rgba.reshape(-1,4);p=s.p[cand]
        u,inv=np.unique(np.round(c/4).astype(int),axis=0,return_inverse=True);inv=inv.ravel();u=u*4.;o=np.zeros(len(u),int)
        for i in range(0,len(u),2048):
            q=u[i:i+2048];qa=np.minimum(q[:,3:]/128,1);pa=np.minimum(p[:,3:]/128,1)
            e=((q[:,None,:3]*qa[:,None]-(p[:,:3]*pa)[None])**2).sum(2)+(((1-qa)-(1-pa).T)*255)**2
            o[i:i+2048]=e.argmin(1)
        r=cand[o[inv]].reshape(y1-y0,x1-x0);v=s.a[y0:y1,x0:x1]
        if m is None: v[:]=r
        else: v[m]=r[m]
def quant(c): return (c//24).astype(int)
def mode(c):
    if len(c)==0: return None
    q=quant(c);u,i,n=np.unique(q,axis=0,return_inverse=True,return_counts=True);return np.median(c[i.ravel()==n.argmax()],0)
def draw(t,box,m,txt,opt,bgidx,rot=0,bgimg=None):
    """box 안 m(원본 글자 화소)을 지우고 그 테두리 상자에 txt를 그린다"""
    x0,y0,x1,y1=box;v=t.a[y0:y1,x0:x1];col=t.p[v];ys,xs=np.nonzero(m)
    if len(ys)==0: raise ValueError(('빈 상자',box,txt))
    bx=xs.min(),max(0,ys.min()-opt['e']),xs.max()+1,min(m.shape[0],ys.max()+1+opt['e'])
    ink=col[m];op=ink[ink[:,3]>90];op=op if len(op) else ink
    M=np.pad(m,1);inner=(M[2:,1:-1]&M[:-2,1:-1]&M[1:-1,2:]&M[1:-1,:-2]);ring=m&~inner
    fill=opt['c'];line=opt['l']
    rc=col[ring];rc=rc[rc[:,3]>60]
    if line is None and (opt['o'] or opt['s']): line=mode(rc if len(rc) else op)
    if fill is None:
        q=op
        if line is not None:
            far=np.abs(op[:,:3]-line[:3]).sum(1)>150;q=op[far] if far.any() else op
        fill=mode(q)
    fill=np.array(fill,float);line=None if line is None else np.array(line,float)
    fa=fill[3] if len(fill)>3 else 128
    cand=np.unique(t.o[max(0,y0-2):y1+2,max(0,x0-2):x1+2]);
    if opt['all']: cand=np.arange(256)
    if bgimg is None: v[m]=bgidx if np.ndim(bgidx)==0 else np.broadcast_to(np.asarray(bgidx)[:,None],v.shape)[m]
    else: v[:]=bgimg
    if np.ndim(bgidx)==0 and bgidx is not None and t.p[bgidx][3]<=4:   # 원본 글자 둘레의 아주 옅은 화소도 지운다
        y,x=slice(max(0,bx[1]-2),bx[3]+2),slice(max(0,bx[0]-2),bx[2]+2);z=v[y,x];z[(t.p[z][...,3]<=9)&(t.p[z][...,3]>0)]=bgidx
    if txt in("''",''): return
    w,h=bx[2]-bx[0],bx[3]-bx[1]
    if opt['w']: w=max(w,opt['w'])
    f,l=blob(txt,*((h,w) if rot else (w,h)),opt)
    if rot==1: f,l=np.rot90(f,-1),np.rot90(l,-1)
    if rot==2: f,l=np.rot90(f,1),np.rot90(l,1)
    X,Y=x0+bx[0],y0+bx[1];B=t.p[t.a[Y:Y+h,X:X+w]]
    f=f[:B.shape[0],:B.shape[1]];l=l[:B.shape[0],:B.shape[1]]
    fc=np.broadcast_to(fill[:3],B.shape[:2]+(3,)).copy()
    if opt['g']:
        g=[]
        for y in range(h):
            q=col[bx[1]+y][m[bx[1]+y]];q=q[q[:,3]>90]
            if line is not None and len(q): q=q[np.abs(q[:,:3]-line[:3]).sum(1)>150]
            g.append(np.median(q[:,:3],0) if len(q)>2 else (g[-1] if g else fill[:3]))
        g=np.array(g);g=np.array([g[max(0,i-1):i+2].mean(0) for i in range(h)]);fc=np.repeat(g[:,None],B.shape[1],1)
    lc=fc if line is None else np.broadcast_to(line[:3],fc.shape)
    L=np.maximum(f,l)[...,None];F=f[...,None];c=(fc*F+lc*(L-F))/np.maximum(L,1e-6);al=L*fa
    ba=np.minimum(B[...,3:]/128,1);A=np.minimum(al/128,1);oa=A+ba*(1-A);oc=(c*A+B[...,:3]*ba*(1-A))/np.maximum(oa,1e-6)
    t.put((X,Y,X+B.shape[1],Y+B.shape[0]),np.concatenate([oc,oa*128],2),cand,L[...,0]>.02)
    t.log.append((X,Y,X+w,Y+h))
def near(t,c): return int((np.abs(t.p[:,:3]-c[:3]).sum(1)+(t.p[:,3]<100)*999+np.abs(t.p[:,3]-128)).argmin())
def bgof(t,box,o=None):
    if o and o.get('T'): return int((t.p[:,3]*999-np.bincount(t.a.ravel(),minlength=256)).argmin())   # 투명 바탕 강제
    if o and o['B']: return near(t,o['B'])
    x0,y0,x1,y1=box;a=t.a[y0:y1,x0:x1].ravel();n=np.bincount(a,minlength=256);z=n*(t.p[:,3]<=4)
    return int(z.argmax()) if z.sum()>.04*len(a) else int(n.argmax())
def inkmask(t,box,bg,thr=40):
    c=t.pix(box);b=t.p[bg]
    if b[3]<=4: return c[...,3]>6
    return (np.abs(c[...,:3]-b[:3]).sum(2)*np.minimum(c[...,3]/128,1)>thr)
DEF=dict(o=0,s=0,i=0,b=0,f='H',g=0,al='c',x=1.2,t=.3,soft=0,c=None,l=None,all=0,same=0,w=0,B=None,O=0,e=0)
def opts(s,base=DEF):
    o=dict(base)
    for w in s.split():
        k,v=w[0],w[1:]
        if k in 'osib' and re.fullmatch(r'[\d.]+',v): o[k]=int(v) if k!='o' else float(v)
        elif k=='o': pass
        elif k=='f': o['f']=v
        elif w=='g': o['g']=1
        elif w in('L','R','C'): o['al']=w.lower()
        elif k=='x': o['x']=float(v)
        elif k=='t': o['t']=float(v)
        elif k=='S': o['soft']=float(v)
        elif w=='l': o['l']=None
        elif k in 'clB' and v: o[k]=[int(v[i:i+2],16) for i in (0,2,4)]+[128]
        elif w=='O': o['O']=1
        elif w=='T': o['T']=1
        elif re.fullmatch(r'e\d',w): o['e']=int(v)
        elif w=='all': o['all']=1
        elif w=='same': o['same']=1
        elif k=='w': o['w']=int(v)
        else: raise ValueError(w)
    o['o']=int(o['o']) if o['o']==int(o['o']) else o['o'];return o
def row(t,y0,y1,x0,x1,body,o):
    H,W=t.a.shape;y1=min(y1,H);x1=min(x1,W);box=(x0,y0,x1,y1);tk=body.split();segs=[];cut=x0
    for i in range(0,len(tk),2):
        e=int(tk[i+1]) if i+1<len(tk) else x1;segs.append((cut,e,tk[i].replace('_',' ')));cut=e
    bg=bgof(t,box,o);m=inkmask(t,box,bg);n,lab=comps(m);own=np.zeros(n,int)-1
    for c in range(1,n):
        ys,xs=np.nonzero(lab==c);h=(xs.mean()+x0)
        own[c]=next((i for i,(a,b,_) in enumerate(segs) if a<=h<b),len(segs)-1)
        a,b,_=segs[own[c]]
    X=np.arange(x0,x1)[None].repeat(y1-y0,0)
    for i,(a,b,s) in enumerate(segs):
        if s=='-': continue
        mm=(own[lab]==i)&m
        # 이웃과 붙은 덩어리는 경계에서 자른다
        mm&=(X>=a-6)&(X<b+6)
        far=(own[lab]!=i)&m&(X>=a+4)&(X<b-4)
        mm|=far
        if not mm.any(): raise ValueError(('글자 없음',y0,a,b,s))
        draw(t,box,mm,s,o,bg)
def run(d,k,lines,base):
    t=T(d,k)
    for ln in lines:
        h,b=ln.split('|',1);b=b.strip();h=h.split();o=opts(' '.join(h[(2 if h[0] in('V','U','D','K','KV','KU','A','J','N') else 1):]),base)
        q=re.fullmatch(r'(\d+)-(\d+)(?::(\d+)-(\d+))?',h[0])
        P=t.p
        if o['O']: t.p=P.copy();t.p[:,3]=128
        try:
            if q:
                a=[int(v) if v else None for v in q.groups()];row(t,a[0],a[1],a[2] or 0,a[3] or t.a.shape[1],b,o);continue
            B=[tuple(map(int,z.split(','))) for z in h[1].split('+')];box=B[0];b=b.replace('_',' ')
            if h[0] in 'VU': bg=bgof(t,box,o);draw(t,box,inkmask(t,box,bg),b,o,bg,1 if h[0]=='V' else 2)
            elif h[0][0]=='K':
                x0,y0,x1,y1=box;v=t.a[y0:y1,x0:x1];
                if h[0]=='K': e=v[:,:2];rb=np.repeat(np.array([[np.bincount(r).argmax()] for r in e]),x1-x0,1)
                else: e=v[:2];rb=np.repeat(np.array([[np.bincount(r).argmax() for r in e.T]]),y1-y0,0)
                if o['B']: rb=np.full(v.shape,near(t,o['B']))
                m=np.abs(t.p[v][...,:3]-t.p[rb][...,:3]).sum(2)>70;rot={'K':0,'KV':1,'KU':2}[h[0]]
                draw(t,box,m,b,dict(o,all=1),None,rot,rb)
            elif h[0]=='A':
                m=np.ones((box[3]-box[1],box[2]-box[0]),bool);v=t.a[box[1]:box[3],box[0]:box[2]].copy()
                draw(t,box,m,b,dict(o,all=1,c=o['c'] or [255,255,255,128],l=o['l'] or [0,0,0,128]),None,0,v)
            elif h[0]=='N': sx,sy=map(int,b.split(','));x0,y0,x1,y1=box;t.a[y0:y1,x0:x1]=t.o[sy:sy+y1-y0,sx:sx+x1-x0]
            elif h[0]=='J': join(t,B,b,o)
            elif h[0]=='D': diag(t,box,b,o)
        except Exception as e: raise RuntimeError((ln,repr(e)))
        finally: t.p=P
    i=t.t['img'];r=t.a.astype('u1').tobytes();d[i:i+len(r)]=r;return t
def join(t,B,b,o):
    """두 조각을 이어 붙인 가상 그림에서 그리고 다시 나눈다"""
    h=max(q[3]-q[1] for q in B);bg=bgof(t,B[0]);S=np.full((h,sum(q[2]-q[0] for q in B)),bg);x=0
    for q in B: S[:q[3]-q[1],x:x+q[2]-q[0]]=t.a[q[1]:q[3],q[0]:q[2]];x+=q[2]-q[0]
    v=T.__new__(T);v.p=t.p;v.a=S;v.o=S.copy();v.log=[];box=(0,0,S.shape[1],h);draw(v,box,inkmask(v,box,bg),b,o,bg);x=0
    for q in B: t.a[q[1]:q[3],q[0]:q[2]]=S[:q[3]-q[1],x:x+q[2]-q[0]];x+=q[2]-q[0]
def diag(t,box,txt,o):
    """45도 기울어 붙은 검은 글자: 검은 화소를 바탕색으로 지우고 같은 중심·같은 띠 폭에 그린다"""
    x0,y0,x1,y1=box;v=t.a[y0:y1,x0:x1];c=t.p[v];lum=c[...,:3].sum(2);m=(lum<330)&(c[...,:3].max(2)-c[...,:3].min(2)<90)&(c[...,3]>60)
    n,lab=comps(m)
    ys,xs=np.nonzero(m);u=(xs-ys)/2**.5;w=(xs+ys)/2**.5;L=u.max()-u.min();W=w.max()-w.min();cu=(u.max()+u.min())/2;cw=(w.max()+w.min())/2
    M=dil(m.astype('u1'),2)>0;bright=v[(lum>440)&(c[...,3]>60)] if not o['c'] else None
    lt=o['l'];bg=int(np.bincount(bright).argmax()) if lt is None else int(np.abs(t.p[:,:3]-lt[:3]).sum(1).argmin())
    M&=(np.abs(c[...,:3]-t.p[bg][:3]).sum(2)>20)&(lum<690);
    red=(c[...,:3].max(2)-c[...,:3].min(2)>=90);M&=~red if lt is None else True
    v[M]=bg
    f,_=blob(txt,int(round(L*(1.06+o['e']*.15))),int(round(W*(1.12 if '/' in txt else 1.35))),dict(o,o=0,s=0,b=0))
    S=4;im=Image.fromarray((f*255).astype('u1')).resize((f.shape[1]*S,f.shape[0]*S),Image.BICUBIC);R=Image.new('L',((x1-x0)*S,(y1-y0)*S));r=im.rotate(45,expand=True,resample=Image.BICUBIC)
    cx=(cu+cw)/2**.5;cy=(cw-cu)/2**.5;R.paste(r,(int(round((cx+.5)*S-r.width/2)),int(round((cy+.5)*S-r.height/2))))
    f=np.asarray(R).reshape(y1-y0,S,x1-x0,S).mean((1,3))/255
    B=t.p[v];F=f[...,None];C=np.concatenate([B[...,:3]*(1-F)+np.array([10,10,10])*F,B[...,3:]],2);t.put(box,C,np.unique(t.o[y0:y1,x0:x1]),f>.03)
def load(p=None):
    p=p or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'translation','images.txt');R={};cur=None
    for l in open(p,encoding='utf8'):
        l=l.rstrip('\n')
        if not l.strip() or l[0]=='#': continue
        if l[0]=='@':
            h=l[1:].split(None,1);o=opts(h[1] if len(h)>1 else '');cur=[]
            for a in h[0].split(','):
                n,k=map(int,a.split('.'));R.setdefault(n,[]).append((k,cur,o))
        else: cur.append(l)
    return R

ME=None
def key(d,k,ls,o):
    global ME
    if ME is None: ME=open(os.path.abspath(__file__),'rb').read().split(b'ME=None')[0]
    t=tim2.find(d)[k];i=t['img'];return hashlib.md5(ME+tim2.idx(d,t).tobytes()+tim2.pal(d,t).tobytes()+repr((ls,sorted(o.items(),key=str))).encode()).hexdigest()
def one(a):
    d,k,ls,o,c=a;d=bytearray(d)
    try: t=run(d,k,ls,o)
    except Exception as e: return c,str(e)[:300]
    i=t.t['img'];open(c+'.tmp','wb').write(bytes(d[i:i+t.t['w']*t.t['ht']]));os.replace(c+'.tmp',c);return c,None
def patch(D,only=None,jobs=2):
    """D={번호:풀린 자료}를 모두 고친다. 같은 그림은 한 번만 그리고 work/cache에 보관한다."""
    from multiprocessing import Pool
    os.makedirs('work/cache',exist_ok=True);S=load();R={n:bytearray(D(n)) for n in S if only is None or n in only};steps=[];err=[]
    for depth in range(4):
        todo={};use=[]
        for n in R:
            seen={}
            for k,ls,o in S[n]:
                seen[k]=seen.get(k,-1)+1
                if seen[k]!=depth: continue
                c='work/cache/g_'+key(R[n],k,ls,o);use.append((n,k,c))
                if not os.path.exists(c): todo[c]=(bytes(R[n]),k,ls,o,c)
        if todo:
            with Pool(jobs) as p:
                for c,e in p.imap_unordered(one,list(todo.values()),1):
                    if e: err.append(e)
        for n,k,c in use:
            if os.path.exists(c): b=open(c,'rb').read();i=tim2.find(R[n])[k]['img'];R[n][i:i+len(b)]=b
    return R,err
