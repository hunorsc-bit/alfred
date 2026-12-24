import sys,numpy as np,cv2,subprocess
W,H,ki,fps,exp,bloom=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3],float(sys.argv[4]),float(sys.argv[5]),float(sys.argv[6])
n=W*H*3*4; k=[]; rng=np.random.default_rng(1); zaj=rng.normal(0,.006,(H,W,1)).astype(np.float32)
while True:
    b=sys.stdin.buffer.read(n)
    if len(b)<n: break
    a=np.frombuffer(b,np.float32).reshape(H,W,3)*exp
    f=np.minimum(a,12); g=cv2.resize(f,(W//4,H//4),interpolation=cv2.INTER_AREA); s=sum(cv2.GaussianBlur(g,(0,0),q*W/1600)*w for q,w in ((2.5,.5),(9,.3),(32,.2)))
    a=a+cv2.resize(s,(W,H),interpolation=cv2.INTER_LINEAR)*bloom
    a=np.clip(a*(2.51*a+.03)/(a*(2.43*a+.59)+.14),0,1)**(1/2.2)+zaj
    k.append((np.clip(a,0,1)*255).astype(np.uint8))
from PIL import Image
ims=[Image.fromarray(x) for x in k]; ims[0].save(ki+'.png')
ims[0].save(ki+'-allo.webp',quality=86,method=4)
if len(ims)>1: ims[0].save(ki+'.webp',save_all=True,append_images=ims[1:],duration=int(1000/fps),loop=0,quality=72,method=3)
