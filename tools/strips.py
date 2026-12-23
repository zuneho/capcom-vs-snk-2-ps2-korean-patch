"""통신 화면의 긴 안내문. 원본은 그림에 이어 쓴 글을 판으로 조각내어 다시 이은 구조라 우리말과 조각 경계가 맞지 않는다.
그림의 그 자리를 비우고 낱말 단위로 새로 채운 뒤, 원래 판의 좌표를 낱말 조각에 맞춘다."""
import os,numpy as np,struct
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont
import tim2
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));FN=os.path.join(ROOT,'NanumSquareNeo-dEb.ttf')
W=(255,255,255)
# 이름: (그림 자리 [(y0,y1,x0,x1)], 글자 크기, 조각 사이 빈칸(점))
S={'안내':dict(img=[(211,0)],box=[(y,y+20,0,256) for y in range(50,230,20)],em=15,
     t=['채팅이나 게임을 하지 않고 최신 「통신 게임 이용 규약」이나','「통신 게임 규칙」을 읽기만 해도 요금이 부과됩니다.','청구서는 KDDI에서 고객님께 우편으로 보냅니다.','자세한 내용은 해설서를 보십시오.',
        '「통신 게임 이용 규약」과 「통신 게임 규칙」을 지키고','다른 이용자가 불쾌해할 행동은 하지 마십시오.']),
   '동의':dict(img=[(211,1)],box=[(5,25,0,256),(25,45,0,256),(45,65,0,176)],em=15.5,t=['반드시 보호자(가족 등)의 동의를 얻은 뒤 이용해 주십시오.']),
   '주의':dict(img=[(211,5),(213,8)],box=[(5,25,0,256),(26,46,0,256),(47,67,0,256),(68,88,0,256)],em=15,
     t=['처음에는 반드시 「신규 등록」부터 시작하십시오.','매칭 서비스용 NET 파일은 이 게임에서 쓸 수 없습니다.','핸들 네임을 입력해 주십시오.']),
   '로비':dict(img=[(211,6),(213,9)],box=[(165,184,90,256),(209,228,0,256),(230,249,0,256)],em=14,
     t=['최신 통신 대전 정보를','최신 통신 게임 이용 규약을','통신 대전 랭킹을','볼 수 있습니다','다운로드할 수 있습니다'])}
# (모형, 부품, 자료 이름, [(글 번호들, 왼쪽 x, 아래 y, 위 y, 가로 배율, 쓸 판 번호들)], 없앨 판 번호들)
L=[(210,0x7380,'안내',[((0,),-253,82,100,.98,(11,10,0,1)),((1,),-253,54,72,.98,(23,22,9,2)),((2,),-253,26,44,.98,(20,24,26,19)),((3,),-253,-2,16,.98,(17,18)),
      ((4,),-250,-120,-102,.98,(8,27,15,14)),((5,),-250,-150,-132,.98,(5,7,6))],(3,4,28,29,13,25,30)),
   (210,0x7380,'동의',[((0,),-253,-30,-12,1.0,(33,31,34))],(35,32)),
   (210,0x98dc,'주의',[((0,),-194,128.5,152.5,1.0,(14,16)),((1,),-194,104.5,128.5,1.05,(13,12,15))],()),
   (210,0xd918,'주의',[((0,),-114,111.5,135.5,1.0,(12,15))],()),
   (212,0x328f0,'주의',[((2,),-242,4,28,1.1,(2,8,3,7))],()),
   (212,0x333cc,'로비',[((0,3),-7.6,41.5,60.5,1.05,(15,16,17,7)),((1,3),-7.6,-8.5,10.5,1.05,(13,22,14,6)),((2,3),-7.6,-49,-30,1.05,(12,5,18)),((4,),-7.6,-68,-49,1.05,(26,4))],(1,))]
NUM=sorted({n for s in S.values() for n,_ in s['img']})
@lru_cache(None)
def layout(k):
    """글 → 조각 [(낱말들, y, x, 나비)]. 되도록 적은 조각으로 나눈다"""
    s=S[k];f=ImageFont.truetype(FN,s['em']*8);w=lambda t:int(np.ceil(f.getlength(t)/8))+5;free=[[y0,x0,x1] for y0,y1,x0,x1 in s['box']];R={}
    for i in sorted(range(len(s['t'])),key=lambda i:-w(s['t'][i])):
        q=s['t'][i].split(' ');out=[]
        while q:
            best=None
            for r in free:
                n=len(q)
                while n and w(' '.join(q[:n]))>r[2]-r[1]: n-=1
                c=(n,-(r[2]-r[1]))
                if n and (best is None or c>best[0]): best=(c,r,n)
            assert best,(k,s['t'][i],'자리가 모자람')
            _,r,n=best;t=' '.join(q[:n]);q=q[n:];out.append((t,r[0],r[1],w(t)));r[1]+=w(t)
        R[i]=out
    return R
def tex(num,d,ts):
    from images import Tex
    for k,s in S.items():
        for n,j in s['img']:
            if n!=num: continue
            t=Tex(d,ts[j]);y0,y1,x0,x1=s['box'][0];q=t.a[y0:y1,x0:x1];v=t.p[q];sat=v[...,:3].sum(2)*(v[...,3]>100)
            c=t.p[q.ravel()[sat.argmax()],:3] if k!='동의' else np.median(v[(v[...,0]>200)&(v[...,3]>100)][:,:3],0);bg=np.bincount(q.ravel(),minlength=256)*(t.p[:,3]<1);assert bg.any();bg=bg.argmax()
            for a,b,e,g in s['box']: t.a[a:b,e:g]=bg
            f=ImageFont.truetype(FN,s['em']*8);h=y1-y0
            for ps in layout(k).values():
                for tx,y,x,w in ps:
                    m=[]
                    for st in(0,14):
                        im=Image.new('L',(w*8,h*8));ImageDraw.Draw(im).text((20,h*8*.77),tx,font=f,fill=255,anchor='ls',stroke_width=st);m.append(np.asarray(im.resize((w,h),Image.BOX)).astype(float)/255)
                    o=np.maximum(*m);z=np.zeros((h,w,4));z[...,:3]=c*(m[0]/np.maximum(o,1e-6))[...,None];z[...,3]=o*128;r=t.near(z);r[o<.02]=bg;t.a[y:y+h,x:x+w]=r
            t.save()
def model(F):
    from faces import parts,slots
    for n,p,k,rows,kill in L:
        b=bytearray(F[n]);vo,uo,Q,m=parts(b)[p];lay=layout(k);h=S[k]['box'][0][1]-S[k]['box'][0][0];sp=S[k]['em']*.27-5
        G=lambda i:np.array([struct.unpack_from('<3f',b,vo+12*j) for j in i])
        use=[i for r in rows for i in r[5]]+list(kill);assert len(set(use))==len(use) and not any(set(Q[i])&set(Q[j]) for i in use for j in range(len(Q)) if i!=j and not(i in kill and j in kill)),hex(p)
        def put(i,x0,x1,y0,y1,u):
            v=G(Q[i]);c=v.min(0)/2+v.max(0)/2
            for j,(X,Y,Z) in zip(Q[i],v):
                a,e=X>c[0],Y<c[1];struct.pack_into('<3f',b,vo+12*j,x1 if a else x0,y0 if e else y1,Z);struct.pack_into('<2f',b,uo+8*j,(u[2] if a else u[0])/256,(u[3] if e else u[1])/256)
        mat={m[i] for r in rows for i in r[5]};assert len(mat)==1,(hex(p),mat)
        for ts,x,y0,y1,sc,fs in rows:
            ps=[q for t in ts for q in lay[t]];assert len(ps)<=len(fs),(hex(p),k,ts,len(ps),len(fs))
            for i,(t,y,X,w) in zip(fs,ps): put(i,x,x+w*sc,y0,y1,(X,y,X+w,y+h));x+=(w+sp)*sc
            for i in fs[len(ps):]: put(i,x,x,y0,y0,(0,0,0,0))
        for i in kill: put(i,0,0,rows[0][2],rows[0][2],(0,0,0,0))
        F[n]=bytes(b)
