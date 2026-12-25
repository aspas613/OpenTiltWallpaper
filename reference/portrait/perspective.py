"""Refine the two-axis inverse maps against the projected landmark positions in B1."""
import numpy as np, cv2
from scipy.ndimage import map_coordinates
from scipy.interpolate import PchipInterpolator,RBFInterpolator
from register import src,path
cv2.setNumThreads(1)
yaw=np.array([-1,-.48,0,.38,.65,1])
H=np.fromfile('app/assets/match.bin','<f2').reshape(5,6,288,144,4).astype('f')
V=np.fromfile('b1.bin','<f2').reshape(2,8,2,5,192,96,4).astype('f')
E=np.loadtxt('elevations.txt')
ids=E[:,0].astype(int)
mask=np.isin(ids,[18,20,22,26,28,31,33,35,36,38,40,42,44,46,49,50,51,52,55,57,59,61,62,64,66,68,70,71,72,74,76,77,78,80,82,83,84,85,86,87,88,89,90,92,93,94,96,97,98,100,102,104,106,108,118,128,133,148,150,151,153,158,159,160,161,163,166,170,171,173,174,176,178,203,204,206,228,229,231])
ids=ids[mask]
P=E[mask,1:].reshape(-1,2,3,2).transpose(1,2,0,3)
def at(M,xy):
 c=(xy.T[::-1]*M.shape[1]/627)-.5
 return np.stack([map_coordinates(m,c,order=1,mode='nearest') for m in M.transpose(2,0,1)],1)
def project(M,source,seed):
 p=seed.copy()
 for i in range(13):
  u=source-(p+at(M,p))
  p+=.73*np.clip(u,-13,13)
 return p
def neutral(x):
 k=np.searchsorted(yaw,x).clip(1,5)-1
 t=(x-yaw[k])/(yaw[k+1]-yaw[k]);j=min(4,int(t*5))
 M=H[k,j]+(H[k,j+1]-H[k,j])*(t*5-j)
 p=path(x)[ids-1]
 a=project(M[:,:,:2],src[k,ids-1],p)
 b=project(M[:,:,2:],src[k+1,ids-1],p)
 t=np.clip((t-.04)/.92,0,1);w=t*t*(3-2*t)
 return a*(1-w)+b*w
def axes(sign):
 base=np.array([neutral(x) for x in [-1,0,1]])
 ends=[]
 for k,(h,i,a) in enumerate([(0,0,0),(1,0,0),(1,7,1)]):
  row=V[h,i,sign]
  ends.append(project(row[4,:,:,2*a:2*a+2],P[sign,k],base[k]-at(row[0,:,:,2:],base[k])))
 return np.array(ends)
ends=np.array([axes(s) for s in (0,1)])
base=np.array([neutral(x) for x in [-1,0,1]])
def inspect(h,i,s,t):
 x=h-1+i/7;row=V[h,i,s];N=row[0,:,:,:2]*4*t*(1-t)+row[0,:,:,2:]*(t*(2*t-1))
 p=neutral(x)
 n=project(N,p,p-at(N,p))
 k=int(i>=4)
 pitch=project(row[int(4*t),:,:,k*2:k*2+2],P[s,h+k],n)
 target=PchipInterpolator([-1,0,1],ends[s])(x)
 return n,pitch,target
# For each yaw and elevation, fit a common trajectory to the projected keypoints.
grid=(np.indices((192,96))[::-1].transpose(1,2,0)+.5)*627/96
ring=np.array([(x,y) for x in range(0,660,60) for y in range(0,1040,70) if y<90 or x<55 or x>562 or y>900])
test=grid[:148].reshape(-1,2)
def fit(p,offset):
 # Regularise differently at the tip of the chin and near the thin collar.
 smooth=np.full(len(ids),355.,dtype=float)
 smooth[ids<49]=700
 smooth[(ids>=49)&(ids<=77)]=145
 smooth[(ids>=78)&(ids<=82)]=96
 smooth[ids==80]=24
 smooth[(ids>=83)&(ids<=88)]=210
 smooth[ids>=115]=950
 lim=np.where((ids==80)|(ids==78)|(ids==82),17.,np.where(ids<=77,6.,11.))
 offset=offset*np.minimum(1.,lim/(1e-6+np.linalg.norm(offset,axis=1)))[:,None]
 m=RBFInterpolator(np.vstack([p,ring]),np.vstack([offset,ring*0]),smoothing=np.r_[smooth,np.full(len(ring),250.)])
 d=np.zeros((192,96,2),'f')
 d[:148]=m(test).reshape(148,96,2)
 d*=np.interp(grid[:,:,1],[0,80,139,318,390,530,750,900],[0,.12,.85,1,.80,.88,.65,0])[:,:,None]
 return d
def correct(M,d):
 # Compose two inverse maps. Keep subpixel offsets smooth.
 remap=((grid+d)*96/627-.5).astype('f')
 return cv2.remap(M,remap,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)+d
def compute():
 out=V.copy()
 geom=np.where(ids<83,.83,np.where(ids<115,.72,.42))
 geom[(ids<49)|(ids>215)]=.37
 geom[ids==80]=.96
 for h in range(2):
  for i in range(1,7):
   x=h-1+i/7
   neutralPts=neutral(x)
   for sign in range(2):
    row=V[h,i,sign]
    dest=out[h,i,sign]
    for j in [4,2,1,3]:
     t=j/4
     N=row[0,:,:,:2]*4*t*(1-t)+row[0,:,:,2:]*(t*(2*t-1))
     n=project(N,neutralPts,neutralPts-at(N,neutralPts))
     if j==4 or j==2:
      ref=PchipInterpolator([-1,0,1],ends[sign])(x)
      p0=PchipInterpolator([-1,0,1],base)(x)
      # Keep the three primary poses fixed. Ease from original yaw to the full pitch row.
      goal=neutralPts+(ref-p0)*t+(p0-neutralPts)*t*t
      gain=geom[:,None]*(t**.85)
      shift=(n-goal)*gain
      dest[0,:,:,j-2:j]=correct(N,fit(n-shift,shift))
     D=dest[0,:,:,:2]*4*t*(1-t)+dest[0,:,:,2:]*(t*(2*t-1))
     target=project(D,neutralPts,n)
     for side in [0,1]:
      r=abs(i/7-side)
      if r>.71:continue
      sl=slice(2*side,2*side+2)
      M=row[j,:,:,sl]
      p=project(M,P[sign,h+side],target)
      gain=np.where(ids<49,.28,np.where(ids<83,.78,.54))
      gain[ids==80]=.94
      gain[ids>115]=.47
      gain[ids>215]=.24
      gain*=np.interp(r,[0,.14,.29,.5,.71],[0,.48,1,.95,.1])
      d=fit(target,(p-target)*gain[:,None])
      dest[j,:,:,sl]=correct(M,d)
 # Smooth only the interior yaw samples. Do not perturb main artwork.
 raw=out.copy()
 for i in range(1,7):
  out[:,i]+=(raw[:,i-1]-2*raw[:,i]+raw[:,i+1])*.085
 assert np.isfinite(out).all()
 out.astype('<f2').tofile('app/assets/elev.bin')
if __name__=='__main__':compute()
