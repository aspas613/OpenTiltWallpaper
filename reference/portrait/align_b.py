from build_surface import *
# Recover visibility against the six nearer yaw poses, using their projected appearance.
import multiprocessing as mp
file='app/assets/elev.bin'
data=np.fromfile(file,'<f2').reshape(2,8,2,5,192,96,4).astype('f')
def down(im):return cv2.resize(im,(384,768),interpolation=cv2.INTER_AREA)
def fast(a,b):
 f=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
 f.setFinestScale(0);f.setPatchSize(9);f.setPatchStride(3)
 f.setUseMeanNormalization(False);f.setVariationalRefinementIterations(4)
 return cv2.resize(f.calc(a,b,None),(96,192),interpolation=cv2.INTER_AREA)*(627/384)
def align(task):
 h,i,sign=task
 x=h-1+i/7
 row=data[h,i,sign].copy()
 for j in (2,3,4):
  t=j/4
  N=row[0,:,:,:2]*(4*t*(1-t))+row[0,:,:,2:]*(t*(2*t-1))
  ref=down(flat_image(N,x))
  for k in (0,1):
   r=abs(k-i/7)
   if r>.74 or (r==0 and j==4):continue
   uv=row[j,:,:,k*2:k*2+2]
   guide=down(pitch_image(uv,pages[sign][h+k]))
   f=fast(ref,guide)
   back=fast(guide,ref)
   # Inverse consistency on corresponding pixels, not at the same index.
   back=get(back,(lattice+f)*(96/627)-.5)
   diff=np.linalg.norm(f+back,axis=2,keepdims=True)
   flow=(f-back)*.5
   size=np.linalg.norm(flow,axis=2,keepdims=True)
   flow*=np.minimum(1,25/(size+1e-4))/(1+(diff/15)**2)
   flow=cv2.GaussianBlur(flow,(5,5),.65)
   strength=np.interp(r,[0,.14,.28,.43,.57],[0,.64,.92,.98,.98]) if j==4 else .70
   uv[:]=adjust(uv,flow*strength)
 return row
if __name__=='__main__':
 tasks=[(h,i,s) for h in range(2) for i in range(8) for s in range(2)]
 with mp.get_context('fork').Pool(4) as pool:
  for t,row in zip(tasks,pool.imap(align,tasks)):
   data[t]=row
   print(t,flush=True)
 data[1,0,:,1:,:,:,:2]=data[0,7,:,1:,:,:,2:]
 data.astype('<f2').tofile(file)
