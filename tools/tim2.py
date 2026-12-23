import struct,numpy as np
from PIL import Image
def info(d,o):
    fmt=d[o+5]; h=o+(0x80 if fmt==1 else 0x10)
    tot,cs,ims,hs,nc,pf,mm,ct,it,w,hh=struct.unpack_from('<IIIHHBBBBHH',d,h)
    return dict(o=o,h=h,tot=tot,cs=cs,ims=ims,hs=hs,nc=nc,ct=ct,it=it,w=w,ht=hh,img=h+hs,pal=h+hs+ims)
def pal(d,t,k=0):
    n=16 if t['it']==4 else 256
    cb=(t['ct']&0x3f)
    if cb==1:
        p=np.frombuffer(d,'<u2',n,t['pal']+k*n*2).astype(int);r=np.stack([(p&31)*255//31,(p>>5&31)*255//31,(p>>10&31)*255//31,np.where(p>>15,128,0)],1)
    elif cb==3: r=np.frombuffer(d,'u1',n*4,t['pal']+k*n*4).reshape(n,4).astype(int)
    else: r=np.stack([np.arange(n)*(255//(n-1))]*3+[np.full(n,128)],1)
    if n==256 and not t['ct']&0x80:
        i=np.arange(256); j=(i&~0x18)|((i&8)<<1)|((i&16)>>1); r=r[j]
    return r
def idx(d,t):
    w,h=t['w'],t['ht']
    if t['it']==5: return np.frombuffer(d,'u1',w*h,t['img']).reshape(h,w)
    b=np.frombuffer(d,'u1',w*h//2,t['img']);return np.stack([b&15,b>>4],1).reshape(h,w)
def image(d,t,k=0):
    if t['it'] in(4,5):
        a=pal(d,t,k)[idx(d,t)].copy()
    elif t['it']==3: a=np.frombuffer(d,'u1',t['w']*t['ht']*4,t['img']).reshape(t['ht'],t['w'],4).astype(int).copy()
    elif t['it']==1:
        p=np.frombuffer(d,'<u2',t['w']*t['ht'],t['img']).astype(int);a=np.stack([(p&31)*255//31,(p>>5&31)*255//31,(p>>10&31)*255//31,np.where(p>>15,128,0)],1).reshape(t['ht'],t['w'],4)
    else: raise ValueError(t['it'])
    a[...,3]=np.minimum(a[...,3]*2,255);return Image.fromarray(a.astype('u1'),'RGBA')
def find(d):
    r=[];o=d.find(b'TIM2')
    while o>=0:
        try:
            t=info(d,o)
            if 0<t['w']<=1024 and 0<t['ht']<=1024 and t['it'] in(1,2,3,4,5) and t['hs'] in(0x30,0x40,0x80,0x60,0x70,0x50): r.append(t)
        except struct.error: pass
        o=d.find(b'TIM2',o+4)
    return r
def pal128(p,a):
    """불투명을 255로 쓰는 그림은 알파를 128 기준으로 환산한다(그리는 쪽은 모두 128=불투명으로 계산). a=쓰인 색 번호"""
    n=np.bincount(np.asarray(a).ravel(),minlength=256)[:len(p)];p=p.copy()
    if (n*(p[:,3]>140)).sum()>.002*n.sum(): p[:,3]=np.round(p[:,3]*128/255)
    return p
