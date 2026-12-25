"""draw.py 가 쓰는 cv2 함수 두 가지만 대신한다(OpenCV 미설치)."""
import numpy as np
MORPH_ELLIPSE = 2
def connectedComponents(a, connectivity=8):
    h, w = a.shape; lab = np.zeros((h, w), np.int32); n = 1
    for y, x in zip(*np.nonzero(a)):
        if lab[y, x]: continue
        lab[y, x] = n; st = [(y, x)]
        while st:
            cy, cx = st.pop()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    q, p = cy+dy, cx+dx
                    if 0 <= q < h and 0 <= p < w and a[q, p] and not lab[q, p]: lab[q, p] = n; st.append((q, p))
        n += 1
    return n, lab
def getStructuringElement(kind, size):
    w, h = size; y, x = np.mgrid[0:h, 0:w]; ry, rx = (h-1)/2 or .5, (w-1)/2 or .5
    return (((x-(w-1)/2)/rx)**2 + ((y-(h-1)/2)/ry)**2 <= 1.0001).astype(np.uint8)
def dilate(a, k):
    ky, kx = np.nonzero(k); cy, cx = k.shape[0]//2, k.shape[1]//2
    out = np.zeros_like(a); H, W = a.shape
    for y, x in zip(ky-cy, kx-cx):
        s = a[max(0, -y):H-max(0, y), max(0, -x):W-max(0, x)]
        t = out[max(0, y):H-max(0, -y), max(0, x):W-max(0, -x)]
        np.maximum(t, s, out=t)
    return out
