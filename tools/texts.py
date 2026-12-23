"""대사(mesj_win/mesj_dm)와 실행파일 문자열 교체"""
import struct,json,os,glob
import codec
u=lambda d,o:struct.unpack_from('<I',d,o)[0]
def _repack(d,kind,tr):
    """문자열만 바꿔 다시 쓴다. 줄 수·포인터 구조는 그대로, 문자열 영역만 재배치(원본보다 커지면 오류)."""
    out=bytearray(d);ptrs=[]
    if kind=='win':
        A,B=u(d,0),u(d,4);C=48;N=104
        for c in range(C):
            a,b=u(d,A+4*c),u(d,B+4*c)
            for m in range(N): ptrs.append((f'{c}.{m}',u(d,a+4*m),b+m,d[b+m]))
    else:
        A,B=u(d,0),u(d,4)
        for m in range((len(d)-A)//4): ptrs.append((str(m),u(d,A+4*m),B+m,d[B+m]))
    return out,ptrs
def patch(d,kind,tr):
    out,ptrs=_repack(d,kind,tr)
    S={};spans={}
    for k,p,cp,n in ptrs:
        for j in range(n):
            o=u(d,p+4*j);e=d.index(b'\0',o);spans[o]=(e-o+4)&~3
    # 연속 영역으로 묶어 자유 공간 만들기
    free=[]
    for o in sorted(spans):
        if free and free[-1][1]==o: free[-1][1]=o+spans[o]
        else: free.append([o,o+spans[o]])
    for a,b in free: out[a:b]=bytes(b-a)
    pool={}
    def put(s):
        if s in pool: return pool[s]
        n=(len(s)+4)&~3
        for r in sorted(free,key=lambda r:r[1]-r[0]):
            if r[1]-r[0]>=n:
                o=r[0];r[0]+=n;out[o:o+len(s)]=s;pool[s]=o;return o
        raise MemoryError('문자열 공간 부족')
    done=set()
    ja={(k.split('.')[0],n,tuple(d[u(d,p+4*j):d.index(b'\0',u(d,p+4*j))] for j in range(n))):tr[k] for k,p,cp,n in ptrs if k in tr}
    for k,p,cp,n in sorted(ptrs,key=lambda x:0):
        t=tr.get(k) or ja.get((k.split('.')[0],n,tuple(d[u(d,p+4*j):d.index(b'\0',u(d,p+4*j))] for j in range(n))))  # 중복 대사
        if t is None: t=[None]*n
        L=[]
        for j in range(n):
            if p in done: break
            o=u(d,p+4*j)
            L.append(d[o:d.index(b'\0',o)] if t[0] is None else codec.enc(t[j]) if j<len(t) else b'')
        if p in done: continue
        done.add(p)
        if t[0] is not None and len(t)!=n:
            if len(t)>n: raise ValueError(f'{k}: 줄 수 초과')
            out[cp]=len(t)
        for j,s in enumerate(L): struct.pack_into('<I',out,p+4*j,put(s))
    return bytes(out)
def loadtr(pat):
    T={}
    for f in sorted(glob.glob(pat)):
        for l in open(f,encoding='utf8'):
            l=l.rstrip('\r\n')
            if not l or l[0]=='#': continue
            k,v=l.split('\t',1);T[k]=v.split('|')
    return T
def quotes(F):
    F[9]=patch(F[9],'win',loadtr('translation/win/*.tsv'))
    F[8]=patch(F[8],'dm',loadtr('translation/dm.tsv'))
CHAT=['부탁합니다','안녕하세요','고맙습니다','어떠냐!','한 번 더 부탁해!','졌습니다']
def elf(d):
    """같은 원문은 모두 함께 바꾼다. 빈 자리는 8바이트 정렬 채움까지만 사용(이름표는 12바이트 칸)."""
    out=bytearray(d);T={};err=[]
    for l in open('translation/elf.tsv',encoding='utf8'):
        l=l.rstrip('\r\n')
        if not l or l[0]=='#': continue
        a,v=l.split('\t',1);a=int(a,16);assert (d[a-1]==0 or a in(0x2bd658,0x2e3fd0,0x2e42f0)) and d[a],l
        T[a]=v.replace('\\t','\t')
    ja={d[a:d.index(b'\0',a)]:v for a,v in T.items()}
    import re
    for m in re.finditer(rb'[^\0]+',d[0x2bd600:0x2e7300]):
        o=0x2bd600+m.start();v=ja.get(m.group())
        if v is not None and len(m.group())>3: T.setdefault(o,v)
    for a,v in T.items():
        e=d.index(b'\0',a);cap=e
        if a<0x29f170: cap=a+11
        else:
            while (cap+1)%8 and d[cap+1]==0: cap+=1
        s=codec.enc(v)
        # 통신 화면은 원문 길이에 맞춘 고정 좌표라 짧아진 만큼 앞을 채워 가운데로 맞춘다(이름 뒤에 붙는 조사는 제외)
        j=d[a:e].decode('cp932')
        if 0x2df240<=a<0x2e14a0 and (j=='はい' or not re.match('[はのを%　 ]|です|に',j)) and len(s)<e-a: s=b' '*((e-a-len(s))//2)+s
        if len(s)>cap-a: err.append(f'{a:x} {len(s)}>{cap-a}: {d[a:e].decode("cp932")} / {v}');continue
        out[a:cap+1]=s+bytes(cap+1-a-len(s))
    if err: raise ValueError('길이 초과\n'+'\n'.join(err))
    b=b''
    for c in CHAT: x=codec.enc(c);b+=x+b' '*(16-len(x)) if len(x)%2 else x+'\u3000'.encode('cp932')*((16-len(x))//2)
    assert len(b)==96;out[0x29f170:0x29f1d0]=b
    import strings_ko,hook
    lab,lt,ln,lw=strings_ko.patch(out,d,[hook.outline,hook.title,hook.names,hook.width]);hook.install(out,None,lab);hook.install_title(out,lt);hook.install_names(out,ln);hook.gpresult(out);hook.install_width(out,lw);hook.trainlines(out)
    return bytes(out)
