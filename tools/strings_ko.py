"""포인터로 참조되는 문자열(커맨드 리스트·영문 메뉴)을 한글로 바꾸고 영역을 다시 채운다.
표기: {..}=전각 삽입(0xFF), [..]=0.8배 전각(0xFE, 파일에서는 쓰지 않음), <XX>=버튼·방향 기호"""
import struct,re
import codec
B=0xFFF80;A0,A1=0x2d6ef0,0x2da5b0
LONG=[]
# 글꼴이 올라오지 않는 화면(타이틀·대기)용: 영문 글자판의 소문자 자리에 그린 한글
CELL='버튼을누르시오게임도전자없음서바이벌모드컨티뉴위캡콤대밀리어네파팅'
CODE=[*range(0x61,0x7b),0x89,0x8a,0x8d,0x8e,0x8f,0x7d,0x80]   # 글자판에서 쓰이지 않는 자리
def parse(s):
    o=b''
    for t in re.findall(r'\{[^{}]*\}|\[[^\[\]]*\]|<[0-9A-F]{2}>|.',s):
        if t[0]=='{' : o+=b'\xff'+codec.enc(t[1:-1])+b'\xff'
        elif t[0]=='[' and len(t)>1: o+=codec.enc(t[1:-1])   # nfDisp로 바로 찍는 화면: 글꼴 전환 부호를 쓰지 않는다
        elif len(t)==4 and t[0]=='<': o+=bytes([int(t[1:3],16)])
        elif t in CELL: o+=bytes([CODE[CELL.index(t)]])
        else: o+=t.encode('ascii')
    return o.replace(b'\xff\xff',b'')
def rows(p):
    for l in open(p,encoding='utf8'):
        l=l.rstrip('\r\n')
        if l and l[0]!='#':
            a,v=l.split('\t',1);yield int(a,16),v
def relocs(d):
    """재배치 표: (주소, 종류)"""
    for i in range(0,0xd8cd8,8):
        o,inf=struct.unpack_from('<II',d,0x3cf1f0+i);yield o,inf&255
def patch(out,d,cave):
    """out: 이미 다른 문자열을 바꾼 bytearray. 남는 자리 끝에 cave 코드를 넣고 주소를 돌려준다."""
    R32={o-B for o,t in relocs(d) if t==2}
    P={}
    for o in range(0x29e000,0x2f5b00,4):
        if o in R32: P.setdefault(struct.unpack_from('<I',d,o)[0]-B,[]).append(o)
    pos=A0;pool={};end=A1
    out[A0:A1]=bytes(A1-A0)
    def put(b):
        nonlocal pos
        if b not in pool:
            assert pos+len(b)+1<=end,'문자열 공간 부족';out[pos:pos+len(b)]=b;pool[b]=pos;pos+=len(b)+1
        return pool[b]
    def point(a,b):
        assert P.get(a),hex(a);q=put(b)
        for o in P[a]: struct.pack_into('<I',out,o,q+B)
    LO=[o-B for o,t in relocs(d) if t==6]
    def code(a,b):
        """코드가 직접 가리키는 문자열: 같은 lui를 쓰는 자리로 옮기고 addiu 값만 바꾼다"""
        v=a+B;h=(v+0x8000)>>16;n=0
        for o in LO:
            w=struct.unpack_from('<I',d,o)[0]
            if w>>26==9 and w&0xffff==v&0xffff and hi_ok(d,o,w>>21&31,h):
                q=put(b)+B;assert (q+0x8000)>>16==h,hex(a);struct.pack_into('<I',out,o,w&0xffff0000|q&0xffff);n+=1
        assert n,hex(a)
    asc=[(a,parse(v)) for a,v in rows('translation/ascii.tsv')]
    mv=[(a,b) for a,b in asc if not P.get(a) and not fits(d,a,b)]
    for a,b in mv:
        if (a+B+0x8000)>>16==(pos+B+0x8000)>>16: code(a,b)
    seen=set()
    for a,v in rows('translation/cmd.tsv'):
        b=parse(v);assert len(b)<56,(hex(a),len(b))
        seen.add(a)
        if A0<=a<A1: point(a,b)
        else: inplace(out,d,a,b)
    # 번역 대상이 아닌 같은 영역의 문자열(기호만 있는 줄)도 다시 넣는다
    a=A0
    while a<A1:
        if d[a]==0: a+=1;continue
        e=d.index(b'\0',a)
        for k in range(a,e):   # 문자열 중간을 가리키는 포인터는 없어야 한다
            if k!=a: assert k not in P,hex(k)
        if a not in seen: point(a,d[a:e])
        a=e
    for a,b in mv:
        if (a+B+0x8000)>>16==(pos+B+0x8000)>>16: code(a,b)
    for a,b in asc:
        assert len(b)<56
        if (a,b) in mv: continue
        if P.get(a) and not fits(d,a,b): point(a,b)
        else: inplace(out,d,a,b)
    assert not LONG,LONG
    pos=(pos+15)&~15
    for make in cave:   # 추가 코드(주소를 받아 (바이트, 이름표)를 돌려주는 함수)
        code,lab=make(pos+B);out[pos:pos+len(code)]=code;yield lab;pos=(pos+len(code)+15)&~15
    assert pos<=end;print('커맨드 영역 여유',end-pos)
def hi_ok(d,o,r,h):
    for k in range(o-4,o-200,-4):
        w=struct.unpack_from('<I',d,k)[0]
        if w>>26==15 and w>>16&31==r: return w&0xffff==h
    return False
def cap(d,a):
    e=d.index(b'\0',a);c=e
    while (c+1)%8 and d[c+1]==0: c+=1
    return c-a
def fits(d,a,b): return len(b)<=cap(d,a)
def inplace(out,d,a,b):
    c=cap(d,a)
    if len(b)>c: LONG.append(f'{a:x} {len(b)}>{c}');return
    out[a:a+c+1]=b+bytes(c+1-len(b))
