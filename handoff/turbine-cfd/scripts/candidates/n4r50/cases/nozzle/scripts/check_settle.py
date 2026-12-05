import sys,glob,numpy as np
c=sys.argv[1]
def h(n):
    ds=sorted(glob.glob(f'{c}/postProcessing/{n}/*/surfaceFieldValue.dat'),key=lambda f:float(f.split('/')[-2]))
    d=np.vstack([np.loadtxt(f,comments='#') for f in ds]); return d[:,0],abs(d[:,1])/1e-3
ti,mi=h('inletFlow'); to,mo=h('outletFlow'); T=min(ti[-1],to[-1])
for lo,hi in ((T-4e-4,T-2e-4),(T-2e-4,T)):
    a=mi[(ti>=lo)&(ti<=hi)].mean(); b=mo[(to>=lo)&(to<=hi)].mean(); print(f'[{lo:.2e},{hi:.2e}] in {a:.3f} out {b:.3f} diff {100*(b-a)/a:.1f}%')
