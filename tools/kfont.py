import numpy as np
from PIL import Image,ImageDraw,ImageFont
from codec import HAN,KU0
# (AFS02 번호, 행바이트, 높이, 글꼴, 크기, y보정)
GAIN=1.35  # 가는 획이 흐려지지 않게 농도를 올린다
SPEC=[(3,5,20,'NanumSquareNeo-cBd.ttf',19),(4,5,22,'NanumSquareNeo-cBd.ttf',19),(5,6,26,'NanumSquareNeo-cBd.ttf',23)]
def patch(F,verbose=False):
    for n,rb,h,fn,sz in SPEC:
        a=np.frombuffer(F[n],'u1').copy();w=rb*4;f=ImageFont.truetype(fn,sz)
        # 기준: '가'류 글자의 세로 중심을 원본 한자 중심에 맞춘다
        g=a[(15*94)*rb*h:(17*94)*rb*h].reshape(-1,h,rb)
        ys=np.nonzero(g.any(axis=(0,2)))[0];cy=(ys[0]+ys[-1])/2
        bb=f.getbbox('뷁',anchor='ls');asc=(bb[1]+bb[3])/2
        base=round(cy-asc+.5)
        for i,c in enumerate(HAN):
            im=Image.new('L',(w,h));d=ImageDraw.Draw(im)
            d.text((w/2-f.getlength(c)/2,base),c,font=f,fill=255,anchor='ls')
            q=np.asarray(im).astype(int);q=np.clip((q*GAIN*3/255+.5).astype(int),0,3).reshape(h,rb,4)
            o=((KU0-1)*94+i)*rb*h
            a[o:o+rb*h]=(q[:,:,0]<<6|q[:,:,1]<<4|q[:,:,2]<<2|q[:,:,3]).astype('u1').ravel()
        if verbose: print(n,ys[0],ys[-1],base)
        F[n]=a.tobytes()
