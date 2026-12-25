"""Fit inverse texture coordinates on a continuous camera track."""
import os
os.environ['OPENBLAS_NUM_THREADS']='2'
import numpy as np
from scipy.interpolate import RBFInterpolator, PchipInterpolator
src=np.loadtxt("points.txt").reshape(-1,6,2).transpose(1,0,2)
keys=np.array([-1,-.48,0,.38,.65,1])
# Penalize accidental back-and-forth motion, more strongly at the wrist and hip.
x,y=src.mean(axis=0).T
k=np.where(y<365,.115,np.where((x<191)|(y>726),1.8,.58))
k[(x<194)&(y>285)]=3
D=np.diff(np.diff(np.eye(6),axis=0)/np.diff(keys)[:,None],axis=0)*.4
P=np.diag([10,1,2,1,1,10])
tgt=np.linalg.solve(P+k[:,None,None]*(D.T@D),P@src.transpose(1,0,2)).transpose(1,0,2)
tgt[[0,5]]=src[[0,5]]
# Retain the expression at rest.
tgt[2,y<327]=src[2,y<327]
bounds=np.array([(xx,yy) for xx in (-38,665) for yy in range(0,1280,165)]+[(xx,-45) for xx in range(100,610,100)])
path=PchipInterpolator(keys,tgt,axis=0)
width=144
grid=(np.indices((2*width,width))[::-1].reshape(2,-1).T+.5)*627/width
smoothing=np.r_[np.where(y<327,19,np.where(y<587,41,89)),np.full(len(bounds),1800)]
from scipy.optimize import isotonic_regression
from scipy.ndimage import gaussian_filter
def correct(mesh):
 # Avoid copying one detail twice, regardless of movement direction.
 for c in [0,1,2,3]:
  s=mesh[:,:,c] if not c%2 else mesh[:,:,c].T
  s[:]=gaussian_filter(s,.48 if not c%2 else .75)
  t=np.arange(s.shape[1])*(.56 if not c%2 else .43)*627/width
  for row in s:
   if (np.diff(row+t)<0).any(): row[:]=isotonic_regression(row+t).x-t
   if (np.diff(t*1.85-row)<0).any(): row[:]=t*1.85-isotonic_regression(t*1.85-row).x
 return mesh
if __name__=="__main__":
 with open("app/assets/match.bin","wb") as file:
  for j in range(5):
   for q in np.linspace(keys[j],keys[j+1],6):
    p=path(q)
    values=np.vstack((np.hstack((src[j]-p,src[j+1]-p)),np.zeros((len(bounds),4))))
    fit=RBFInterpolator(np.vstack((p,bounds)),values,smoothing=smoothing)
    mesh=fit(grid).reshape(width*2,width,4)
    assert np.isfinite(mesh).all()
    correct(mesh).astype('<f2').tofile(file)
   print(j,round(np.max(np.abs(mesh)),2),flush=True)
