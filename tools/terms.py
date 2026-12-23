"""통신 약관(모형 222·그림 223). 원본은 글자판의 글자를 판 하나씩으로 붙인 화면이라,
한글 글자판(223.1~)·제목판(223.0)을 새로 그리고 판을 다시 배치한다. 문장은 translation/terms.txt"""
import os,re,struct,numpy as np
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont
import mesh,tim2
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FN=os.path.join(ROOT,'NanumSquareNeo-cBd.ttf');FT=os.path.join(ROOT,'NanumSquareNeo-eHv.ttf')
EM=16.2;CH=18;K=CH/16.2          # 본문 글자 크기(점), 글자칸 높이, 화면 1단위당 점
TE=16.2;TH=20                      # 제목
SP=5.6                           # 띄어쓰기(화면 단위)
MAT={0:3,1:0,2:1,3:2}            # 그림 순번 → 모형 재질 번호
TEXSLOT={0:0,1:1,2:2,3:3}
WORDS=['이용자','서비스','캡콤','행위','정보','경우','제삼자','타인','책임','등록','조직','사칭','습니다.','합니다.']   # 한 판으로 묶는 낱말(판 수 절약)
BASE=14.3;TBASE=15.6             # 칸 안의 글자 밑줄 높이
FREE=(25,226)                    # 223.0에서 새로 쓰는 줄(위의 주황 제목, 아래의 노란 제목은 images.txt가 그린다)
def load():
    P=[]
    for l in open(os.path.join(ROOT,'translation','terms.txt'),encoding='utf8'):
        l=l.rstrip('\r\n')
        if not l or l[0]=='#': continue
        if l[0]=='@': P.append(([int(x,16) for x in l[1:].split('+')],[],[]));continue
        a,b=l.split(' | ',1)
        if a[:2]=='T ': P[-1][1].append((a[2:].strip(),b))
        else: P[-1][2].append((a.strip(),b))
    return P
def em(f,c):
    """글자 나비(점). 낫표는 빈 쪽을 줄인다"""
    return EM*.56 if c in '「」' else f.getlength(c)/8
def cell(f,s,w,h,base,st=0):
    """칸 밖으로 넘치지 않게 한 칸씩 그린 농도"""
    im=Image.new('L',(w*8,h*8));D=ImageDraw.Draw(im)
    if s in '「」': a,_,b,_=f.getbbox(s,anchor='ls');D.text((w*8-10-b if s=='「' else 10-a,base*8),s,font=f,fill=255,anchor='ls')
    else: D.text((w*4,base*8),s,font=f,fill=255,anchor='ms',stroke_width=st)
    return np.asarray(im.resize((w,h),Image.BOX)).astype(float)
def cut(s):
    return re.findall('|'.join(map(re.escape,WORDS))+'|.',s)
@lru_cache(None)
def atlas():
    """본문 글자 → (그림, x, y, 나비), 제목 → (y, x, 나비)"""
    f=ImageFont.truetype(FN,EM*8);ch=sorted({c for _,_,B in load() for a,b in B for c in a+b if c not in ' /'})+WORDS
    A={};t,x,y=1,2,0
    A['']=(1,0,0,2)               # 검은 바탕 점
    for c in ch:
        w=int(np.ceil(em(f,c)+.6))
        if x+w>256: x=0;y+=CH
        if y+CH>256: t+=1;x=y=0
        A[c]=(t,x,y,w);x+=w
    g=ImageFont.truetype(FT,TE*8);T={};x,y=0,FREE[0]
    S=sorted({s for _,H,_ in load() for a,b in H for s in (a,b) if s!='-'},key=lambda s:(-g.getlength(s),s))
    R=[]                          # 남는 자리에 채워 넣기
    for s in S:
        w=int(np.ceil(g.getlength(s)/8))+5
        r=next((r for r in R if r[1]+w<=256),None)
        if r is None:
            r=[y,0];R.append(r);y+=TH
            assert y<=FREE[1],'제목판이 모자람'
        T[s]=(r[0],r[1],w);r[1]+=w
    return A,T
def tex(d,ts):
    """223의 그림을 새로 그린다. ts=그림 위치 목록"""
    from images import Tex
    A,T=atlas();n=max(a[0] for a in A.values());assert n<=3,n
    f=ImageFont.truetype(FN,EM*8)
    for k in range(1,n+1):
        g=np.zeros((256,256))
        for c,(t,x,y,w) in A.items():
            if t==k and c: g[y:y+CH,x:x+w]=np.minimum(cell(f,c,w,CH,BASE)*1.12,255)
        t=Tex(d,ts[k]);u=np.unique(t.a);u=u[t.p[u,3]>=t.p[:,3].max()-2];v=t.p[u,:3].mean(1);t.a=u[np.abs(g[...,None]-v).argmin(2)];t.save()
    t=Tex(d,ts[0]);y0,y1=FREE;g=ImageFont.truetype(FT,TE*8);a=np.zeros((y1-y0,256));o=a.copy()
    for s,(y,x,w) in T.items():
        for q,st in((a,0),(o,13)): q[y-y0:y-y0+TH,x:x+w]=cell(g,s,w,TH,TBASE,st)/255
    c=np.zeros(a.shape+(4,));m=np.maximum(a,o);c[...,:3]=(255*a/np.maximum(m,1e-6))[...,None];c[...,3]=m*128
    bg=t.a[24,250];assert t.p[bg][3]<3,t.p[bg]
    r=t.near(c);r[m<.02]=bg;t.a[y0:y1]=r
    z=t.a[y1:256,0:130];z[:]=bg;t.save()     # 쓰지 않게 된 제목 조각
    t=Tex(d,ts[6]);z=t.a[0:28,84:91];z[:]=np.nonzero(t.p[:,3]<1)[0][0];t.save()   # '동의 함' 옆에 남는 원본 획(검은 바탕과 이어져 있다)
def read(b,p):
    q=p+12;e=p+struct.unpack_from('<I',b,p+8)[0];C={}
    while q<e:
        t,n,s=struct.unpack_from('<3I',b,q)
        if s<12: break
        C[t]=(q,n,s);q+=s
    S=[s for _,s in mesh.strips(b,C)];G=lambda t,w:np.frombuffer(b,'<f4',C[t][1]*w,C[t][0]+12).reshape(-1,w)
    m=np.frombuffer(b,'<u4',C[0x400][1],C[0x400][0]+12);l=list(struct.unpack_from(f'<{C[0x200][1]}I',b,C[0x200][0]+12))
    return S,[l[i] for i in m],G(0x800,3),G(0x4000,2),G(0x8000,4),l,C,e
def write(b,p,Q,l0):
    """판 목록 Q=[(재질, [4점 xyz], [4점 uv])]로 부품을 같은 크기로 다시 쓴다"""
    use=[]
    for q in Q:
        if q[0] not in use: use.append(q[0])
    lst=use+[x for x in l0 if x not in use][:max(0,len(l0)-len(use))]
    z=struct.unpack_from('<I',b,p+8)[0];V=[v for q in Q for v in q[1]];U=[u for q in Q for u in q[2]];S=[[4*i,4*i+1,4*i+2,4*i+3] for i in range(len(Q))]
    while 1:
        n=12+12+sum(4+4*len(s) for s in S)+12+4*len(lst)+12+4*len(S)+48+48*len(V);r=z-n
        if r<0: raise ValueError(f'{p:x}: 판이 너무 많음 {-r}')
        if r>=48: k=r//48;V+=[V[-1]]*k;U+=[U[-1]]*k;continue
        if r: S[-1]=S[-1]+[S[-1][-1]]*(r//4);continue
        break
    o=struct.pack('<3I',*struct.unpack_from('<3I',b,p))+struct.pack('<3I',0x100,len(S),12+sum(4+4*len(s) for s in S))+b''.join(struct.pack(f'<{len(s)+1}I',len(s),*s) for s in S)
    o+=struct.pack(f'<3I{len(lst)}I',0x200,len(lst),12+4*len(lst),*lst)+struct.pack(f'<3I{len(S)}I',0x400,len(S),12+4*len(S),*[lst.index(q[0]) for q in Q])
    N=np.tile(np.array([0,0,1],'<f4'),(len(V),1));C=np.full((len(V),4),255,'<f4')
    for t,a in((0x800,V),(0x1000,N),(0x4000,U),(0x8000,C)): a=np.array(a,'<f4');o+=struct.pack('<3I',t,len(V),12+a.nbytes)+a.tobytes()
    assert len(o)==z,(len(o),z);b[p:p+z]=o
def model(b,log=None):
    """222의 부품을 한글 배치로"""
    b=bytearray(b);A,T=atlas();f=ImageFont.truetype(FN,EM*8);adv=lambda c:SP if c==' ' else em(f,c)/K
    def quad(m,x0,x1,y0,y1,z,u): a,c,d,e=[v/256 for v in u];return (m,[(x1,y1,z),(x0,y1,z),(x1,y0,z),(x0,y0,z)],[(d,c),(a,c),(d,e),(a,e)])
    def put(Q,s,x,y0,y1,z):
        for c in cut(s):
            if c!=' ':
                t,u,v,w=A[c];o=(w/K-adv(c))/2;Q.append(quad(MAT[t],x-o,x+w/K-o,y0,y1,z,(u+.25,v+.25,u+w-.25,v+CH-.25)))
            x+=adv(c)
        return x
    def bar(Q,x0,x1,y0,y1,z): Q.append(quad(MAT[1],x0,x1,y0,y1,z-.05,(.5,.5,1.5,1.5)))
    for ps,H,B in load():
        R=[];keep={};Q={};L0={};Z={}
        for p in ps:
            S,m,V,U,C,l,ch,e=read(bytes(b),p);L0[p]=l;keep[p]=[];Q[p]=[];Z[p]=V[:,2].max();g={}
            for s,mm in zip(S,m):
                v=V[list(s)];tt=mm in(3,12,13)      # 제목판 재질
                if mm in(8,15) and p==0x132894 or mm==3 and p==0x132894: keep[p].append((mm,v.tolist(),U[list(s)].tolist()));continue
                g.setdefault((tt,round(v[:,1].mean()/6)),[]).append((v[:,0].min(),v[:,0].max(),v[:,1].min(),v[:,1].max()))
            rows=[]                                  # 가까운 높이끼리 한 줄로
            for (tt,_),q in sorted(g.items(),key=lambda k:-np.mean([x[2] for x in k[1]])):
                if rows and rows[-1][0]==tt and abs(np.mean([x[2] for x in rows[-1][1]])-np.mean([x[2] for x in q]))<5: rows[-1][1].extend(q)
                else: rows.append((tt,list(q)))
            R+=[(p,tt,sorted(q)) for tt,q in rows]
        TR=[r for r in R if r[1]];BR=[r for r in R if not r[1]];assert len(TR)==len(H),(hex(ps[0]),len(TR),len(H))
        for (p,_,q),(n,s) in zip(TR,H):              # 제목
            y0=np.median([x[2] for x in q]);y1=np.median([x[3] for x in q]);yc=(y0+y1)/2;x=q[0][0]
            if n!='-':
                k=max(range(1,min(len(q),4)),key=lambda i:q[i][0]-q[i-1][1]) if len(q)>2 else 1
                ty,tx,tw=T[n];r=q[k-1][1];w=tw;c=(x+r)/2;Q[p].append(quad(q_mat(L0[p]),c-w/2,c+w/2,yc-TH/2,yc+TH/2,Z[p],(tx,ty+.25,tx+tw,ty+TH-.25)));x=q[k][0]
            ty,tx,tw=T[s];Q[p].append(quad(q_mat(L0[p]),x,x+tw,yc-TH/2,yc+TH/2,Z[p],(tx,ty+.25,tx+tw,ty+TH-.25)))
        if B:
            X0=min(x[0] for r in BR for x in r[2]);X1=max(x[1] for r in BR for x in r[2]);lab=any(a!='-' for a,_ in B)
            TX=X0
            if lab: TX=min(x[0] for r in BR for x in r[2] if x[0]>X0+44)
            if p==0x132894: X1=247
            isl=[lab and r[2][0][0]<X0+20 for r in BR]
            st=[i for i in range(len(BR)) if isl[i]];
            if B[0][0]=='-': st=[0]+st if (not st or st[0]) else st
            if p==0x132894: st.append(len(BR)-1)
            assert len(st)==len(B),(hex(ps[0]),len(st),len(B),[r[2][0] for r in BR])
            for i,(a,s) in enumerate(B):
                sl=BR[st[i]:(st+[len(BR)])[i+1]];tx=TX
                if a=='-' and p==0x132894: tx=sl[0][2][0][0]
                L=[]
                for par in s.split('/'):
                    cur='';w=0
                    for word in par.split(' '):
                        d=sum(map(adv,word))
                        if cur and w+SP+d>X1-tx: L.append((cur,w));cur='';w=0
                        w+=d+(SP if cur else 0);cur+=(' ' if cur else '')+word
                    L.append((cur,w))
                if len(L)>len(sl): raise ValueError(f'{ps[0]:x} {a}: {len(L)}줄 > {len(sl)}줄')
                if log is not None: log.append((ps[0],a,len(L),len(sl),max(w for _,w in L)))
                if a!='-':
                    p,_,q=sl[0];q=[x for x in q if x[0]<X0+44];y0,y1=np.median([x[2] for x in q]),np.median([x[3] for x in q]);bar(Q[p],X0,X0+40,y0,y1,Z[p]);w=sum(map(adv,a));put(Q[p],a,X0+20-w/2,y0,y1,Z[p])
                for (p,_,q),(t,w) in zip(sl,L):
                    y0,y1=np.median([x[2] for x in q]),np.median([x[3] for x in q]);bar(Q[p],tx-1,tx+w+2,y0,y1,Z[p]);put(Q[p],t,tx,y0,y1,Z[p])
                    if p==0x132894 and a=='-':       # 물결 밑줄은 「」 안의 말에 맞춘다
                        i0=t.index('「')+1;i1=t.index('」');k0=tx+sum(map(adv,t[:i0]));k1=tx+sum(map(adv,t[:i1]));W=[q for q in keep[p] if q[0]!=3];o0=min(v[0] for q in W for v in q[1]);o1=max(v[0] for q in W for v in q[1])
                        for q in W:
                            for v in q[1]: v[0]=k0+(v[0]-o0)/(o1-o0)*(k1-k0)
        for p in ps:
            q=sorted(Q[p]+keep[p],key=lambda q:(q[0]==3,q[0]));q.sort(key=lambda r:(r[0] in(3,12,13),r[0]))
            if not q: bar(q,0,0,0,0,Z[p])          # 글이 앞쪽에서 끝나 비게 된 부품
            write(b,p,q,L0[p])
    return bytes(b)
def q_mat(l): return next(x for x in l if x in(3,12,13))   # 그 부품이 원래 쓰던 제목판 재질
