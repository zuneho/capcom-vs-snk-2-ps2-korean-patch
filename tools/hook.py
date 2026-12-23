"""전각 삽입 글자에 글자색과 검은 테두리를 적용하는 코드. 원래 영문만 쓰던 화면(대전 결과 등)은 전각 글꼴 텍스처가 없어
그대로 찍으면 게임이 멈추므로, 준비 표시(-0x5688(gp))가 꺼져 있으면 nfInit(1)을 먼저 부른다"""
import struct
from asm import asm
B=0xFFF80
def outline(base):
    return asm("""
start:
 addiu sp sp -64
 sd ra 0(sp)
 sd s0 8(sp)
 sw a0 16(sp)
 swc1 f12 20(sp)
 swc1 f13 24(sp)
 swc1 f14 28(sp)
 lb t0 -0x5688(gp)
 bne t0 zero ready
 nop
 jal 0x19a9f0
 addiu a0 zero 1
ready:
 hi s0 tbl
 lo s0 s0 tbl
loop:
 lb t0 0(s0)
 lb t1 1(s0)
 lb t2 2(s0)
 mtc1 t0 f0
 mtc1 t1 f1
 cvt.s.w f0 f0
 cvt.s.w f1 f1
 lwc1 f12 20(sp)
 lwc1 f13 24(sp)
 lwc1 f14 28(sp)
 add.s f12 f12 f0
 add.s f13 f13 f1
 beq t2 zero black
 move v0 zero
 lb v0 0(s1)
 sll v0 v0 2
 lui v1 0x38
 addu v1 v1 v0
 lw v0 0x4810(v1)
 sll v0 v0 8
 srl v0 v0 8
black:
 hi v1 color
 swlo v0 v1 color
 jal 0x19b1e0
 lw a0 16(sp)
 lb t2 2(s0)
 beq t2 zero loop
 addiu s0 s0 4
 hi v1 color
 lui v0 0xff
 ori v0 v0 0xffff
 swlo v0 v1 color
 ld s0 8(sp)
 ld ra 0(sp)
 jr ra
 addiu sp sp 64
tbl:
 .word 0x000000ff
 .word 0x00000001
 .word 0x0000ff00
 .word 0x00000100
 .word 0x00010000
color:
 .word 0x00ffffff
""",base)
def install(out,at,lab):
    w=lambda a,s: out.__setitem__(slice(a-B,a-B+len(asm(s,a)[0])),asm(s,a)[0])
    w(0x14011c,f"jal {lab['start']}")
    w(0x13ce90,f"hi v0 {lab['color']}\nlwlo v0 v0 {lab['color']}")

TITLE='캡콤 대 SNK 2  밀리어네어 파이팅 2001'
def title(base):
    """타이틀 화면: 저작권 표시를 부른 뒤 로고 아래에 한글 제목 한 줄을 자막처럼 출력"""
    import strings_ko
    t=strings_ko.parse(TITLE)+b'\0';t+=bytes(-len(t)%4);x=(640-14*len(TITLE))//2
    return asm(f"""
title:
 addiu sp sp -16
 sd ra 0(sp)
 jal 0x2d6fc0
 nop
 addiu a0 zero {x}
 addiu a1 zero 378
 addiu a2 zero 8
 hi a3 text
 jal 0x2d8360
 lo a3 a3 text
 ld ra 0(sp)
 jr ra
 addiu sp sp 16
text:
"""+''.join(f' .word {w}\n' for w in struct.unpack(f'<{len(t)//4}I',t)),base)
def install_title(out,lab):
    for a in(0x2d6e48,0x2d6f20,0x36c10c):
        assert out[a-B:a-B+4]==asm('jal 0x2d6fc0',a)[0];out[a-B:a-B+4]=asm(f"jal {lab['title']}",a)[0]

NAMES="""류 켄 춘리 가일 장기에프 달심 혼다 블랑카 발로그 사가트 베가 사쿠라 캐미 고우키 모리건 류 쿄 이오리 테리 료 마이 김갑환 기스 야마자키 라이덴
루갈 바이스 베니마루 유리 킹 나코루루 이오리 바이슨 단 죠 이글 마키 쿄스케 아테나 장거한 토도 록 히비키 하오마루 윤 신고우키 갓루갈 로렌토""".split()
def names(base):
    """대전 체력 게이지 아래 캐릭터 이름. 전각 글꼴이 올라와 있지 않으면(표시 0) 원래 영문을 쓴다"""
    import codec
    t=b''
    assert len(NAMES)==48
    for n in NAMES:
        e=b'\xff'+codec.enc(n)+b'\xff\0';assert len(e)<=15;t+=e+bytes(15-len(e))+bytes([round((20*len(n)+4)/14+.49)])
    return asm("""
name:
 lb t0 -0x5688(gp)
 beq t0 zero orig
 hi t1 0x39ed30
 lo t1 t1 0x39ed30
 subu t1 a0 t1
 sltiu t2 t1 384
 beq t2 zero orig
 addu t1 t1 t1
 hi t2 tbl
 lo t2 t2 tbl
 addu t1 t1 t2
 lw t0 0(t1)
 sw t0 0(a1)
 lw t0 4(t1)
 sw t0 4(a1)
 lw t0 8(t1)
 sw t0 8(a1)
 lw t0 12(t1)
 sw t0 12(a1)
 sb zero 15(a1)
 jr ra
 lb v0 15(t1)
orig:
 j 0x342550
 nop
tbl:
"""+''.join(f' .word {w}\n' for w in struct.unpack(f'<{len(t)//4}I',t)),base)
def install_names(out,lab):
    for a in(0x179a04,0x179aa8):
        assert out[a-B:a-B+4]==asm('jal 0x342550',a)[0];out[a-B:a-B+4]=asm(f"jal {lab['name']}",a)[0]
def gpresult(out):
    """GP RESULT → GP 결과: 글자 모형 번호표와 위치표를 바꾼다(남는 네 자리는 화면 밖)"""
    assert struct.unpack_from('<8i',out,0x38e110-B)==(126,135,137,124,138,140,131,139)
    struct.pack_into('<8i',out,0x38e110-B,126,135,150,149,124,124,124,124)
    struct.pack_into('<8f',out,0x38e070-B,-3.65,-2.25,-.3,1.25,500,500,500,500)

# 일시정지·트레이닝 창은 글자 수×14로 자리를 잡는다 → 한글(20칸)·전환 부호(0칸)를 셈한 길이를 돌려준다
WIDE=(0x2dc7cc,0x2dd484,0x2dd6b4,0x2dd724,0x2ddc6c,0x2de710,0x2de838,0x2ded50,0x2dee68,0x2df278,0x2df37c)
def width(base):
    return asm("""
width:
 addiu t0 zero 7
 move t1 zero
wloop:
 lbu t2 0(a0)
 beq t2 zero wend
 addiu a0 a0 1
 addiu t3 zero 255
 bne t2 t3 wchar
 nop
 sltiu t1 t1 1
 beq zero zero wloop
 nop
wchar:
 bne t1 zero wide
 nop
 addiu t0 t0 14
 beq zero zero wloop
 nop
wide:
 sltiu t3 t2 128
 bne t3 zero wloop
 addiu t0 t0 10
 addiu a0 a0 1
 addiu t0 t0 10
 beq zero zero wloop
 nop
wend:
 move v0 zero
wdiv:
 sltiu t3 t0 14
 bne t3 zero wret
 addiu t0 t0 -14
 beq zero zero wdiv
 addiu v0 v0 1
wret:
 jr ra
 nop
""",base)
def install_width(out,lab):
    for a in WIDE:
        assert out[a-B:a-B+4]==asm('jal 0x11b178',a)[0],hex(a);out[a-B:a-B+4]=asm(f"jal {lab['width']}",a)[0]
def trainlines(out):
    """트레이닝 공격 데이터 줄 간격 16 → 20(한글 높이), 녹화 표시는 그 아래로"""
    for a,o,n in((0x3452b8,0x60,92),(0x3452e0,0x70,112),(0x345308,0x80,132),(0x345330,0x90,152),(0x34536c,0xa0,172),(0x345408,0xb0,196),(0x345444,0xb0,196)):
        assert out[a-B:a-B+4]==struct.pack('<I',0x24050000|o),hex(a);out[a-B:a-B+2]=struct.pack('<H',n)
