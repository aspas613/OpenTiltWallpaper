"""Generate inverse maps from 2-axis poses to a neutral yaw and a pitch drawing."""
from register import src, path, bounds, RBFInterpolator, PchipInterpolator, np, gaussian_filter,isotonic_regression
from pathlib import Path
E=np.loadtxt('elevations.txt')
idx=E[:,0].astype(int)-1
raw=E[:,1:].reshape(-1,2,3,2).transpose(1,2,0,3)
delta=raw-src[[0,2,5]][:,idx][None]
c=src[2,idx]
n=96
xy=(np.indices((n*2,n))[::-1].reshape(2,-1).T+.5)*627/n
# Normalize framing variations, keeping foreshortening and depth.
motion=delta.copy()
for k in range(2):
 for column in range(3):
  a=motion[k,column]
  # Normalize the translation of the waving hand independently of the elbow.
  wrist=(idx>=115)&(idx<147)
  d=np.median(a[(idx>=115)&(idx<=133)],axis=0)
  a[wrist]-=(d-[-7,24 if k==0 else -15])*np.interp(c[wrist,1],[410,520,710],[.91,.83,.76])[:,None]
  # Match head and collar travel across the yaw track.
  for lo,hi,f in [(0,88,.63),(88,115,.62),(147,182,.61),(182,249,.6)]:
   mask=(idx>=lo)&(idx<hi)
   a[mask]=(1-f)*a[mask]+f*delta[k,:,mask].mean(axis=1)
  a[:,0]*=.73
  a[:,1]*=.86
  # Keep the view centered on the subject.
  a[:,1]+=np.interp(c[:,1],[0,200,390,620,1100,1254],[-10,-14,-14,-9,-4,0] if k==0 else [7,8,8,5,3,0])
  a[:,0]*=np.where(c[:,1]>950,.76,1)
  a[(idx>=227)&(idx<232)]=motion[k,column,(idx>=227)&(idx<232)]*.33+np.mean(a[(idx>=25)&(idx<29)],axis=0)*.67
  # Preserve the local contour of the jaw. The chin, collar and occipital hair
  # overlap differently across drawings. Smooth the trajectory, not the ink.
  head=(idx<88)|(idx>=227)
  a[head]=.28*a[head]+.72*delta[k,column,head]
  a[head,1]+= 2 if k==0 else 5
  a[(idx>=88)&(idx<115)]=.65*a[(idx>=88)&(idx<115)]+.35*delta[k,column,(idx>=88)&(idx<115)]
shift=PchipInterpolator([-1.,0.,1.],motion,axis=1)
smoothing=np.r_[np.where(c[:,1]<310,60,np.where(c[:,1]<615,115,170)),np.full(len(bounds),1500)]
def smooth(field):
 for k in range(4):
  q=field[:,:,k] if k%2==0 else field[:,:,k].T
  Y=xy[:,1].reshape(2*n,n)
  if k%2:Y=Y.T
  f=np.interp(Y,[190,260,310,420,520,620,830,940,1100,1254],[.5,.1,.96,1,.2,.4,.5,.1,.1,.7])
  q[:]=gaussian_filter(q,.59)*(1-f)+gaussian_filter(q,3.6 if k<2 else 2.55)*f
  base=np.arange(q.shape[1])*627/n*.63
  for row in q:
   if np.min(np.diff(base+row))<0: row[:]=isotonic_regression(base+row).x-base
   if np.min(np.diff(1.9*base-row))<0: row[:]=1.9*base-isotonic_regression(1.9*base-row).x
 return field
# B1: two projected pitch sources share one continuous surface at each yaw.
import cv2
cv2.setNumThreads(1)
orig=np.fromfile('elev32.bin','<f2').reshape(4,4,2,5,192,96,4).astype('f')
H=np.fromfile('app/assets/match.bin','<f2').reshape(5,6,288,144,4).astype('f')
images=np.stack([cv2.imread('app/assets/'+s+'.png',0) for s in ('pair','mid','wide','pitch','high','low')]).reshape(6,1254,2,627).transpose(0,2,1,3).reshape(12,1254,627)
pages=[[8,6,9],[10,7,11]]
keys=np.array([-1,-.48,0,.38,.65,1])
ids=[4,0,2,1,3,5]
lattice=xy.astype('f').reshape(192,96,2)
pixels=np.indices((1254,627),dtype='f')[::-1].transpose(1,2,0).copy()
def get(A,uv):
 return cv2.remap(A,uv.astype('f'),None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
def full(q):return cv2.resize(q,(627,1254))
def pitch_image(M,k):return get(images[k],pixels+full(M))
def flat_image(D,x):
 i=np.searchsorted(keys,x).clip(1,5)-1
 t=(x-keys[i])/(keys[i+1]-keys[i])
 j=min(4,int(5*t))
 uv=pixels+full(D)
 q=get(H[i,j]+(H[i,j+1]-H[i,j])*(5*t-j), (uv+.5)*(144/627)-.5)
 a=get(images[ids[i]],uv+q[:,:,:2]);b=get(images[ids[i+1]],uv+q[:,:,2:])
 w=np.clip((t-.04)/.92,0,1)
 w=w*w*(3-2*w)
 return cv2.addWeighted(a,1-w,b,w,0)
def flow(a,b):
 f=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
 f.setFinestScale(0);f.setPatchSize(10);f.setPatchStride(3)
 f.setUseMeanNormalization(False);f.setVariationalRefinementIterations(6)
 return cv2.resize(f.calc(a,b,None),(96,192),interpolation=cv2.INTER_AREA)
def offset(a,b,cap):
 ab=flow(a,b);ba=flow(b,a)
 q=(ab-ba)*.5
 q*=np.minimum(1.,cap/(.001+np.linalg.norm(q,axis=2,keepdims=True)))/(1+(np.linalg.norm(ab+ba,axis=2,keepdims=True)/13)**2)
 return cv2.GaussianBlur(q,(5,5),.64)
def adjust(M,delta):
 return get(M,(lattice+delta)*(96/627)-.5)+delta
def sample(args):
 half,i,sign=args
 r=i/7; x=half-1+r
 anchor=0 if i==0 else 1 if i==7 else -1
 m=shift(x)
 # Aim the pitch row at the three approved anchor poses, ease out extra yaw curvature.
 p=path(x)[idx]
 broad=PchipInterpolator([-1,0,1],path([-1,0,1])[:,idx])(x)
 result=np.zeros((5,192,96,4),'f')
 aa,bb=pages[sign][half:half+2]
 for j in range(1,5):
  t=j/4
  d=(.5*(m[sign]-m[1-sign])*(1-t)+t*m[sign])*t
  d+=.62*(broad-p)*t*t
  q=p+d
  v=np.hstack((-d,raw[sign,half]-q,raw[sign,half+1]-q))
  fit=RBFInterpolator(np.vstack((q,bounds)),np.vstack((v,np.zeros((len(bounds),6)))),smoothing=smoothing)
  s=fit(xy).reshape(192,96,6)
  N,A,B=[z.astype('f') for z in np.split(np.concatenate([smooth(s[:,:,:4]),smooth(s[:,:,[0,1,4,5]])[:,:,2:]],2),3,axis=2)]
  if anchor>=0:
   cell=orig[half*2+anchor,3*anchor,sign,j]
   N=cell[:,:,:2].copy()
   if anchor==0:A=cell[:,:,2:].copy()
   else:B=cell[:,:,2:].copy()
  if j in (2,4):result[0,:,:,j-2:j]=N
  if j==4:
   f=offset(pitch_image(A,aa),pitch_image(B,bb),23.)
   A=adjust(A,-r*f);B=adjust(B,(1-r)*f)
  else:
   flat=flat_image(N,x)
   for M,k in ((A,aa),(B,bb)):
    M[:]=adjust(M,offset(flat,pitch_image(M,k),18.)*(1.-.35*t*t))
  if j==4 and anchor>=0:
   if anchor==0:A=cell[:,:,2:]
   else:B=cell[:,:,2:]
  result[j]=np.concatenate((A,B),axis=2)
 assert np.isfinite(result).all()
 print(half,i,sign,flush=True)
 return result
if __name__=='__main__':
 import multiprocessing as mp
 with mp.get_context('fork').Pool(4) as pool:
  data=np.stack(pool.map(sample,[(h,i,s) for h in range(2) for i in range(8) for s in range(2)],chunksize=1)).reshape(2,8,2,5,192,96,4)
 data[1,0,:,0]=data[0,7,:,0]
 data[1,0,:,1:,:,:,:2]=data[0,7,:,1:,:,:,2:]
 data.astype('<f2').tofile('app/assets/elev.bin')
