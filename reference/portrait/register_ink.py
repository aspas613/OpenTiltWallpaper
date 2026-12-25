"""Small optical registration of face ink in the common viewing plane."""
from perspective import *
from build_surface import flat_image,pitch_image,pages
from perspective import grid
file='app/assets/elev.bin'
O=np.fromfile('geometry.bin','<f2').reshape(V.shape).astype('f')
def flow(a,b):
 f=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
 f.setFinestScale(0);f.setPatchSize(10);f.setPatchStride(3)
 f.setUseMeanNormalization(True);f.setVariationalRefinementIterations(6)
 return f.calc(a,b,None)
def solve(task):
 h,i,s=task
 x=h-1+i/7
 row=O[h,i,s].copy()
 side=int(i>=4)
 r=min(i,7-i)/7
 yy,xx=np.indices((320,416),dtype='f')
 coord=np.stack([xx,yy],axis=-1)
 mask=np.interp(xx,[0,52,110,360,402,415],[0,.08,1,1,.1,0])*np.interp(yy,[0,35,95,172,245,294,319],[0,.1,.69,.89,.97,.7,0])
 for j in [2,3,4]:
  t=j/4
  N=row[0,:,:,:2]*4*t*(1-t)+row[0,:,:,2:]*(t*(2*t-1))
  M=row[j,:,:,side*2:side*2+2]
  a=flat_image(N,x)[120:440,120:536].copy()
  b=pitch_image(M,pages[s][h+side])[120:440,120:536].copy()
  u=flow(a,b);v=flow(b,a)
  v=cv2.remap(v,coord+u,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
  z=.5*(u-v)
  z*=np.minimum(1,8/(1e-4+np.linalg.norm(z,axis=2,keepdims=True)))/(1+(np.linalg.norm(u+v,axis=2,keepdims=True)/7)**2)
  z*=mask[:,:,None]*([0,.26,.85,.9][min(i,7-i)])
  z=cv2.GaussianBlur(z,(17,17),3.6)
  d=cv2.remap(z,(grid-120.5).astype('f'),None,cv2.INTER_LINEAR)
  M[:]=correct(M,d)
 return row
if __name__=='__main__':
 import multiprocessing as mp
 tasks=[(h,i,s) for h in range(2) for i in range(1,7) for s in range(2)]
 with mp.get_context('fork').Pool(4) as pool:
  for task,r in zip(tasks,pool.imap(solve,tasks)):
   O[task]=r
 O.astype('<f2').tofile(file)
