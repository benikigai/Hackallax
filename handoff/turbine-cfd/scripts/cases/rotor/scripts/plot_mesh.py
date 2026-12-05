import sys,numpy as np, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
sys.path.insert(0,sys.path[0]); import foamio
case=sys.argv[1]; out=sys.argv[2]
P=foamio.read_points(case)*1e3; F=foamio.read_faces(case); B=foamio.read_boundary(case)
n,s=B['frontAndBack']; polys=[P[F[i]][:,:2] for i in range(s,s+n) if abs(P[F[i]][:,2].max())<1e-9]; n=len(polys)
fig,axs=plt.subplots(1,2,figsize=(16,8))
for ax,(xl,yl) in zip(axs,[((5,25.2),(-15,7.2)),((10.8,11.5),(-0.5,0.4))]):
    ax.add_collection(PolyCollection(polys,facecolors='none',edgecolors='k',linewidths=0.2))
    ax.set_xlim(*xl);ax.set_ylim(*yl);ax.set_aspect('equal');ax.set_xlabel('x [mm]');ax.set_ylabel('y [mm]')
axs[0].set_title('whole passage (%d cells)'%n); axs[1].set_title('zoom: leading edge')
plt.tight_layout();plt.savefig(out,dpi=110)
