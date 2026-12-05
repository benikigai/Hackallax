import sys,numpy as np,glob,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import post
c=sys.argv[1]; a=post.pp(c,'inletFlow','surfaceFieldValue.dat'); b=post.pp(c,'outletFlow','surfaceFieldValue.dat')
it=int(a[-1,0]); m=abs(a[-1,1]); mo=abs(b[-1,1]); i100=np.searchsorted(a[:,0],it-100)
tq=lambda r: post.pp(c,f'forces_R{r}','forces.dat'); n=min(len(tq(r)) for r in (1,2,3,4)); T=sum(tq(r)[:n,7]+tq(r)[:n,10] for r in (1,2,3,4))
print(it,'imbalance %.3f%%'%(100*(mo-m)/m),'mdot drift100 %.3f%%'%(100*(m-abs(a[i100,1]))/m),'torque drift100 %.3f%%'%(100*(T[-1]-T[min(i100,len(T)-1)])/T[-1]),'torque',T[-1]*24)
