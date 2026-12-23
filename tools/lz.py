"""캡콤 16비트 LZ. 플래그 u16(MSB 먼저) 16항목: 0=리터럴 u16, 1=복사(상위5비트 길이, 하위11비트 거리; 길이0이면 다음 u16이 길이). 거리0·길이0=끝"""
import numpy as np, numba as nb
@nb.njit(cache=True)
def _dec(s,o):
    n=len(s);p=0;q=0
    while p<n:
        f=s[p];p+=1
        for k in range(15,-1,-1):
            if p>=n: return q,p,0
            v=s[p];p+=1
            if (f>>k)&1:
                L=v>>11;d=v&0x7ff
                if L==0:
                    if p>=n: return q,p,-1
                    L=s[p];p+=1
                if d==0:
                    return q,p,(1 if L==0 else -1)
                if d>q or q+L>len(o): return q,p,-1
                for _ in range(L): o[q]=o[q-d];q+=1
            else:
                if q>=len(o): return q,p,-1
                o[q]=v;q+=1
    return q,p,0
def dec(b,limit=1<<23):
    s=np.frombuffer(b[:len(b)//2*2],'<u2').astype(np.int64)
    o=np.zeros(limit,np.int64);q,p,e=_dec(s,o)
    if e<0: raise ValueError('bad')
    return o[:q].astype('<u2').tobytes(),int(p)*2,e==1
@nb.njit(cache=True)
def _best(s,W):
    n=len(s);bl=np.zeros(n,np.int64);bd=np.zeros(n,np.int64)
    last=np.full(65536,-1,np.int64);prev=np.full(n,-1,np.int64)
    for i in range(n):
        j=last[s[i]];b=0;d=0;c=0
        if i>0 and bl[i-1]>64:   # 긴 반복 구간은 이어받기
            b=bl[i-1]-1;d=bd[i-1]
            j=-1 if b>512 else j
        while j>=0 and i-j<=W and c<2048:
            if i+b<n and s[j+b]==s[i+b]:
                L=1
                while i+L<n and L<60000 and s[j+L]==s[i+L]: L+=1
                if L>b: b=L;d=i-j
            j=prev[j];c+=1
        bl[i]=b;bd[i]=d
        prev[i]=last[s[i]];last[s[i]]=i
    return bl,bd
@nb.njit(cache=True)
def _enc(s,W):
    n=len(s);bl,bd=_best(s,W)
    cost=np.zeros(n+1,np.int64);ch=np.zeros(n,np.int64)
    for i in range(n-1,-1,-1):
        c=17+cost[i+1];k=0
        m=min(bl[i],31)
        for L in range(1,m+1):
            v=17+cost[i+L]
            if v<c: c=v;k=L
        if bl[i]>31:
            v=33+cost[i+bl[i]]
            if v<c:c=v;k=bl[i]
        cost[i]=c;ch[i]=k
    return ch,bd
def _emit(s,ch,bd):
    s=s.tolist();ch=ch.tolist();bd=bd.tolist();n=len(s);out=[];i=0;k_=0;fp=0
    while True:
        if k_%16==0: fp=len(out);out.append(0)
        bit=15-k_%16;k_+=1
        if i>=n: out[fp]|=1<<bit;out+=[0,0];break
        k=ch[i]
        if k==0: out.append(s[i]);i+=1
        else:
            out[fp]|=1<<bit
            if k<=31: out.append(k<<11|bd[i])
            else: out+=[bd[i],k]
            i+=k
    return np.array(out,'<u2').tobytes()
def enc(b):
    s=np.frombuffer(b,'<u2').astype(np.int64);return _emit(s,*_enc(s,2047))
def packed(b):
    """압축 자료인가. 압축된 채로도 TIM2 머리말이 그대로 보일 수 있으므로 끝 표시까지 풀리는지로 판정한다"""
    try: d,n,e=dec(b)
    except ValueError: return False
    return e and len(d)>64 and len(b)-n<2048
