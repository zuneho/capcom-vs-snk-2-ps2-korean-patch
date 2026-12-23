import struct
def load(p):
    d=open(p,'rb').read();c=struct.unpack_from('<I',d,4)[0]
    e=[struct.unpack_from('<II',d,8+8*i) for i in range(c)]
    return [d[o:o+s] for o,s in e],e
