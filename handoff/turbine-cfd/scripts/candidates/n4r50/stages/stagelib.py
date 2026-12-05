#!/usr/bin/env python3
"""Per-stage build + steady CFD + p2 matching. Config comes from stageN/out/design.json['config'].
usage: stagelib.py N   (does everything for stage N, writes stageN/results.json)"""
import sys,os,re,json,glob,shutil,subprocess,time,numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.tri as mtri
from matplotlib.patches import Polygon
from concurrent.futures import ThreadPoolExecutor
ROOT='/home/labyoga0/src/reaction-turbine-mvp/candidates/n4r50'; CASES=ROOT+'/cases'; ST_DIR=ROOT+'/stages'
sys.path.insert(0,f'{CASES}/nozzle_steady/scripts'); import foamio
R,gam,PSI,CP,TH=287.0,1.4,6894.757,1004.5,1e-3
ENV='. /opt/openfoam14/etc/bashrc ParaView_TYPE=none; '
N=int(sys.argv[1]) if len(sys.argv)>1 else 0
SD=f'{ST_DIR}/stage{N}'; D=json.load(open(f'{SD}/out/design.json')) if N else None
if D:
    C_=D['config']; UB=C_['U']; PN,PR=D['pitch_mm']['nozzle'],D['pitch_mm']['rotor']; X1,X2,X3=[D['stations_x_mm'][k] for k in '123']
    P0IN,T0IN,P3=C_['p0in_Pa'],C_['T0in_K'],C_['p3_Pa']; ADIR=np.radians(C_['inlet_angle_deg']); P2D=C_['p2_design_Pa']
def log(*a):
    with open(f'{SD}/driver.log','a') as f: print(time.strftime('%H:%M:%S'),*a,file=f)
def sh(cmd,cwd,logf=None):
    return subprocess.run(['bash','-c',ENV+cmd+(f' > {logf} 2>&1' if logf else '')],cwd=cwd,capture_output=True,text=True)
def latest(case):
    ts=[float(d) for d in os.listdir(case) if re.fullmatch(r'[0-9.]+',d) and d!='0.orig' and os.path.isdir(f'{case}/{d}')]
    t=max(ts); return str(int(t)) if t==int(t) else str(t)
# ---------------- case construction ----------------
def hdr(cls,obj): return f'FoamFile {{ format ascii; class {cls}; location "0"; object {obj}; }}\n'
def write0(case,kind,p0,T0,pout,direc,Tout_guess):
    o=f'{case}/0.orig'; os.makedirs(o,exist_ok=True)
    pin=0.5*(p0+pout); u0=(80.0 if kind=='nozzle' else 70.0)
    open(f'{o}/p','w').write(hdr('volScalarField','p')+f'dimensions [pressure];\ninternalField uniform {pin:.1f};\nboundaryField\n{{\n    inlet {{ type totalPressure; gamma 1.4; psi psi; rho none; p0 uniform {p0:.1f}; value uniform {p0:.1f}; }}\n    outlet {{ type fixedValue; value uniform {pout:.1f}; }}\n    blade {{ type zeroGradient; }}\n    #includeEtc "caseDicts/setConstraintTypes"\n}}\n')
    open(f'{o}/U','w').write(hdr('volVectorField','U')+f'dimensions [velocity];\ninternalField uniform ({u0*direc[0]:.3f} {u0*direc[1]:.3f} 0);\nboundaryField\n{{\n    inlet {{ type pressureDirectedInletVelocity; inletDirection uniform ({direc[0]:.5f} {direc[1]:.5f} 0); value uniform ({u0*direc[0]:.3f} {u0*direc[1]:.3f} 0); }}\n    outlet {{ type inletOutlet; inletValue uniform (0 0 0); value uniform ({u0*direc[0]:.3f} {u0*direc[1]:.3f} 0); }}\n    blade {{ type noSlip; }}\n    #includeEtc "caseDicts/setConstraintTypes"\n}}\n')
    open(f'{o}/T','w').write(hdr('volScalarField','T')+f'dimensions [temperature];\ninternalField uniform {0.95*T0:.2f};\nboundaryField\n{{\n    inlet {{ type totalTemperature; gamma 1.4; psi psi; T0 uniform {T0:.3f}; value uniform {T0:.3f}; }}\n    outlet {{ type inletOutlet; inletValue uniform {Tout_guess:.2f}; value uniform {Tout_guess:.2f}; }}\n    blade {{ type zeroGradient; }}\n    #includeEtc "caseDicts/setConstraintTypes"\n}}\n')
    for f in('k','omega','nut','alphat'):
        s=open(f'{CASES}/nozzle_steady/0.orig/{f}').read().replace('vane ','blade ').replace('vane\t','blade\t'); open(f'{o}/{f}','w').write(s)
def build_case(kind,case,direc,p0,T0,pout,Tout_guess):
    if os.path.exists(f'{case}/constant/polyMesh/boundary'): return
    os.makedirs(case,exist_ok=True)
    for n in('constant','system'):
        shutil.copytree(f'{CASES}/rotor_rev2/{n}',f'{case}/{n}',ignore=shutil.ignore_patterns('polyMesh'))
    shutil.copytree(f'{CASES}/rotor_rev2/scripts',f'{case}/scripts',ignore=shutil.ignore_patterns('__pycache__'))
    g=open(f'{case}/scripts/make_geo.py').read()
    g=g.replace('n4r50/rev2/out/',f'n4r50/stages/stage{N}/out/').replace("'rotor.csv'",f"'{kind}.csv'").replace("['pitch_mm']['rotor']",f"['pitch_mm']['{kind}']"); open(f'{case}/scripts/make_geo.py','w').write(g)
    pitch=PN if kind=='nozzle' else PR
    s=open(f'{case}/system/createPatchDict').read(); s=re.sub(r'separationVector \(0 (-?)[^ ]+ 0\)',lambda m:f'separationVector (0 {m.group(1)}{pitch*1e-3:.10e} 0)',s); open(f'{case}/system/createPatchDict','w').write(s)
    if kind=='nozzle':
        c=open(f'{case}/system/controlDict').read(); c=re.sub(r'\n\s*#includeFunc forcesCompressible[^\n]*',''  ,c); open(f'{case}/system/controlDict','w').write(c)
    lc=('0.095','0.05','7') if kind=='nozzle' else ('0.1','0.1','3')
    r=sh(f'bash scripts/mk.sh {" ".join(lc)} && sed -i \'/^ *blade *$/,/}}/ s/type  *patch;/type            wall;/\' constant/polyMesh/boundary && createPatch -overwrite > log.createPatch 2>&1; checkMesh > log.checkMesh 2>&1',case)
    write0(case,kind,p0,T0,pout,direc,Tout_guess)
    log('built',case,'Mesh OK' in open(f'{case}/log.checkMesh').read())
def setblock(txt,patch,key,newval):
    m=re.search(r'\n\s*'+patch+r'\s*\{.*?\n\s*\}',txt,re.S); b=m.group(0)
    b2=re.sub(key+r'\s+[^;]*;',f'{key} {newval};',b,count=1); return txt[:m.start()]+b2+txt[m.end():]
def setbc(case,pout=None,p0=None,T0=None,direc=None):
    t=latest(case)
    def edit(f,fn):
        s=open(f'{case}/{t}/{f}').read(); open(f'{case}/{t}/{f}','w').write(fn(s))
    if pout is not None: edit('p',lambda s:setblock(s,'outlet','value',f'uniform {pout:.1f}'))
    if p0 is not None: edit('p',lambda s:setblock(s,'inlet','p0',f'uniform {p0:.1f}'))
    if T0 is not None: edit('T',lambda s:setblock(s,'inlet','T0',f'uniform {T0:.3f}'))
    if direc is not None: edit('U',lambda s:setblock(s,'inlet','inletDirection',f'uniform ({direc[0]:.5f} {direc[1]:.5f} 0)'))
def setschemes(case,second):
    f=open(f'{case}/system/fvSchemes').read()
    f=re.sub(r'(div\(phi,U\)|energy)(\s+bounded Gauss) [^;]*;',r'\1\2 '+('linearUpwind limited' if second else 'upwind')+';',f); open(f'{case}/system/fvSchemes','w').write(f)
def run(case,maxit=3000,tol=1e-4,end=None):
    t0=time.time(); t=latest(case)
    s=open(f'{case}/system/fvSolution').read()
    s=re.sub(r'residualControl \{[^}]*\}',f'residualControl {{ p {tol}; U {tol}; h {tol}; "(k|omega)" {tol}; }}',s); open(f'{case}/system/fvSolution','w').write(s)
    c=open(f'{case}/system/controlDict').read()
    c=re.sub(r'\nendTime [^;]*;',f'\nendTime {float(t)+maxit if end is None else end:.0f};',c); c=re.sub(r'\nstartFrom [^;]*;','\nstartFrom latestTime;',c)
    open(f'{case}/system/controlDict','w').write(c)
    sh('foamRun -solver fluid',case,f'log.fluid_{t}')
    lg=open(f'{case}/log.fluid_{t}').read(); conv='solution converged' in lg
    if not conv and 'FOAM FATAL' in lg: log('FATAL in',case,t)
    return {'converged':conv,'wall_s':time.time()-t0,'latest':latest(case)}
def run_staged(case,tol=1e-4):
    if not os.path.exists(f'{case}/0'): shutil.copytree(f'{case}/0.orig',f'{case}/0')
    setschemes(case,False); r1=run(case,500,tol,end=500)
    setschemes(case,True); r2=run(case,3000,tol); r2['wall_s']+=r1['wall_s']; return r2
def mdot(case):
    out=[]
    for n in('inletFlow','outletFlow'):
        fs=sorted(glob.glob(f'{case}/postProcessing/{n}/*/surfaceFieldValue.dat'),key=lambda f:float(f.split('/')[-2]))
        out.append(abs(float(open(fs[-1]).read().strip().splitlines()[-1].split()[1]))/TH)
    return out
def fields(case):
    t=latest(case)
    if not os.path.exists(f'{case}/{t}/C'): sh('postProcess -latestTime -func writeCellCentres',case,'log.cc')
    return (foamio.read_field(f'{case}/{t}/C')*1e3,)+tuple(foamio.read_field(f'{case}/{t}/{n}') for n in('p','T','U'))
def station(case,pitch,X0,kind):
    C,p,Tk,U=fields(case); x,y=C[:,0],C[:,1]
    cp3=lambda f:np.concatenate([f,f,f]); X=cp3(x); Y=np.concatenate([y-pitch,y,y+pitch])
    tri=mtri.Triangulation(X,Y); tt=tri.triangles
    ed=np.max([np.hypot(X[tt[:,i]]-X[tt[:,(i+1)%3]],Y[tt[:,i]]-Y[tt[:,(i+1)%3]]) for i in range(3)],axis=0); tri.set_mask(ed>0.7)
    B=foamio.read_boundary(case); P=foamio.read_points(case)*1e3; F=foamio.read_faces(case)
    n,s=B['cycLower']; fc=np.array([P[F[i]].mean(0) for i in range(s,s+n)]); o=np.argsort(fc[:,0])
    ylo=np.interp(X0,fc[o,0],fc[o,1]); e=np.linspace(ylo,ylo+pitch,1601); ys=0.5*(e[1:]+e[:-1])
    samp=lambda f:np.asarray(mtri.LinearTriInterpolator(tri,cp3(f))(np.full_like(ys,X0),ys))
    sp,sT,sUx,sUy=samp(p),samp(Tk),samp(U[:,0]),samp(U[:,1])
    ok=~(np.isnan(sp)|np.isnan(sT)|np.isnan(sUx)|np.isnan(sUy)); sp,sT,sUx,sUy=sp[ok],sT[ok],sUx[ok],sUy[ok]
    w=sp/(R*sT)*sUx; w/=w.sum(); av=lambda f:float((w*f).sum())
    a=np.sqrt(gam*R*sT); sM=np.hypot(sUx,sUy)/a; f1=1+0.5*(gam-1)*sM**2
    d={'x_mm':X0,'p_Pa':av(sp),'p_psia':av(sp)/PSI,'T_K':av(sT),'Ux':av(sUx),'Uy':av(sUy),'Mach':av(sM),'speed':av(np.hypot(sUx,sUy)),
       'angle_deg':float(np.degrees(np.arctan2(av(sUy),av(sUx)))),'p0_Pa':av(sp*f1**3.5),'T0_K':av(sT*f1),'coverage':float(ok.mean()),'Mach_min_max':[float(sM.min()),float(sM.max())]}
    if kind=='rotor':
        cy=sUy+UB; cs=np.hypot(sUx,cy); fa=1+0.5*(gam-1)*(cs/a)**2
        d.update({'Uy_abs':av(cy),'speed_abs':float(np.hypot(av(sUx),av(cy))),'angle_abs_deg':float(np.degrees(np.arctan2(av(cy),av(sUx)))),
                  'Mach_abs':float(np.hypot(av(sUx),av(cy))/np.sqrt(gam*R*av(sT))),'p0_abs_Pa':av(sp*fa**3.5),'T0_abs_K':av(sT*fa)})
    return d
def rotor_inlet(s2):
    ux,uy=s2['Ux'],s2['Uy']-UB; sp=np.hypot(ux,uy); M=sp/np.sqrt(gam*R*s2['T_K']); f=1+0.5*(gam-1)*M**2
    return {'p0_rel':s2['p_Pa']*f**3.5,'T0_rel':s2['T_K']*f,'dir':(ux/sp,uy/sp),'M_rel':M,'speed_rel':sp,'angle_rel_deg':float(np.degrees(np.arctan2(uy,ux)))}
# ---------------- matching ----------------
CS=f'{SD}/cases'
def evaluate(p2_psia,nb,rb):
    tag=f'p{p2_psia:.2f}'; t0=time.time(); p2=p2_psia*PSI; nc,rc=f'{CS}/nozzle_{tag}',f'{CS}/rotor_{tag}'
    for src,dst in((nb,nc),(rb,rc)):
        if not os.path.exists(dst) and src:
            os.makedirs(dst)
            for n in('constant','system'): shutil.copytree(f'{src}/{n}',f'{dst}/{n}')
            l=latest(src); shutil.copytree(f'{src}/{l}',f'{dst}/{l}'); shutil.copytree(f'{src}/0.orig',f'{dst}/0.orig')
    setbc(nc,pout=p2); rn=run(nc); s2=station(nc,PN,X2,'nozzle'); mn=mdot(nc)[1]
    ri=rotor_inlet(s2); setbc(rc,pout=P3,p0=ri['p0_rel'],T0=ri['T0_rel'],direc=ri['dir']); rr=run(rc); mr=mdot(rc)[1]
    out={'tag':tag,'p2_psia':p2_psia,'mdot_n':mn,'mdot_r':mr,'n21':21*mn,'r25':25*mr,'mismatch_pct':100*(21*mn/(25*mr)-1),'rotor_inlet':ri,'s2':s2,'nozzle_run':rn,'rotor_run':rr,'wall_s':time.time()-t0}
    with open(f'{SD}/match_log.jsonl','a') as f: f.write(json.dumps(out)+'\n')
    log('eval',tag,'mismatch %.2f%% rel_angle %.1f conv %s/%s'%(out['mismatch_pct'],ri['angle_rel_deg'],rn['converged'],rr['converged']))
    return out
def nearest(evs,p,kind):
    best=min(evs,key=lambda e:abs(e['p2_psia']-p)); return f"{CS}/{kind}_{best['tag']}"
def match(tolpct=0.4):
    c=C_; direc=(np.cos(ADIR),np.sin(ADIR))
    b=f'{CS}/nozzle_base'; r=f'{CS}/rotor_base'
    # pre-existing evaluations (restart support)
    evs=[json.loads(l) for l in open(f'{SD}/match_log.jsonl')] if os.path.exists(f'{SD}/match_log.jsonl') else []
    if not evs:
        rdir=(np.cos(np.radians(c['beta2_deg'])),np.sin(np.radians(c['beta2_deg'])))
        with ThreadPoolExecutor(2) as ex:
            f1=ex.submit(lambda:(build_case('nozzle',b,direc,P0IN,T0IN,P2D,0.9*T0IN),run_staged(b))[1])
            f2=ex.submit(lambda:(build_case('rotor',r,rdir,c['p0rel'],c['T0rel'],P3,0.9*c['T0rel']),run_staged(r))[1])
            log('base nozzle',f1.result()); log('base rotor',f2.result())
        pa=P2D/PSI
        with ThreadPoolExecutor(2) as ex: evs=list(ex.map(lambda p:evaluate(p,b,r),[pa,pa*1.03]))
    for it in range(6):
        evs.sort(key=lambda e:e['p2_psia']); log('evals',[(round(e['p2_psia'],2),round(e['mismatch_pct'],2)) for e in evs])
        best=min(evs,key=lambda e:abs(e['mismatch_pct']))
        if abs(best['mismatch_pct'])<tolpct: return best,evs
        # linear interpolation / extrapolation using two nearest-to-zero points
        pts=sorted(evs,key=lambda e:abs(e['mismatch_pct']))[:2]; (p1,m1),(p2_,m2)=[(e['p2_psia'],e['mismatch_pct']) for e in pts]
        slope=(m2-m1)/(p2_-p1) if p2_!=p1 else -1.0
        if slope>=0 or abs(slope)<1e-3: slope=-1.5
        pn=p1-m1/slope; pn=float(np.clip(pn,p1-0.12*p1,p1+0.12*p1))
        cand=[pn,pn*(1+0.004*np.sign(-m1))]  # second point offset to improve the secant
        cand=[round(x,3) for x in cand]
        with ThreadPoolExecutor(2) as ex: evs+=list(ex.map(lambda p:evaluate(p,nearest(evs,p,'nozzle')[:-0] if False else f"{CS}/nozzle_{min(evs,key=lambda e:abs(e['p2_psia']-p))['tag']}",f"{CS}/rotor_{min(evs,key=lambda e:abs(e['p2_psia']-p))['tag']}"),cand))
    return min(evs,key=lambda e:abs(e['mismatch_pct'])),evs
# ---------------- final report ----------------
def imgs(case,pitch,poly,kind,tag):
    C,p,Tk,U=fields(case); x,y=C[:,0],C[:,1]; sp=np.hypot(U[:,0],U[:,1]); Ma=sp/np.sqrt(gam*R*Tk)
    cp3=lambda f:np.concatenate([f,f,f]); X=cp3(x); Y=np.concatenate([y-pitch,y,y+pitch]); tri=mtri.Triangulation(X,Y); tt=tri.triangles
    ed=np.max([np.hypot(X[tt[:,i]]-X[tt[:,(i+1)%3]],Y[tt[:,i]]-Y[tt[:,(i+1)%3]]) for i in range(3)],axis=0); tri.set_mask(ed>0.7)
    os.makedirs(f'{ST_DIR}/images',exist_ok=True)
    for f,lab,cm,fn,lv in((Ma,('relative ' if kind=='rotor' else '')+'Mach','turbo','mach',np.linspace(0,np.ceil(Ma.max()*10)/10+0.1,37)),(p/PSI,'static pressure [psia]','viridis','pressure',np.linspace(p.min()/PSI,p.max()/PSI,40))):
        fig,ax=plt.subplots(figsize=(11,9)); cs=ax.tricontourf(tri,cp3(f),levels=lv,cmap=cm,extend='both')
        for k in(-1,0,1): ax.add_patch(Polygon(poly+[0,k*pitch],closed=True,fc='0.55',ec='k',lw=0.6,zorder=5))
        ax.set_aspect('equal'); ax.set_xlim(x.min()-0.5,x.max()+0.5); ax.set_ylim(y.min()-pitch*0.6,y.max()+pitch*0.6); ax.set_xlabel('x [mm]'); ax.set_ylabel('y [mm]')
        ax.set_title(f'Stage {N} {kind} {lab} (steady, p2={tag})'); fig.colorbar(cs,ax=ax,shrink=0.7).set_label(lab); fig.tight_layout(); fig.savefig(f'{ST_DIR}/images/stage{N}_{kind}_{fn}.png',dpi=100); plt.close(fig)
    return float(Ma.max()),int((Ma>1).sum())
def final(tag):
    nc,rc=f'{CS}/nozzle_{tag}',f'{CS}/rotor_{tag}'
    Mn,nsn=imgs(nc,PN,np.loadtxt(f'{SD}/out/nozzle.csv',delimiter=',',skiprows=1),'nozzle',tag); Mr,nsr=imgs(rc,PR,np.loadtxt(f'{SD}/out/rotor.csv',delimiter=',',skiprows=1),'rotor',tag)
    n1=station(nc,PN,X1,'nozzle'); n2=station(nc,PN,X2,'nozzle'); r3=station(rc,PR,X3,'rotor'); ri=rotor_inlet(n2)
    mn=mdot(nc)[1]; mr=mdot(rc)[1]
    fs=sorted(glob.glob(f'{rc}/postProcessing/forces/*/force*.dat'),key=lambda f:float(f.split('/')[-2])); row=None
    for ln in open(fs[-1]):
        if ln.startswith('#') or not ln.strip(): continue
        row=[float(v) for v in re.sub(r'[()]',' ',ln).split()]
    Fx=(row[1]+row[4])/TH; Fy=(row[2]+row[5])/TH; work=Fy*UB/mr
    ts=work/(CP*T0IN*(1-(r3['p_Pa']/P0IN)**0.2857)); dhn=CP*(n1['T_K']-n2['T_K']); dhr=CP*(n2['T_K']-r3['T_K'])
    res={'stage':N,'p2_matched_psia':float(tag[1:]),'p2_design_psia':P2D/PSI,'mdot_nozzle_kg_s_m':mn,'mdot_rotor_kg_s_m':mr,'stage_mdot_21x_kg_s_m':21*mn,'mismatch_pct':100*(21*mn/(25*mr)-1),
      'meanline_mdot_21x':21*C_['mp_nozzle_meanline'],'nozzle_station1':n1,'nozzle_station2':n2,'rotor_inlet_relative':ri,
      'incidence_deg':ri['angle_rel_deg']-C_['beta2_deg'],'beta2_metal_deg':C_['beta2_deg'],'rotor_station3':r3,
      'reaction_enthalpy':dhr/(dhn+dhr),'reaction_pressure':(n2['p_Pa']-r3['p_Pa'])/(n1['p_Pa']-r3['p_Pa']),
      'max_Mach_nozzle_abs':Mn,'max_Mach_rotor_rel':Mr,'supersonic_cells':{'nozzle':nsn,'rotor':nsr},
      'p0_loss_nozzle_pct_of_p01':100*(1-n2['p0_Pa']/P0IN),'p0_loss_rotor_pct_of_p0rel':100*(1-r3['p0_Pa']/ri['p0_rel']),'nozzle_p0_in_cfd_vs_bc_Pa':[n1['p0_Pa'],P0IN],
      'Fy_N_m':Fy,'Fx_N_m':Fx,'work_kJ_kg':work/1e3,'meanline_work_kJ_kg':C_['meanline']['work']/1e3,'work_from_T0_drop_kJ_kg':CP*(T0IN-r3['T0_abs_K'])/1e3,'eta_ts':ts,
      'cfd_exit_abs':{'p0_Pa':r3['p0_abs_Pa'],'T0_K':r3['T0_abs_K'],'angle_deg':r3['angle_abs_deg'],'speed':r3['speed_abs'],'Mach':r3['Mach_abs']},
      'next_stage_assumed_inlet':C_['next_stage_assumed_inlet'],'meanline_alpha3_deg':C_['meanline']['alpha3'],
      'geometry':{'nozzle_inlet_metal_deg':D['metal_angles_deg']['nozzle_in'],'nozzle_exit_metal_deg':D['metal_angles_deg']['nozzle_exit'],'rotor_inlet_metal_deg':D['metal_angles_deg']['rotor_in'],'rotor_exit_metal_deg':D['metal_angles_deg']['rotor_exit'],'rotor_throat_mm':D['throat_mm']['rotor_measured'],'rotor_o_over_s':D['o_over_s_rotor'],'nozzle_throat_mm':D['throat_mm']['nozzle_measured'],'tmax':D['tmax_frac']}}
    json.dump(res,open(f'{SD}/results.json','w'),indent=2); log('final done'); return res
if __name__=='__main__':
    log('start stage',N)
    best,evs=match()
    tag=best['tag']
    with ThreadPoolExecutor(2) as ex: log('polish',list(ex.map(lambda c:run(f'{CS}/{c}_{tag}',3000,1e-5),['nozzle','rotor'])))
    res=final(tag); res['matching_evals']=[(e['p2_psia'],round(e['mismatch_pct'],2)) for e in sorted(evs,key=lambda e:e['p2_psia'])]; json.dump(res,open(f'{SD}/results.json','w'),indent=2)
