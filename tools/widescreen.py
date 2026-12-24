"""PCSX2용 16:9 와이드 패치 생성: python -X utf8 tools/widescreen.py → widescreen/SLPM-65047_<CRC>.pnach
바탕은 nemesis2000의 일본 원본용 패치. 그 패치만 쓰면 배경 모형이 4:3 폭까지만 있는 스테이지에서 좌우에 빈틈이 보여
① 스테이지마다 빈틈이 없는 최대 시야를 표로 쓰고 ② 그리는 카메라만 ±139로 막는다(보이는 무대 범위가 원본과 같다)."""
import os,sys,struct;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from asm import asm
import build
B=0xFFF80;CODE=0xFFF00
# 스테이지 0~10의 배경 가로 시야 배율(실측 한계에서 조금 뺀 값, 완전 와이드는 4/3)
FOV=[4/3,4/3,1.085,1.26,1.19,1.135,1.07,1.135,1.145,1.105,4/3]
CAM=139
def main():
    with open(build.OUT,'rb') as f: f.seek(build.ELF*2048);elf=f.read(4882588)
    crc=0
    for w in struct.unpack(f'<{len(elf)//4}I',elf): crc^=w
    rd=lambda a: struct.unpack_from('<I',elf,a-B)[0]
    P=[]
    def put(a,data,note,orig=None):
        P.append('// '+note)
        for i,w in enumerate(struct.unpack(f'<{len(data)//4}I',data)):
            if orig: assert rd(a+4*i)==orig[i],(hex(a+4*i),hex(rd(a+4*i)))
            P.append(f'patch=1,EE,{a+4*i:08X},word,{w:08X}')
    w=lambda *x: struct.pack(f'<{len(x)}I',*x)
    put(0x143224,w(0x3C023FAA),'캐릭터 카메라: 가로 시야 4/3배',[0x3C023F80])
    put(0x125030,w(0xAC83003C,0x3C033F40,0x03E00008,0xAC830000),'캐릭터 그림: 가로 0.75배',[0x03E00008,0xAC83003C,0,0])
    put(0x12492C,w(0x3C023FE3),'화면 밖 잘라내기 범위를 16:9로',[0x3C033FAA])
    tbl=CODE+0x70
    c,l=asm(f"""
stage:
 lw t0 0x40(sp)      # 엔딩 연출(draw_dm20)이 부르면 원본 시야
 lui t1 0x18
 addiu t1 t1 -0x6e94
 bne t0 t1 def
 lui t1 0x3f80
 lb t0 -0x567c(gp)
 sltiu t1 t0 11
 beq t1 zero def
 lui t1 0x3faa
 sll t0 t0 2
 lui t1 {tbl+0x8000>>16}
 addu t1 t1 t0
 lwlo t1 t1 {tbl}
def:
 mtc1 t1 f15
 j 0x124770
 nop
cam:
 addu a2 a3 a2
 slti t0 a2 {CAM+1}
 bne t0 zero low
 slti t0 a2 -{CAM}
 jr ra
 addiu a2 zero {CAM}
low:
 beq t0 zero done
 nop
 addiu a2 zero -{CAM}
done:
 jr ra
 nop
""",CODE)
    assert len(c)==0x6C,len(c)
    put(CODE,c,'추가 코드: 스테이지별 배경 시야, 카메라 제한')
    put(tbl,struct.pack('<11f',*FOV),'스테이지별 배경 가로 시야 배율')
    put(0x142FC8,asm(f"jal {l['stage']}",0x142FC8)[0],'배경 카메라',[0x0C0491DC])
    put(0x145F78,asm(f"jal {l['cam']}",0x145F78)[0],'카메라 가로 이동',[0x00E63021])
    os.makedirs('widescreen',exist_ok=True)
    o=f'widescreen/SLPM-65047_{crc:08X}.pnach'
    open(o,'w',encoding='utf8',newline='\n').write(f"""gametitle=Capcom vs. SNK 2 - Millionaire Fighting 2001 (Japan) [Korean] (SLPM-65047)

[Widescreen 16:9]
gsaspectratio=16:9
author=nemesis2000 (한글판 이식, 배경 빈틈 보정: snake759494)
description=대전 화면을 16:9로 넓힙니다. 한글판 전용(CRC {crc:08X}).
"""+'\n'.join(P)+'\n')
    print(o)
if __name__=='__main__': main()
