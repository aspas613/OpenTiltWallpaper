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
# Four separate half tracks duplicate their end points for exact boundary sampling.
with open('app/assets/elev.bin','wb') as file:
 for group,anchor in enumerate([0,1,1,2]):
  for yaw in np.linspace(-1+group*.5,-.5+group*.5,4):
   p=path(yaw)[idx]
   m=shift(yaw)
   for sign in range(2):
    for t in np.linspace(0,1,5):
     # C1 across neutral, even if the two paintings have different compositions.
     d=(1-.29*np.sin(np.pi*yaw)**2)*(.5*(m[sign]-m[1-sign])*(1-t)+t*m[sign])*t
     q=p+d
     v=np.hstack((-d,raw[sign,anchor]-q))
     fit=RBFInterpolator(np.vstack((q,bounds)),np.vstack((v,np.zeros((len(bounds),4)))),smoothing=smoothing)
     result=smooth(fit(xy).reshape(2*n,n,4))
     assert np.isfinite(result).all()
     result.astype('<f2').tofile(file)
   print(group,anchor,yaw,flush=True)
