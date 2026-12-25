"""Measure residual correspondence on aligned grayscale grids. Only writes UV coordinates."""
from scipy.ndimage import map_coordinates,gaussian_filter
import numpy as np, cv2
from pathlib import Path
cv2.setNumThreads(3)
path=Path("app/assets")
imgs=np.stack([cv2.imread(str(path/(n+".png")),cv2.IMREAD_GRAYSCALE) for n in ('pair','mid','wide')]).reshape(3,1254,2,627).transpose(0,2,1,3).reshape(6,1254,627)[[4,0,2,1,3,5]]
fn=path/"match.bin"
maps=np.fromfile(fn,'<f2').astype('f').reshape(5,6,288,144,4)
grid=np.indices((1254,627),dtype='f')
s=627/144.
coarse=np.indices((288,144),dtype='f')
def sample(src,yx):
 return map_coordinates(src,yx,order=1,mode="nearest")
def detect(img,offset):
 coords=grid+np.stack([sample(c,(grid+.5)/s-.5) for c in offset.transpose(2,0,1)[::-1]])
 return sample(img,coords)
def flow(a,b):
 f=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
 f.setFinestScale(0)
 f.setPatchSize(10)
 f.setPatchStride(3)
 f.setUseMeanNormalization(False)
 f.setVariationalRefinementIterations(6)
 uv=f.calc(a,b,None)
 return np.stack([sample(gaussian_filter(q,2.),(coarse+.5)*s-.5) for q in uv.transpose(2,0,1)])
# Bidirectional flow refines small contour discrepancies. Cap the adjustment for occlusions.
for j,field in enumerate(maps):
 mid=(field[2]+field[3])*.5
 a=detect(imgs[j],mid[:,:,:2])
 b=detect(imgs[j+1],mid[:,:,2:])
 ab=flow(a,b)
 ba=flow(b,a)
 delta=(ab-ba)*.5
 delta*=np.minimum(1,8/np.maximum(.1,np.linalg.norm(delta,axis=0)))
 delta/=1+(np.linalg.norm(ab+ba,axis=0)/8)**2
 delta=gaussian_filter(delta,[0,.48,.48])
 for k,q in enumerate(field):
  t=k/5.
  fac=np.sin(t*np.pi)**1.3
  for c in range(4):
   q[:,:,c]=q[:,:,c]+(delta[c%2]*fac*(-.52 if c<2 else .52))
maps.astype('<f2').tofile(fn)
