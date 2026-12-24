import sys,numpy as np
from PIL import Image
W,H,ki,fps=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3],float(sys.argv[4]); n=W*H*16; k=[]
while True:
    b=sys.stdin.buffer.read(n)
    if len(b)<n: break
    a=np.frombuffer(b,np.float32).reshape(H,W,4); c=a[...,:3]*.95
    c=np.clip(c*(2.51*c+.03)/(c*(2.43*c+.59)+.14),0,1)**(1/2.2)
    a=np.nan_to_num(a); c=np.nan_to_num(c); k.append((np.dstack([c,np.clip(a[...,3],0,1)])*255+.5).astype(np.uint8))
ims=[Image.fromarray(x) for x in k]; ims[0].save(ki+'.png'); ims[0].save(ki+'-allo.webp',quality=88)
if len(ims)>1: ims[0].save(ki+'.webp',save_all=True,append_images=ims[1:],duration=int(1000/fps),loop=0,quality=74,method=3)
