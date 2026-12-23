"""필요한 만큼만 있는 MIPS 조립기. L('이름')으로 표시하고 b류는 이름으로 분기한다."""
import struct
R={n:i for i,n in enumerate('zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra'.split())}
I={'addiu':9,'lui':15,'ori':13,'andi':12,'lw':35,'sw':43,'lb':32,'lbu':36,'lh':33,'lhu':37,'sb':40,'sh':41,'ld':55,'sd':63,'lwc1':49,'swc1':57,'slti':10,'sltiu':11,'beq':4,'bne':5}
S={'addu':33,'subu':35,'or':37,'and':36,'slt':42,'sltu':43,'sll':0,'srl':2,'sra':3,'jr':8,'jalr':9}
F={'add.s':(16,0),'sub.s':(16,1),'mul.s':(16,2),'mov.s':(16,6),'cvt.s.w':(20,32),'cvt.w.s':(16,36)}
def f(x): return int(x[1:])
def asm(src,base):
    """src: 명령 문자열 목록"""
    ops=[];lab={}
    for l in src.splitlines():
        l=l.split('#')[0].strip()
        if not l: continue
        if l[-1]==':': lab[l[:-1]]=base+4*len(ops);continue
        ops.append(l)
    def val(x): return lab[x] if x in lab else int(x,0)
    out=[]
    for i,l in enumerate(ops):
        pc=base+4*i;m,*a=l.replace(',',' ').split(None);
        if m=='nop': w=0
        elif m=='.word': w=val(a[0])
        elif m in('j','jal'): w=(2 if m=='j' else 3)<<26|(val(a[0])>>2&0x3ffffff)
        elif m in('beq','bne'): w=I[m]<<26|R[a[0]]<<21|R[a[1]]<<16|((val(a[2])-pc-4)>>2&0xffff)
        elif m=='b': w=0x10000000|((val(a[0])-pc-4)>>2&0xffff)
        elif m=='move': w=R[a[1]]<<21|R[a[0]]<<11|45
        elif m in('hi','lo'):   # hi t0 표 / lo t0 t0 표
            if m=='hi': w=15<<26|R[a[0]]<<16|((val(a[1])+0x8000)>>16&0xffff)
            else: w=9<<26|R[a[1]]<<21|R[a[0]]<<16|(val(a[2])&0xffff)
        elif m in('lwlo','swlo','lblo','lhlo'): w=I[m[:2]]<<26|R[a[1]]<<21|R[a[0]]<<16|(val(a[2])&0xffff)
        elif m in I and '(' in l:
            o,r=a[1][:-1].split('(');rt=f(a[0]) if a[0][0]=='f' and a[0]!='fp' else R[a[0]];w=I[m]<<26|R[r]<<21|rt<<16|(int(o,0)&0xffff)
        elif m=='lui': w=15<<26|R[a[0]]<<16|val(a[1])&0xffff
        elif m in I: w=I[m]<<26|R[a[1]]<<21|R[a[0]]<<16|(val(a[2])&0xffff)
        elif m in('sll','srl','sra'): w=R[a[1]]<<16|R[a[0]]<<11|val(a[2])<<6|S[m]
        elif m=='jr': w=R[a[0]]<<21|8
        elif m in S: w=R[a[1]]<<21|R[a[2]]<<16|R[a[0]]<<11|S[m]
        elif m=='mtc1': w=17<<26|4<<21|R[a[0]]<<16|f(a[1])<<11
        elif m=='mfc1': w=17<<26|R[a[0]]<<16|f(a[1])<<11
        elif m in F:
            t,c=F[m]
            if len(a)==3: w=17<<26|t<<21|f(a[2])<<16|f(a[1])<<11|f(a[0])<<6|c
            else: w=17<<26|t<<21|f(a[1])<<11|f(a[0])<<6|c
        else: raise ValueError(l)
        out.append(w&0xffffffff)
    return struct.pack(f'<{len(out)}I',*out),lab
