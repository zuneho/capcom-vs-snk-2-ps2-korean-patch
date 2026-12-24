"""검증용 PCSX2(work/emu 휴대용 사본). 화면 밖 비활성 창에서 실행해 사용자의 조작을 방해하지 않는다.
키는 우리 프로세스 창에만 PostMessage, 상태저장은 PINE. ○=L ✕=K △=I □=J START=Return"""
import subprocess,sys,os,time,glob,zipfile,struct,ctypes,socket
import ctypes.wintypes as W
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EMU=os.path.join(ROOT,'work',os.environ.get('CVS_EMU','emu'));EXE=os.path.join(EMU,'pcsx2-cvs2.exe');PIDF=os.path.join(EMU,'emu.pid');PORT=int(os.environ.get('CVS_PORT','28477'))
u=ctypes.windll.user32;g=ctypes.windll.gdi32
u.PostMessageW.argtypes=[W.HWND,W.UINT,W.WPARAM,W.LPARAM]
for f in (u.GetWindowThreadProcessId,u.IsWindowVisible,u.ShowWindow,u.PrintWindow,u.GetDC,u.EnumChildWindows,u.GetClientRect):f.argtypes=None
VK={'o':0x4C,'x':0x4B,'tri':0x49,'sq':0x4A,'start':0x0D,'sel':8,'up':0x26,'down':0x28,'left':0x25,'right':0x27,'l1':0x51,'r1':0x45,'l2':0x31,'r2':0x33,'2start':0x50,'2o':0x4E,'2x':0x42,'2sq':0x4D,'2up':0x46,'2down':0x56,'2left':0x47,'2right':0x48,'turbo':0x09,'f4':0x73,'f8':0x77}
def pid(): return int(open(PIDF).read())
def wins(p,vis=True):
    hs=[]
    @ctypes.WINFUNCTYPE(ctypes.c_bool,ctypes.c_void_p,ctypes.c_void_p)
    def cb(h,l):
        pp=ctypes.c_ulong();u.GetWindowThreadProcessId(ctypes.c_void_p(h),ctypes.byref(pp))
        if pp.value==p and (not vis or u.IsWindowVisible(ctypes.c_void_p(h))): hs.append(h)
        return True
    u.EnumWindows(cb,0);return hs
def hide(p):
    for _ in range(100):
        hs=wins(p)
        if hs:
            time.sleep(.6)
            for h in wins(p):
                u.ShowWindow(ctypes.c_void_p(h),4);u.SetWindowPos(ctypes.c_void_p(h),None,-4000,-4000,0,0,0x15)
            return
        time.sleep(.1)
def launch(iso,state=None):
    if os.path.exists(PIDF): stop()
    si=subprocess.STARTUPINFO();si.dwFlags=1;si.wShowWindow=7
    a=[EXE,'-batch','-nogui','-fastboot']+(['-statefile',os.path.abspath(state)] if state else [])
    p=subprocess.Popen(a+['--',os.path.abspath(iso)],cwd=EMU,startupinfo=si,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    open(PIDF,'w').write(str(p.pid));hide(p.pid);print('pid',p.pid)
def stop():
    if os.path.exists(PIDF):
        subprocess.run(['taskkill','/F','/PID',str(pid())],capture_output=True);os.remove(PIDF)
def targets():
    out=[]
    for h in wins(pid()):
        out.append(h)
        @ctypes.WINFUNCTYPE(ctypes.c_bool,ctypes.c_void_p,ctypes.c_void_p)
        def cb(c,l): out.append(c);return True
        u.EnumChildWindows(ctypes.c_void_p(h),cb,0)
    return out
def key(k,hold=.1,gap=.35):
    vk=VK[k];sc=u.MapVirtualKeyW(vk,0)
    if vk in(0x25,0x26,0x27,0x28): sc|=0x100
    T=targets()
    for t in T:u.PostMessageW(t,0x100,vk,1|sc<<16)
    time.sleep(hold)
    for t in T:u.PostMessageW(t,0x101,vk,1|sc<<16|3<<30)
    time.sleep(gap)
def keys(seq):
    for k in seq.split():
        if k[0]=='w' and k[1:].replace('.','').isdigit(): time.sleep(float(k[1:]));continue
        n=1
        if '*' in k: k,n=k.split('*')
        for _ in range(int(n)): key(k)
def pine(pl):
    s=socket.create_connection(('127.0.0.1',PORT),timeout=20);s.sendall(struct.pack('<I',len(pl)+4)+pl)
    def rv(n):
        b=b''
        while len(b)<n:
            c=s.recv(n-len(b))
            if not c: raise EOFError
            b+=c
        return b
    n=struct.unpack('<I',rv(4))[0];b=rv(n-4);s.close();return b
def r32(a): return struct.unpack_from('<I',pine(struct.pack('<BI',2,a)),1)[0]
def w32(a,v): pine(struct.pack('<BII',6,a,v))
def w8(a,v): pine(struct.pack('<BIB',4,a,v))
def member(p,name):
    import zstandard
    with zipfile.ZipFile(p) as z:
        i=z.getinfo(name)
        with open(p,'rb') as f:
            f.seek(i.header_offset);h=f.read(30);n,e=struct.unpack_from('<HH',h,26);f.seek(n+e,1);raw=f.read(i.compress_size)
        if i.compress_type==93: return zstandard.ZstdDecompressor().decompress(raw,max_output_size=i.file_size)
        return z.read(name)
def latest():
    ps=glob.glob(os.path.join(EMU,'sstates','*.p2s'));return max(ps,key=os.path.getmtime) if ps else None
def save(slot):
    o=latest();t=os.path.getmtime(o) if o else 0
    pine(struct.pack('<BB',9,slot))
    for _ in range(150):
        p=latest()
        if p and os.path.getmtime(p)>t: time.sleep(.7);return p
        time.sleep(.1)
    raise TimeoutError('state')
def shot(path):
    """F8 화면 저장 기능 사용(상태저장보다 빠르고 카드 기록 중에도 됨)"""
    import shutil
    S=os.path.join(EMU,'snaps')
    for t in range(3):
        o=set(os.listdir(S));key('f8',.06,0)
        for _ in range(40):
            n=set(os.listdir(S))-o
            if n:
                q=os.path.join(S,n.pop());z=-1
                while z!=os.path.getsize(q) or z==0: z=os.path.getsize(q);time.sleep(.08)
                for _ in range(40):
                    try: shutil.copyfile(q,path);os.remove(q);return
                    except PermissionError: time.sleep(.06)
            time.sleep(.05)
    raise TimeoutError('shot')
def shot_win(path):
    from PIL import Image
    h=max(wins(pid()),key=lambda h:area(h));r=W.RECT();u.GetClientRect(ctypes.c_void_p(h),ctypes.byref(r));w,hh=r.right,r.bottom
    g.CreateCompatibleDC.restype=g.CreateCompatibleBitmap.restype=u.GetDC.restype=ctypes.c_void_p
    dc=ctypes.c_void_p(u.GetDC(ctypes.c_void_p(h)));m=ctypes.c_void_p(g.CreateCompatibleDC(dc));b=ctypes.c_void_p(g.CreateCompatibleBitmap(dc,w,hh));g.SelectObject(m,b)
    u.PrintWindow(ctypes.c_void_p(h),m,3)
    bi=struct.pack('<IiiHHIIiiII',40,w,-hh,1,32,0,0,0,0,0,0);buf=ctypes.create_string_buffer(w*hh*4);g.GetDIBits(m,b,0,hh,buf,bi,0)
    Image.frombuffer('RGBA',(w,hh),buf,'raw','BGRA',0,1).convert('RGB').save(path)
    g.DeleteObject(b);g.DeleteDC(m);u.ReleaseDC(ctypes.c_void_p(h),dc)
def area(h):
    r=W.RECT();u.GetClientRect(ctypes.c_void_p(h),ctypes.byref(r));return r.right*r.bottom
def sheet(paths,out,cols=4):
    from PIL import Image
    I=[Image.open(p).convert('RGB') for p in paths];w,h=I[0].size;S=Image.new('RGB',(w*cols,h*((len(I)+cols-1)//cols)))
    for n,i in enumerate(I): S.paste(i.resize((w,h)),(n%cols*w,n//cols*h))
    if len(I)>6: S=S.resize((S.width*2//3,S.height*2//3))
    S.save(out)
if __name__=='__main__':
    c=sys.argv[1]
    if c=='launch': launch(sys.argv[2],sys.argv[3] if len(sys.argv)>3 else None)
    elif c=='stop': stop()
    elif c=='keys': keys(' '.join(sys.argv[2:]))
    elif c=='shot': shot(sys.argv[2])
    elif c=='save': print(save(int(sys.argv[2])))
    elif c=='run':  # run out.png "keys" "keys" ... 각 단계 뒤 화면을 모아 저장
        P=[]
        for n,k in enumerate(sys.argv[3:]):
            keys(k);p=f'{sys.argv[2]}.{n}.png';shot(p);P.append(p)
        sheet(P,sys.argv[2]);[os.remove(p) for p in P]
