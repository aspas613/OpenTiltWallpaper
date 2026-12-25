import numpy as np
from scipy.interpolate import PchipInterpolator
# Native 120 Hz camera path. Same frame positions for both versions.
fps=120
K=np.array([[0,0,0],[.68,-.61,.81],[1.11,-1,1],[2.85,1,1],[3.38,.26,.32],[3.94,-.92,-1],[5.72,1,-1],[6.46,0,0],[6.97,-.99,1],[7.5,-.99,1],[7.8,1,.98],[8.02,1,.75],[8.46,-1,1],[9.2,-.58,.98],[9.88,.38,.85],[10.42,.84,.23],[11.08,-.72,-.47],[12,0,0]])
def spring(path):
 x=lag=path[0,0]; v=0
 result=[]
 for tx,ty in path:
  v+=((tx-x)*92-12*v)/120
  x+=v/120;lag+=(x-lag)*9/120
  if abs(tx-x)+abs(x-lag)+abs(v)*.1<.002:x=lag=tx;v=0
  result.append([tx,ty,np.clip((tx-x)*2.4,-1.3,1.3),np.clip((x-lag)*1.55,-.62,.62)])
 return np.array(result)
poses=spring(PchipInterpolator(K[:,0],K[:,1:])(np.arange(1440)/fps))
