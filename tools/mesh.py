"""다각형 글자 모형(CONTINUE? 등) 읽기·그리기. 부품=[0x89f02,7,크기]+줄(0x100)+0x200+0x400+정점(0x800)+법선(0x1000)+색(0x8000)"""
import struct,numpy as np
def parts(b):
    R=[];a=np.frombuffer(b[:len(b)//4*4],'<u4');H=np.nonzero((a>>16==8)&(a&0xff00==0x9f00))[0]
    for i in H:
        p=int(i)*4;t,_,z=struct.unpack_from('<3I',b,p)
        if z<60 or p+z>len(b): continue
        q=p+12;d={'p':p,'z':z,'t':t}
        while q<p+z:
            k,n,s=struct.unpack_from('<3I',b,q)
            if s<12 or q+s>p+z: break
            d.setdefault(k,(q,n,s));q+=s
        if 0x100 in d and 0x800 in d: R.append(d)
    return R
def verts(b,d): q,n,s=d[0x800];return np.frombuffer(b,'<f4',n*3,q+12).reshape(-1,3)
def cols(b,d):
    if 0x8000 not in d: return None
    q,n,s=d[0x8000];return np.frombuffer(b,'<f4',n*4,q+12).reshape(-1,4)
def strips(b,d):
    q,n,s=d[0x100];r=q+12;S=[]
    for _ in range(n):
        c=struct.unpack_from('<I',b,r)[0];m=c&0x7fffffff;S.append((c>>31,struct.unpack_from(f'<{m}I',b,r+4)));r+=4+4*m
    return S
def draw(b,d,w=300,h=110):
    from PIL import Image,ImageDraw
    v=verts(b,d);lo,hi=v.min(0),v.max(0);k=min((w-4)/max(hi[0]-lo[0],1e-6),(h-4)/max(hi[1]-lo[1],1e-6))
    I=Image.new('RGB',(w,h),(60,60,100));D=ImageDraw.Draw(I);T=[]
    for f,s in strips(b,d):
        for x in range(len(s)-2): t=s[x:x+3];T.append((v[list(t),2].mean(),[((v[u,0]-lo[0])*k+2,(hi[1]-v[u,1])*k+2) for u in t]))
    zs=sorted({round(float(z),2) for z,_ in T})
    for z,t in sorted(T,key=lambda q:q[0]): D.polygon(t,fill=(255,230,0) if round(float(z),2)==zs[-1] else (0,0,0))
    return I

# ---- 한글 모형 만들기 ----
from functools import lru_cache
FONT='NanumSquareNeo-eHv.ttf'
@lru_cache(None)
def _font():
    from fontTools.ttLib import TTFont
    f=TTFont(FONT);return f,f.getGlyphSet(),f.getBestCmap(),f['head'].unitsPerEm
@lru_cache(None)
def glyph(c,tol):
    """글자 외곽선 다각형(1em=1), 나비"""
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    f,gs,cm,u=_font();p=DecomposingRecordingPen(gs);gs[cm[ord(c)]].draw(p);C=[];cur=[]
    for op,a in p.value:
        if op=='moveTo': cur=[a[0]]
        elif op=='lineTo': cur.append(a[0])
        elif op=='qCurveTo':
            s=cur[-1];q=list(a);P=[]
            for i in range(len(q)-1): e=q[i+1] if i==len(q)-2 else ((q[i][0]+q[i+1][0])/2,(q[i][1]+q[i+1][1])/2);P.append((q[i],e))
            for k,e in P:
                for t in(.25,.5,.75,1): cur.append(((1-t)**2*s[0]+2*t*(1-t)*k[0]+t*t*e[0],(1-t)**2*s[1]+2*t*(1-t)*k[1]+t*t*e[1]))
                s=e
        elif op=='curveTo':
            s=cur[-1];k,l,e=a
            for t in(.2,.4,.6,.8,1): cur.append(tuple((1-t)**3*s[j]+3*t*(1-t)**2*k[j]+3*t*t*(1-t)*l[j]+t**3*e[j] for j in(0,1)))
        elif op in('closePath','endPath'):
            if len(cur)>2: C.append([(x/u,y/u) for x,y in cur])
    A=lambda c:sum(c[i-1][0]*c[i][1]-c[i][0]*c[i-1][1] for i in range(len(c)))/2
    if not C: return None,gs[cm[ord(c)]].width/u
    sg=np.sign(A(max(C,key=lambda c:abs(A(c)))))
    g=unary_union([Polygon(c).buffer(0) for c in C if A(c)*sg>0]).difference(unary_union([Polygon(c).buffer(0) for c in C if A(c)*sg<0]))
    return g.simplify(tol),gs[cm[ord(c)]].width/u
def line(t,tol,sp=0):
    """글줄 전체를 [글자별 다각형]으로"""
    from shapely.affinity import translate
    x=0;R=[]
    for c in t:
        g,w=glyph(c,tol)
        if c==' ': w=.32
        if g is not None: R.append(translate(g,x))
        x+=w+sp
    return R
def tri(g):
    """구멍 있는 다각형 → 정점, 반시계 삼각형"""
    P=[];T=[]
    for p in getattr(g,'geoms',[g]):
        if p.area<1e-9: continue
        r=[list(p.exterior.coords)[:-1]]
        if not p.exterior.is_ccw: r[0].reverse()
        H=[list(h.coords)[:-1] for h in p.interiors]
        for h,o in zip(H,p.interiors):
            if o.is_ccw: h.reverse()
        off=len(P);O=r[0];L=[off+i for i in range(len(O))];P+=O
        from shapely.geometry import LineString,Polygon
        for h in sorted(H,key=lambda h:-max(q[0] for q in h)):
            o2=len(P);P+=h;hi=[o2+i for i in range(len(h))]
            E=[(P[L[i-1]],P[L[i]]) for i in range(len(L))]+[(h[i-1],h[i]) for i in range(len(h))]+[(k[i-1],k[i]) for k in H if k is not h for i in range(len(k))]
            best=None
            for d,i,j in sorted(((P[a][0]-P[b][0])**2+(P[a][1]-P[b][1])**2,i,j) for i,a in enumerate(L) for j,b in enumerate(hi)):
                s=LineString([P[L[i]],P[hi[j]]])
                if all(s.intersection(LineString(e)).is_empty or s.intersection(LineString(e)).length<1e-12 and any(np.allclose(q,s.intersection(LineString(e)).coords[0],atol=1e-9) for q in(P[L[i]],P[hi[j]])) for e in E):
                    # 다리가 안쪽을 지나는지
                    if p.buffer(1e-9).covers(s): best=(i,j);break
            i,j=best;L=L[:i+1]+hi[j:]+hi[:j+1]+L[i:]
        cr=lambda a,b,c:(P[b][0]-P[a][0])*(P[c][1]-P[a][1])-(P[b][1]-P[a][1])*(P[c][0]-P[a][0])
        def inside(q,a,b,c): return cr(a,b,q)>-1e-12 and cr(b,c,q)>-1e-12 and cr(c,a,q)>-1e-12
        while len(L)>3:
            n=len(L);c=[]
            for i in range(n):
                a,b,d=L[i-1],L[i],L[(i+1)%n];z=cr(a,b,d)
                if z<=1e-12: 
                    if abs(z)<=1e-12: c.append((9e9,i))
                    continue
                if any(inside(q,a,b,d) for q in L if P[q] not in(P[a],P[b],P[d])): continue
                e=[np.hypot(P[u][0]-P[v][0],P[u][1]-P[v][1]) for u,v in((a,b),(b,d),(d,a))];c.append((-z/max(e)**2,i))
            if not c: raise ValueError('삼각형 나누기 실패')
            z,i=min(c)
            if z<9e8: T.append((L[i-1],L[i],L[(i+1)%n]))
            del L[i]
        if cr(*L)>1e-12: T.append(tuple(L))
    return P,T
def stripify(T):
    """삼각형 → 줄(첫 삼각형 반시계)"""
    E={};left=set(range(len(T)));S=[]
    for i,t in enumerate(T):
        for k in range(3): E[t[k],t[(k+1)%3]]=i
    while left:
        best=[]
        for i in list(left)[:40]:
            for k in range(3):
                s=[T[i][k],T[i][(k+1)%3],T[i][(k+2)%3]];u={i}
                while 1:
                    a,b=s[-2],s[-1];e=(b,a) if (len(s)-2)%2==0 else (a,b)
                    e=(a,b) if (len(s)&1)==0 else (b,a)
                    # 다음 삼각형의 방향: len(s)짝수면 (a,b,x) 반시계, 홀수면 (b,a,x)
                    j=E.get(e)
                    if j is None or j not in left or j in u: break
                    u.add(j);s.append([v for v in T[j] if v not in(a,b)][0])
                if len(s)>len(best): best,bu=s,u
        S.append(best);left-=bu
    return S
def build(b,d,layers,keep=()):
    """layers={재질번호:(정점[x,y,z],삼각형)}; keep=그대로 둘 재질. 크기는 원본과 같게 맞춘다"""
    q,n,s=d[0x400];mt=struct.unpack_from(f'<{n}I',b,q+12);V0=verts(b,d);C0=cols(b,d);S0=strips(b,d)
    q,n0,s=d[0x1000];N0=np.frombuffer(b,'<f4',n0*3,q+12).reshape(-1,3)
    V=[];N=[];C=[];S=[];M=[]
    for t in sorted(set(mt)):
        ix=sorted({k for (f,x),u in zip(S0,mt) if u==t for k in x})
        if t in keep:
            m={k:len(V)+i for i,k in enumerate(ix)};V+=V0[ix].tolist();N+=N0[ix].tolist();C+=C0[ix].tolist()
            for (f,x),u in zip(S0,mt):
                if u==t: S.append((f,[m[k] for k in x]));M.append(t)
            continue
        P,T=layers.get(t,([],[]))
        if not T: P=[V0[ix[0]].tolist()];st=[[0,0,0]]
        else: st=stripify(T)
        A=V0[ix][:,:2]
        for p in P:
            k=ix[int(((A-p[:2])**2).sum(1).argmin())];C.append(C0[k].tolist());N.append(N0[k].tolist())
        o=len(V);V+=[list(p) for p in P];S+=[(0,[o+k for k in x]) for x in st];M+=[t]*len(st)
    q,n2,s2=d[0x200];c200=b[q:q+s2]
    tail=b''.join(b[d[k][0]:d[k][0]+d[k][2]] for k in sorted((k for k in d if isinstance(k,int) and k not in(0x100,0x200,0x400,0x800,0x1000,0x8000)),key=lambda k:d[k][0]))
    for k in range(9999):
        sz=12+12+sum(4+4*len(x) for f,x in S)+s2+12+4*len(M)+3*12+40*len(V)+len(tail)
        r=d['z']-sz
        if r<0: raise ValueError(f'자리 {-r} 모자람')
        if r==0: break
        if r>=40+0 : V.append(V[-1]);N.append(N[-1]);C.append(C[-1])
        else: S[-1][1].extend([S[-1][1][-1]]*(r//4));
    o=struct.pack('<6I',*struct.unpack_from('<3I',b,d['p']),0x100,len(S),12+sum(4+4*len(x) for f,x in S))
    o+=b''.join(struct.pack(f'<I{len(x)}I',len(x)|f<<31,*x) for f,x in S)
    o+=c200+struct.pack('<3I',0x400,len(M),12+4*len(M))+struct.pack(f'<{len(M)}I',*M)
    for k,a,w in((0x800,V,12),(0x1000,N,12),(0x8000,C,16)): o+=struct.pack('<3I',k,len(a),12+w*len(a))+np.array(a,'<f4').tobytes()
    o+=tail;assert len(o)==d['z'],(len(o),d['z'])
    return o
def fit(gs,box,sk,align,mx,dx=0):
    """글줄을 상자 box에 맞춘다: 높이는 꽉 차게, 나비는 mx배까지 늘림, 기울기 sk"""
    from shapely.affinity import affine_transform
    x0=min(g.bounds[0] for g in gs);y0=min(g.bounds[1] for g in gs);x1=max(g.bounds[2] for g in gs);y1=max(g.bounds[3] for g in gs)
    a,b,c,d=box;H=d-b;W=c-a-sk*H;ky=H/(y1-y0);kx=min(ky*mx,W/(x1-x0));w=kx*(x1-x0)
    X=a+(W-w)*{'l':0,'c':.5,'r':1}[align]+dx
    return [affine_transform(g,[kx,sk*ky,0,ky,X-kx*x0-sk*ky*y0,b-ky*y0]) for g in gs]
# 파일: {부품: (글자, 정렬, 최대 늘림, {재질:층 구분}, 상자 조정)}
TEXT={
202:{28:('승','l',1.2),29:('','l',1),30:('축하합니다!!','c',1.5)},
212:{9:('랭크 다운','c',1.35),20:('랭크 업','c',1.35)},
245:{24:('승자','c',1.5),25:('승자','c',1.5)},
251:{4:('라운드','r',1.45),5:('최종 라운드','c',1.45),6:('준비','c',1.5),7:('파이트!','c',1.4),9:('더블','c',1.5),10:('시간 초과','c',1.4),11:('무승부','c',1.5),13:('판정','c',1.5),14:('승리','c',1.5),15:('패배','c',1.5),16:('1P 승리','c',1.35),17:('2P 승리','c',1.35)},
269:{0:('새로운','c',1.5),3:('도전자 등장!','c',1.35)},
271:{102:('결','c',1.3),101:('과','c',1.3),0:('컨티뉴?','c',1.4),41:('이름 입력','c',1.4),131:('게임','c',1.5),132:('오버','c',1.5),133:('위','l',1.3),134:('위','l',1.3),135:('위','l',1.3),136:('위','l',1.3)},
295:{1:('최종','r',1.25),2:('스테이지','l',1.2),3:('in 오사카','c',1.3)}}
KEEP={(245,24):(0,1),(245,25):(0,)}
ROW={(269,0):(0,1,2),(269,3):(3,4,5,6)}
BOX={(271,102):76,(271,101):76}   # 결·과는 쓰이지 않는 %·$ 자리에, 크기는 글자 E에 맞춘다
SK=.2;SP=.06
def layer_box(b,d,t):
    q,n,s=d[0x400];mt=struct.unpack_from(f'<{n}I',b,q+12);v=verts(b,d)
    return v[sorted({k for (f,x),u in zip(strips(b,d),mt) if u in t for k in x})]
def make(n,b):
    """파일 n의 모형 글자를 한글로. 결과 bytes"""
    P=parts(b);o=bytearray(b);src={}
    for i,d in enumerate(P): q,m,s=d[0x800];src.setdefault(b[q:q+s],[]).append(i)
    for i,(t,al,mx) in TEXT[n].items():
        row=ROW.get((n,i),(i,));R=[P[k] for k in row];d=P[i];keep=KEEP.get((n,i),())
        q,m,s=d[0x400];mats=sorted(set(struct.unpack_from(f'<{m}I',b,q+12))-set(keep))
        # 층: 깊이가 같은 재질끼리 한 층(202.28은 재질 6개가 2층)
        zs={}
        for k in mats: zs.setdefault(round(float(layer_box(b,d,(k,))[:,2].mean()),3) if len(row)==1 else 0,[]).append(k)
        for tol in(.004,.007,.011,.016,.022,.03):
            try:
                L=[{} for _ in row]
                for z,ks in zs.items():
                    v=np.concatenate([layer_box(b,r,ks) for r in R])
                    if (n,i)==(271,0): v=v[v[:,1]>0]
                    if (n,i) in BOX:
                        e=P[BOX[n,i]];m2=struct.unpack_from(f'<{e[0x400][1]}I',b,e[0x400][0]+12)
                        v=np.concatenate([w for w in(layer_box(b,e,(k,)) for k in set(m2)) if abs(w[:,2].mean()-z)<.01])
                    bx=[*v[:,:2].min(0),*v[:,:2].max(0)]
                    if not t: continue
                    gs=fit(line(t,tol,SP),(bx[0],bx[1],bx[2],bx[3]),SK,al,mx)
                    if len(row)>1:
                        from scipy.interpolate import LinearNDInterpolator,NearestNDInterpolator
                        f1=LinearNDInterpolator(v[:,:2],v[:,2]);f2=NearestNDInterpolator(v[:,:2],v[:,2])
                        ce=[(layer_box(b,r,ks)[:,0].min(),layer_box(b,r,ks)[:,0].max()) for r in R]
                    G=[[] for _ in row]
                    for g in gs:
                        c=(g.bounds[0]+g.bounds[2])/2;k=min(range(len(row)),key=lambda k:max(ce[k][0]-c,c-ce[k][1],0)) if len(row)>1 else 0;G[k].append(g)
                    for k,gg in enumerate(G):
                        V=[];T=[]
                        for g in gg:
                            p,u=tri(g);h=len(V)
                            for x,y in p:
                                zz=z if len(row)==1 else float(f1(x,y));zz=float(f2(x,y)) if zz!=zz else zz
                                V.append((x,y,zz if len(row)>1 else float(v[0,2])))
                            T+=[tuple(h+w for w in t3) for t3 in u]
                        L[k][ks[0]]=(V,T)
                for r,l in zip(R,L):
                    nb=build(b,r,l,keep);q,m,s=r[0x800]
                    for c in src[b[q:q+s]]: assert P[c]['z']==r['z'];o[P[c]['p']:P[c]['p']+r['z']]=nb
                break
            except ValueError as e: err=e
        else: raise ValueError((n,i,t,str(err)))
        print(f'모형 {n}.{i} {t or "(비움)"} 오차 {tol} 사본 {len(src[b[P[i][0x800][0]:P[i][0x800][0]+P[i][0x800][2]]])}',flush=True)
    return bytes(o)
def patch(F):
    for n in TEXT:
        b=bytes(F[n]);F[n]=make(n,b);assert len(F[n])==len(b)

def outline(n,b,L):
    """(부품, …)의 앞 층 글자 외곽선과 원래 글자 범위: 후광 그림을 모형과 똑같이 맞출 때 쓴다"""
    P=parts(b);G=[];A=[]
    for i in L:
        t,al,mx=TEXT[n][i];v=np.concatenate([layer_box(b,P[k],range(9)) for k in ROW.get((n,i),(i,))])
        if len(ROW.get((n,i),(i,)))==1: v=v[v[:,2]>=v[:,2].max()-1e-3]
        if (n,i)==(271,0): v=v[v[:,1]>0]
        G+=fit(line(t,.004,SP),(*v[:,:2].min(0),*v[:,:2].max(0)),SK,al,mx);A.append(v)
    A=np.concatenate(A);return G,(*A[:,:2].min(0),*A[:,:2].max(0))
