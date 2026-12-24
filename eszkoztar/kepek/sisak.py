# A sisak két rétege: a tárgy és a LED-ek visszfénye (az utóbbit az állapot színe tölti ki a felületen)
import sys,subprocess,numpy as np
from PIL import Image
W,H,SS,sc,cy,ki=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3],sys.argv[4],sys.argv[5],sys.argv[6]
d=np.frombuffer(subprocess.run(['./sisak',str(W),str(H),SS,sc,cy],capture_output=True).stdout,np.float32).reshape(H,W,7)
def ton(c): c=np.nan_to_num(c)*1.25; return np.clip(c*(2.51*c+.03)/(c*(2.43*c+.59)+.14),0,1)**(1/2.2)
a=np.clip(d[...,3:4],0,1); rgb=ton(d[...,:3]/np.maximum(a,1e-3))
Image.fromarray((np.dstack([rgb,a])*255+.5).astype(np.uint8)).save(ki+'.png')
e=np.clip(d[...,4],0,None); e=ton(e*.42)
Image.fromarray((np.dstack([np.ones_like(rgb),e[...,None]])*255+.5).astype(np.uint8)).save(ki+'-feny.png')
