"""Internal geometry diagnostics. These are landmark residuals, not FPS or a user rating."""
import perspective as m
import numpy as np
from trace import poses
def discrepancies(file):
 m.V=np.fromfile(file,'<f2').reshape(2,8,2,5,192,96,4).astype('f')
 gaps=[]
 for h,i in [(0,2),(0,5),(1,2),(1,5)]:
  for s in (0,1):
   for t in (.5,.75,1):
    n,p,_=m.inspect(h,i,s,t)
    gaps.append(np.linalg.norm(p-n,axis=1))
 return np.array(gaps).reshape(4,2,3,-1)
a=discrepancies('b1.bin');b=discrepancies('app/assets/elev.bin')
print('Gap between projections in 627 x 1254 drawing pixels. 4 yaw samples x 2 signs x 3 elevations.')
for k,lo,hi in [('eyes',52,70),('nose',71,72),('smile',74,77),('chin',80,80),('neckband',83,88),('collar',89,97),('shoulders',158,161),('strap',170,178)]:
 mask=(m.ids>=lo)&(m.ids<=hi)
 print(k, 'B1 -> B2 mean', round(a[:,:,:,mask].mean(),2),round(b[:,:,:,mask].mean(),2))
for k,M in [('B1',a),('B2',b)]:
 print(k,'chin gap at full upward view, x = [-5/7, -2/7, 2/7, 5/7]',M[:,1,2,m.ids==80].ravel().round(2))
x,y=poses[:,:2].T
r=np.where(x<0,x+1,x)
print('Number of pitch texture samples per foreground pixel before branch flattening')
print('B1',2,'B2',np.mean(np.where(np.abs(y)<=.05,0,1+((r>.345)&(r<.655)).astype(int))))
