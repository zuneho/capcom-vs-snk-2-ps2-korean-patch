"""GDI 데이터 트랙(2352바이트 섹터, LBA 45000)의 파일 읽기와 제자리 교체(Mode 1 EDC/ECC 재계산)."""
import struct
BASE = 45000

def files_of(path):
    """{이름: (LBA, 크기)}, read(lba, 섹터 수)"""
    f = open(path, "rb")
    def read(lba, n):
        out = bytearray()
        for i in range(n):
            f.seek((lba - BASE + i) * 2352 + 16); out += f.read(2048)
        return bytes(out)
    root = read(BASE + 16, 1)[156:190]; files = {}
    def walk(lba, size, prefix, depth=0):
        d = read(lba, (size + 2047) // 2048); o = 0
        while o < len(d):
            n = d[o]
            if n == 0: o = (o // 2048 + 1) * 2048; continue
            flags = d[o+25]; ext, length = (struct.unpack_from("<I", d, o + k)[0] for k in (2, 10))
            name = d[o+33:o+33+d[o+32]].decode("latin1"); o += n
            if name in ("\x00", "\x01"): continue
            name = name.split(";")[0]
            if flags & 2:
                if depth < 4: walk(ext, length, prefix + name + "/", depth + 1)
            else: files[prefix + name] = (ext, length)
    walk(*(struct.unpack_from("<I", root, k)[0] for k in (2, 10)), "")
    return files, read

# ── ECMA-130 Mode 1 오류 검출·정정
_EDC = []; _MUL = [0] * 256; _DIV = [0] * 256
for i in range(256):
    c = i
    for _ in range(8): c = (c >> 1) ^ (0xD8018001 if c & 1 else 0)
    _EDC.append(c)
    j = ((i << 1) ^ (0x11D if i & 0x80 else 0)) & 0xFF
    _MUL[i] = j; _DIV[i ^ j] = i

def _parity(data, majors, minors, step_major, step_minor):
    size = majors * minors; out = bytearray(2 * majors)
    for m in range(majors):
        k = (m >> 1) * step_major + (m & 1); a = b = 0
        for _ in range(minors):
            t = data[k]; k = (k + step_minor) % size
            a = _MUL[a ^ t]; b ^= t
        a = _DIV[_MUL[a] ^ b]
        out[m] = a; out[m + majors] = a ^ b
    return out

def fix_sector(sector):
    s = bytearray(sector); c = 0
    for x in s[:2064]: c = (c >> 8) ^ _EDC[(c ^ x) & 0xFF]
    s[2064:2068] = struct.pack("<I", c); s[2068:2076] = bytes(8)
    s[2076:2248] = _parity(s[12:2076], 86, 24, 2, 86)
    s[2248:2352] = _parity(s[12:2248], 52, 43, 86, 88)
    return bytes(s)

def replace(track, new_files):
    """new_files: {이름: 내용}. 원래 섹터 수 안에서만 바꾼다(디렉터리의 크기 값은 그대로)."""
    files, _ = files_of(track)
    with open(track, "r+b") as f:
        for name, new in new_files.items():
            lba, size = files[name]; n = (size + 2047) // 2048
            assert len(new) <= n * 2048, (name, len(new), size)
            new = new + bytes(max(0, size - len(new)))
            for i in range(n):
                pos = (lba - BASE + i) * 2352; chunk = new[i * 2048:(i + 1) * 2048]
                f.seek(pos); sec = bytearray(f.read(2352))
                if sec[16:16 + len(chunk)] == chunk: continue
                assert sec[15] == 1, (name, "Mode 1 섹터가 아님")
                sec[16:16 + len(chunk)] = chunk
                f.seek(pos); f.write(fix_sector(sec))
    files, read = files_of(track)
    for name, new in new_files.items():
        lba, size = files[name]
        assert read(lba, (size + 2047) // 2048)[:len(new)] == new, name
