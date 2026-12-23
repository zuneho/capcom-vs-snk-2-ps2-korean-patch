"""그림 붙은 판(모형)의 좌표 고치기: 글자 조각을 이어 붙이는 메뉴와, 글자 속 흰 점을 단색으로 빌려 쓰는 판"""
import struct,os,hashlib,numpy as np
import mesh,tim2,lz
def parts(b):
    """그림 좌표(0x4000)가 있는 부품: 위치 → (정점 위치, 좌표 위치, 면 목록, 면별 재질)"""
    a=np.frombuffer(bytes(b[:len(b)//4*4]),'<u4');R={}
    for x in np.nonzero((a[3:-1]==0x100)&(a[1:-3]>5)&(a[1:-3]<12))[0]:
        x=int(x);p=x*4+12;e=x*4+int(a[x+2]);C={}
        while p<e:
            t,c,s=struct.unpack_from('<3I',b,p);C[t]=(p,c,s);p+=s
            if s<12: break
        if 0x4000 in C and 0x800 in C:
            S=mesh.strips(b,C);m=np.frombuffer(b,'<u4',len(S),C[0x400][0]+12);l=np.frombuffer(b,'<u4',C[0x200][1],C[0x200][0]+12)
            R[x*4]=(C[0x800][0]+12,C[0x4000][0]+12,[s for _,s in S],[int(l[i]) for i in m])
    return R
def slots(b):
    """재질 → 그림 칸(-1=없음)"""
    a=np.frombuffer(bytes(b[:len(b)//4*4]),'<u4')
    for x in np.nonzero((a[:-6]==2)&(a[1:-5]>0)&(a[1:-5]<400)&(a[2:-4]>200))[0]:
        x=int(x);M=int(a[x+1]);e=x+int(a[x+2])//4;q=x+3;L=[]
        if e>len(a): continue
        while q<e and len(L)<M:
            s=int(a[q+2])
            if not 0x100<=s<=0x200: break
            L.append(int(a[q+67]) if s>=272 else -1);q+=s//4
        if len(L)==M: return L
def unpack(b):
    if not lz.packed(b): return b
    c='work/cache/u_'+hashlib.md5(b).hexdigest()
    if not os.path.exists(c): open(c,'wb').write(lz.dec(b)[0])
    return open(c,'rb').read()
# 모형: {그림 칸: (그림 파일, 순번)} — 흰 점을 빌려 쓰는 판이 있는 곳
WHITE={194:{1:(193,0)},199:{0:(200,5)},206:{0:(207,0)},212:{2:(213,5),5:(213,2),6:(213,7),7:(213,3),16:(213,9)},214:{0:(215,2)},216:{3:(217,2)},220:{0:(221,0)}}
BLACK={216:{6:(217,0)}}   # 검은 점을 빌려 쓰는 판
def patch(F,O):
    """F=고친 자료, O=원본 그림을 주는 함수(view.dec)"""
    n_=0
    for n,W,K in [(n,W,0) for n,W in WHITE.items()]+[(n,W,1) for n,W in BLACK.items()]:
        b=bytearray(F[n]);L=slots(b);G={}
        for s,(q,k) in W.items():
            o=O(q);t=tim2.find(o)[k];g=unpack(bytes(F[q]));u=tim2.find(g)[k];A=tim2.pal(o,t)[tim2.idx(o,t)];B=tim2.pal(g,u)[tim2.idx(g,u)]
            z=(B[...,:3].max(2)<=14)&(B[...,3]>=120) if K else B.min(2)>=245;z=np.pad(z,1);c=z[1:-1,1:-1];p=c&z[:-2,1:-1]&z[2:,1:-1]&z[1:-1,:-2]&z[1:-1,2:]
            w=next(v for v in (p&z[:-2,:-2]&z[2:,2:]&z[:-2,2:]&z[2:,:-2],p,c&z[1:-1,:-2]&z[1:-1,2:],c) if v.any())   # 되도록 넓은 흰 자리
            ys,xs=np.nonzero(w);assert len(ys),(q,k);G[s]=(A,ys,xs)
        for vo,uo,S,m in parts(b).values():
            for f,mm in zip(S,m):
                s=L[mm]
                if s not in G: continue
                uv=np.array([struct.unpack_from('<2f',b,uo+8*i) for i in f]);
                if np.ptp(uv,0).max()*256>4: continue
                A,ys,xs=G[s];h,w=A.shape[:2];c=uv.mean(0);x,y=min(w-1,int(c[0]*w)),min(h-1,int(c[1]*h))
                if (A[y,x][:3].max()>20 or A[y,x][3]<120) if K else A[y,x].min()<245: continue
                i=((ys-y)**2+(xs-x)**2).argmin();z=((xs[i]+.5)/w,(ys[i]+.5)/h);n_+=1
                for j in f: struct.pack_into('<2f',b,uo+8*j,*z)
        F[n]=bytes(b)
    def move(n,part,first,du=0,dv=0,uv=None,x=None,k=0):
        b=bytearray(F[n]);vo,uo,S,m=parts(b)[part];f=[s for s in S if s[0]==first][k];U=np.array([struct.unpack_from('<2f',b,uo+8*i) for i in f]);V=np.array([struct.unpack_from('<3f',b,vo+12*i) for i in f])
        for i,(u,v),(a,c,d) in zip(f,U.copy(),V.copy()):
            if uv: u=(uv[1] if u>U[:,0].mean() else uv[0])/256
            struct.pack_into('<2f',b,uo+8*i,u+du/256,v+dv/256)
            if x: struct.pack_into('<f',b,vo+12*i,x[1] if a>V[:,0].mean() else x[0])
        F[n]=bytes(b)
    # 컨트롤러: CONTROL+L+LER 세 조각 → 한 낱말(원래 자리의 가운데), 나머지 두 조각은 폭 0
    move(183,0xe38,4,uv=(98.5,255.5),x=(-492,58));move(183,0xe38,8,x=(58,58));move(183,0xe38,12,x=(58,58))
    # 버튼 설정 L.P+L.K 등: 따로 남긴 P·K 글자로
    for p in (0x4f14,0x55b8,0x5c5c): move(175,p,8,dv=-144);move(175,p,0,du=24,dv=-168)
    # 노 대미지·노 가드·노 회복: NORMAL의 NO 대신 '노' 글자로
    for p in (0x49fc,0x5f64,0x61cc): move(187,p,4,dv=-144,uv=(1,31))
    # SAVE DATA·LOAD DATA: 우리말 어순(데이터 저장·데이터 불러오기)으로 두 낱말의 자리를 바꾼다
    def swap(n,part,a,b):
        S=parts(F[n])[part][2];U=lambda f:np.ptp([struct.unpack_from('<2f',F[n],parts(F[n])[part][1]+8*i) for i in f],0).max()*256>4
        q=[f for f in S if U(f)];assert len(q)==2
        for f,x in zip(q,(a,b)): i=[g for g in S if g[0]==f[0]].index(f);move(n,part,f[0],x=x,k=i)
    swap(181,0x964,(-260,-20),(0,260));swap(181,0xbcc,(-250,-10),(10,260))
    for p in (0x2c4,0xe780): swap(185,p,(-320,-20),(20,320))
    print('판 좌표 고침: 흰 점',n_)
