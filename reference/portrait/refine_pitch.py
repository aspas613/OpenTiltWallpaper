"""Estimate correspondence residuals between the pitch sheets and the original yaw track."""
from scipy.ndimage import map_coordinates,gaussian_filter
from pathlib import Path
import numpy as np,cv2
cv2.setNumThreads(4)
path=Path("app/assets")
views=np.stack([cv2.imread(str(path/(n+".png")),cv2.IMREAD_GRAYSCALE) for n in ('pair','mid','wide','pitch','high','low')]).reshape(6,1254,2,627).transpose(0,2,1,3).reshape(12,1254,627)
H=np.fromfile(path/'match.bin','<f2').astype('f').reshape(5,6,288,144,4)
V=np.fromfile(path/'elev.bin','<f2').astype('f').reshape(4,4,2,5,192,96,4)
angles=[-1,-.48,0,.38,.65,1]
ids=[4,0,2,1,3,5]
grid=np.indices((1254,627),dtype='f')
coarse=np.indices((192,96),dtype='f')
s=627/96
def sample(src,yx):
 return map_coordinates(src,yx,order=1,mode="nearest")
def flow(a,b):
 f=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
 f.setFinestScale(0)
 f.setPatchSize(11)
 f.setPatchStride(3)
 f.setUseMeanNormalization(False)
 f.setVariationalRefinementIterations(7)
 uv=f.calc(a,b,None)
 return np.stack([sample(gaussian_filter(q,2.4),(coarse+.5)*s-.5) for q in uv.transpose(2,0,1)])
def lift(u):
 return np.stack([sample(v,(grid+.5)/s-.5) for v in u.transpose(2,0,1)[::-1]])
def measure(x,pose,page):
 j=np.clip(np.searchsorted(angles,x)-1,0,4)
 t=(x-angles[j])/(angles[j+1]-angles[j])
 lo=min(int(5*t),4);r=5*t-lo
 track=H[j,lo]*(1-r)+H[j,lo+1]*r
 p=grid+lift(pose[:,:,:2])
 def neutral(which):
  v=track[:,:,2*which:2*which+2]
  u=p+np.stack([sample(c,(p+.5)*144/627-.5) for c in v.transpose(2,0,1)[::-1]])
  return sample(views[ids[j+which]],u)
 w=t*t*(3-2*t)
 a=cv2.addWeighted(neutral(0),1-w,neutral(1),w,0)
 b=sample(views[page],grid+lift(pose[:,:,2:]))
 ab=flow(a,b)
 ba=flow(b,a)
 delta=(ab-ba)*.5
 delta*=np.minimum(1,15/np.maximum(.1,np.linalg.norm(delta,axis=0)))
 delta/=1+(np.linalg.norm(ab+ba,axis=0)/11)**2
 return gaussian_filter(delta,[0,.59,.59])
for group in range(4):
 for knot,x in enumerate(np.linspace(group*.5-1,group*.5-.5,4)):
  if abs(abs(x)-.5)<.001: continue
  for sign in range(2):
   v=V[group,knot,sign]
   page=[8,6,6,9][group]+sign*[2,1,1,2][group]
   diff=measure(x,v[2],page)
   fac=1.-min(1.,abs(x-round(x))*2)**3
   for k in range(5):
    t=k/4
    # Both maps agree mid-transition. Do not change the neutral or painted endpoints.
    for start,amt in [(0,-t*fac),(2,1-t*fac)]:
     adj=diff*amt*.98
     if start==0 and k==4:continue
     if start==0:adj*=min(1.,(1-t)*3)
     for c in [0,1]:
      v[k,:,:,start+c]=sample(v[k,:,:,start+c],coarse+adj[::-1]/s)+adj[c]
  print(group,knot,flush=True)
V.astype('<f2').tofile(path/'elev.bin')
