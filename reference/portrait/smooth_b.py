"""Reduce pulling across the chin-hair occlusion. Keep both endpoints unchanged."""
from pathlib import Path
import numpy as np,cv2
file=Path('app/assets/elev.bin')
read=lambda path:np.fromfile(path,'<f2').astype('f').reshape(2,8,2,5,192,96,4)
A=read('coarse_b.bin')
B=read(file)
yy,xx=(np.indices((192,96))+.5)*627/96
for h in range(2):
 for i in range(1,7):
  for s in range(2):
   q=B[h,i,s,4]
   origin=A[h,i,s,4]
   mask=np.interp(yy,[0,130,190,305,372,410,680,870],[.5,.62,.52,.4,.4,.95,.94,.94])
   for j in (0,2):
    u=q[:,:,j:j+2]
    ref=origin[:,:,j:j+2]
    fix=u-ref
    fix=cv2.GaussianBlur(fix,(5,5),.9)
    fix*=np.minimum(1,14/(.001+np.linalg.norm(fix,axis=2,keepdims=True)))
    u[:]=ref+fix*mask[:,:,None]
    # Dampen tight bends in areas where the jaw overlaps the neck.
    g=np.interp(yy,[0,185,239,310,352,410],[0,.04,.3,.72,.39,.02])
    u+=(cv2.GaussianBlur(u,(7,7),1.34)-u)*g[:,:,None]
B.astype('<f2').tofile(file)
