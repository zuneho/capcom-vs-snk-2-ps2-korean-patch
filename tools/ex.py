import struct,os
B='work/orig/'
os.makedirs(B,exist_ok=True)
import glob
f=open('Capcom vs. SNK 2 - Millionaire Fighting 2001 (Japan).iso','rb')
def get(l,n): f.seek(l*2048);return f.read(n)
open(B+'SLPM_650.47','wb').write(get(307,4882588))
print(get(2692,80)); print(get(3528,44))
for n,l,s in [('AFS03',3529,931840),('AFS00',63769,93315072),('AFS01',50781,26599424),('AFS02',3984,95840256)]:
    d=get(l,s);open(B+n+'.AFS','wb').write(d)
    c=struct.unpack_from('<I',d,4)[0];e=[struct.unpack_from('<II',d,8+8*i) for i in range(c+1)]
    print(n,d[:4],c,'toc',e[-1])
    o,z=e[-1]
    nm=[]
    if o and o+z<=len(d) and z>=c*48:
        nm=[d[o+48*i:o+48*i+32].split(b'\0')[0].decode('latin1') for i in range(c)]
    for i in range(c): 
        if i<400: print(i,nm[i] if nm else '',e[i][0],e[i][1],d[e[i][0]:e[i][0]+12].hex())
