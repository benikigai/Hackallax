#!/usr/bin/env python3
"""Stage-1 nozzle/rotor mass-flow matching driver (steady, foamRun -solver fluid).
usage: match.py p2_psia [p2_psia ...]   (evaluates all p2 in parallel, one serial nozzle + rotor chain each)
Each p2: copy converged nozzle_steady -> nozzle_<tag>, run with outlet p=p2; extract station-2 state;
convert to rotor frame; copy rotor_steady -> rotor_<tag>, run; log to match_log.jsonl."""
import sys,os,re,json,glob,shutil,subprocess,time,numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.tri as mtri
CASES='/home/labyoga0/src/reaction-turbine-mvp/candidates/n4r50/cases'
HERE=f'{CASES}/stage1_match_rev2'; sys.path.insert(0,f'{CASES}/nozzle_steady/scripts'); import foamio
G='/home/labyoga0/src/reaction-turbine-mvp/candidates/n4r50/rev2/out/design.json'; D=json.load(open(G))
R,gam,PSI,UB=287.0,1.4,6894.757,D['U_m_s']; PN,PR=D['pitch_mm']['nozzle'],D['pitch_mm']['rotor']
X2,X3=D['stations_x_mm']['2'],D['stations_x_mm']['3']; CP=1004.5; TH=1e-3
ENV='. /opt/openfoam14/etc/bashrc ParaView_TYPE=none; '
def sh(cmd,cwd,log=None):
    c=ENV+cmd+(f' > {log} 2>&1' if log else '')
    return subprocess.run(['bash','-c',c],cwd=cwd,capture_output=True,text=True)
def latest(case):
    ts=[float(d) for d in os.listdir(case) if re.fullmatch(r'[0-9.]+',d) and d!='0.orig' and os.path.isdir(f'{case}/{d}')]
    t=max(ts); return (str(int(t)) if t==int(t) else str(t))
def setblock(txt,patch,key,newval):
    m=re.search(r'\n\s*'+patch+r'\s*\{.*?\n\s*\}',txt,re.S); b=m.group(0)
    b2=re.sub(key+r'\s+[^;]*;',f'{key} {newval};',b,count=1); assert b2!=b or newval in b
    return txt[:m.start()]+b2+txt[m.end():]
def setbc(case,pout=None,p0=None,T0=None,direc=None):
    t=latest(case)
    def edit(f,fn):
        s=open(f'{case}/{t}/{f}').read(); open(f'{case}/{t}/{f}','w').write(fn(s))
    if pout is not None:
        edit('p',lambda s:setblock(s,'outlet','value',f'uniform {pout:.1f}'))
    if p0 is not None:
        edit('p',lambda s:setblock(s,'inlet','p0',f'uniform {p0:.1f}'))
    if T0 is not None:
        edit('T',lambda s:setblock(s,'inlet','T0',f'uniform {T0:.3f}'))
    if direc is not None:
        edit('U',lambda s:setblock(s,'inlet','inletDirection',f'uniform ({direc[0]:.5f} {direc[1]:.5f} 0)'))
def run(case,maxit=1500,tol=1e-4):
    t0=time.time(); t=latest(case)
    s=open(f'{case}/system/fvSolution').read()
    s=re.sub(r'residualControl \{[^}]*\}',f'residualControl {{ p {tol}; U {tol}; h {tol}; "(k|omega)" {tol}; }}',s); open(f'{case}/system/fvSolution','w').write(s)
    c=open(f'{case}/system/controlDict').read()
    c=re.sub(r'\nendTime [^;]*;',f'\nendTime {float(t)+maxit:.0f};',c); c=re.sub(r'\nstartFrom [^;]*;','\nstartFrom latestTime;',c)
    open(f'{case}/system/controlDict','w').write(c)
    sh('foamRun -solver fluid',case,f'log.fluid_{t}')
    lg=open(f'{case}/log.fluid_{t}').read(); conv='solution converged' in lg
    nit=int(re.search(r'converged in (\d+) iterations',lg).group(1)) if conv else maxit
    return {'converged':conv,'iterations_this_run':nit,'wall_s':time.time()-t0,'latest':latest(case)}
def mdot(case):
    out={}
    for n in('inletFlow','outletFlow'):
        fs=sorted(glob.glob(f'{case}/postProcessing/{n}/*/surfaceFieldValue.dat'),key=lambda f:float(f.split('/')[-2]))
        out[n]=abs(float(open(fs[-1]).read().strip().splitlines()[-1].split()[1]))/TH
    return out['inletFlow'],out['outletFlow']
def fields(case,pitch):
    t=latest(case)
    if not os.path.exists(f'{case}/{t}/C'): sh(f'postProcess -latestTime -func writeCellCentres',case,'log.cc')
    C=foamio.read_field(f'{case}/{t}/C')*1e3
    p,Tk,U=[foamio.read_field(f'{case}/{t}/{n}') for n in('p','T','U')]
    return C,p,Tk,U
def station(case,pitch,X0,patch,uy_shift=0.0):
    """mass-flux weighted averages on x=X0 over one pitch; velocities as stored (relative for rotor)."""
    C,p,Tk,U=fields(case,pitch); x,y=C[:,0],C[:,1]
    cp3=lambda f:np.concatenate([f,f,f]); X=cp3(x); Y=np.concatenate([y-pitch,y,y+pitch])
    tri=mtri.Triangulation(X,Y); tt=tri.triangles
    ed=np.max([np.hypot(X[tt[:,i]]-X[tt[:,(i+1)%3]],Y[tt[:,i]]-Y[tt[:,(i+1)%3]]) for i in range(3)],axis=0); tri.set_mask(ed>0.7)
    B=foamio.read_boundary(case); P=foamio.read_points(case)*1e3; F=foamio.read_faces(case)
    n,s=B['cycLower']; fc=np.array([P[F[i]].mean(0) for i in range(s,s+n)]); o=np.argsort(fc[:,0])
    ylo=np.interp(X0,fc[o,0],fc[o,1]); e=np.linspace(ylo,ylo+pitch,1601); ys=0.5*(e[1:]+e[:-1])
    samp=lambda f:np.asarray(mtri.LinearTriInterpolator(tri,cp3(f))(np.full_like(ys,X0),ys))
    sp,sT,sUx,sUy=samp(p),samp(Tk),samp(U[:,0]),samp(U[:,1])
    ok=~(np.isnan(sp)|np.isnan(sT)|np.isnan(sUx)|np.isnan(sUy)); sp,sT,sUx,sUy,yk=sp[ok],sT[ok],sUx[ok],sUy[ok],ys[ok]
    w=sp/(R*sT)*sUx; w/=w.sum(); av=lambda f:float((w*f).sum())
    a=np.sqrt(gam*R*sT); sM=np.hypot(sUx,sUy)/a; f1=1+0.5*(gam-1)*sM**2
    d={'x_mm':X0,'p_Pa':av(sp),'p_psia':av(sp)/PSI,'T_K':av(sT),'Ux':av(sUx),'Uy':av(sUy),
       'Mach':av(sM),'speed':av(np.hypot(sUx,sUy)),'angle_deg':float(np.degrees(np.arctan2(av(sUy),av(sUx)))),
       'p0_Pa':av(sp*f1**3.5),'T0_K':av(sT*f1),'coverage':float(ok.mean()),'Mach_min_max':[float(sM.min()),float(sM.max())]}
    if patch=='rotor':
        cy=sUy+UB; cs=np.hypot(sUx,cy); M_abs_loc=cs/a; fa=1+0.5*(gam-1)*M_abs_loc**2
        d.update({'Uy_abs':av(cy),'speed_abs':float(np.hypot(av(sUx),av(cy))),'angle_abs_deg':float(np.degrees(np.arctan2(av(cy),av(sUx)))),
                  'Mach_abs':float(np.hypot(av(sUx),av(cy))/np.sqrt(gam*R*av(sT))),'p0_abs_Pa':av(sp*fa**3.5),'T0_abs_K':av(sT*fa)})
    return d
def rotor_inlet(s2):
    """nozzle station-2 mass-averaged state -> rotor relative-frame total state and direction"""
    ux,uy=s2['Ux'],s2['Uy']-UB; sp=np.hypot(ux,uy); M=sp/np.sqrt(gam*R*s2['T_K']); f=1+0.5*(gam-1)*M**2
    return {'p0_rel':s2['p_Pa']*f**3.5,'T0_rel':s2['T_K']*f,'dir':(ux/sp,uy/sp),'M_rel':M,'speed_rel':sp,'angle_rel_deg':float(np.degrees(np.arctan2(uy,ux)))}
def evaluate(p2_psia,tag=None,nozzle_base=None,rotor_base=None,maxit=1500,tol=1e-4):
    tag=tag or f'p{p2_psia:.2f}'; t0=time.time(); p2=p2_psia*PSI
    nb=nozzle_base or f'{CASES}/nozzle_steady'; rb=rotor_base or f'{CASES}/rotor_rev2'
    nozzle_only=os.environ.get('NOZZLE_ONLY')=='1'
    nc,rc=f'{HERE}/nozzle_{tag}',f'{HERE}/rotor_{tag}'
    for src,dst in((nb,nc),)+(() if nozzle_only else ((rb,rc),)):
        if not os.path.exists(dst):
            os.makedirs(dst); 
            for n in('constant','system','scripts'): shutil.copytree(f'{src}/{n}',f'{dst}/{n}')
            l=latest(src); shutil.copytree(f'{src}/{l}',f'{dst}/{l}'); shutil.copytree(f'{src}/0.orig',f'{dst}/0.orig'); shutil.copy(f'{src}/log.checkMesh',dst)
    cj=f'{nc}/nozzle_result.json'
    if os.path.exists(cj): J=json.load(open(cj)); rn,mn_in,mn_out,s2=J['run'],J['in'],J['out'],J['s2']
    else:
        setbc(nc,pout=p2); rn=run(nc,maxit,tol); mn_in,mn_out=mdot(nc); s2=station(nc,PN,X2,'nozzle')
        json.dump({'run':rn,'in':mn_in,'out':mn_out,'s2':s2},open(cj,'w'))
    if nozzle_only: return {'tag':tag,'p2_psia':p2_psia,'mdot_n':mn_out,'s2':s2,'run':rn}
    ri=rotor_inlet(s2)
    setbc(rc,pout=690079.0,p0=ri['p0_rel'],T0=ri['T0_rel'],direc=ri['dir']); rr=run(rc,maxit,tol); mr_in,mr_out=mdot(rc)
    out={'tag':tag,'p2_bc_psia':p2_psia,'p2_bc_Pa':p2,'nozzle_mdot_in':mn_in,'nozzle_mdot_out':mn_out,'rotor_mdot_in':mr_in,'rotor_mdot_out':mr_out,
         'nozzle_total_21x':21*mn_out,'rotor_total_25x':25*mr_out,'mismatch_pct':100*(21*mn_out/(25*mr_out)-1),
         'nozzle_station2':s2,'rotor_inlet_used':ri,'nozzle_run':rn,'rotor_run':rr,'wall_s':time.time()-t0}
    with open(f'{HERE}/match_log.jsonl','a') as f: f.write(json.dumps(out)+'\n')
    return out
if __name__=='__main__':
    from concurrent.futures import ThreadPoolExecutor
    ps=[float(a) for a in sys.argv[1:]]
    with ThreadPoolExecutor(len(ps)) as ex: res=list(ex.map(evaluate,ps))
    for r in res:
        if 'mismatch_pct' not in r: print(r['tag'],r['mdot_n'],r['s2']['p_psia']); continue
        print(r['tag'],r['p2_bc_psia'],'n21=%.3f r25=%.3f mismatch=%.2f%%'%(r['nozzle_total_21x'],r['rotor_total_25x'],r['mismatch_pct']))
