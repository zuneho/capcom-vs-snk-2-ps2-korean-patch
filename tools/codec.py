"""한글 <-> 게임 코드. KS X 1001 한글 2350자를 JIS 제2수준 한자 48~72구에 배치(제1수준 한자·가나는 그대로)."""
HAN=[bytes([0xb0+r,0xa1+c]).decode('euc-kr') for r in range(25) for c in range(94)]
IDX={c:i for i,c in enumerate(HAN)}
KU0=48
def kuten2sjis(k,t):
    s1=(k-1)//2+(0x81 if k<=62 else 0xc1)
    if k&1: s2=t+0x3f+(1 if t>=64 else 0)
    else: s2=t+0x9e
    return bytes([s1,s2])
SUB={'…':'‥','·':'・','—':'―','–':'―','“':'“','”':'”'}
def enc(s):
    o=b''
    for c in s:
        c=SUB.get(c,c)
        if c in IDX: i=IDX[c];o+=kuten2sjis(KU0+i//94,i%94+1)
        else: o+=c.encode('cp932')
    return o
def width(s): return sum(.5 if ord(c)<128 else 1 for c in s)
