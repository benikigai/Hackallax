#!/usr/bin/env python3
"""Post-process final time of the relative-frame rotor cascade: images, station averages, forces, results.json"""
import sys, os, json, re, numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib.tri as mtri
from matplotlib.patches import Polygon
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import foamio
case=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
T=sys.argv[1]; td=f'{case}/{T}'
G='/home/labyoga0/src/reaction-turbine-mvp/candidates/n4r50/rev2/out/'
design=json.load(open(G+'design.json')); pitch=design['pitch_mm']['rotor']
blade=np.loadtxt(G+'rotor.csv',delimiter=',',skiprows=1)
UB=design['U_m_s']; NB=design['n_blades']['rotor']; SPAN=0.005
R,gam,PSI=287.0,1.4,6894.757
C=foamio.read_field(f'{td}/C')*1e3
p=foamio.read_field(f'{td}/p'); Tk=foamio.read_field(f'{td}/T'); U=foamio.read_field(f'{td}/U')
x,y=C[:,0],C[:,1]; speed=np.hypot(U[:,0],U[:,1]); Ma=speed/np.sqrt(gam*R*Tk)
cp=lambda f:np.concatenate([f,f,f])
X=cp(x); Y=np.concatenate([y-pitch,y,y+pitch])
tri=mtri.Triangulation(X,Y)
tt=tri.triangles; ed=np.max([np.hypot(X[tt[:,i]]-X[tt[:,(i+1)%3]],Y[tt[:,i]]-Y[tt[:,(i+1)%3]]) for i in range(3)],axis=0)
tri.set_mask(ed>0.7)
os.makedirs(f'{case}/images',exist_ok=True)
def img(f,label,cmap,levels,fname):
    fig,ax=plt.subplots(figsize=(11,9))
    cs=ax.tricontourf(tri,cp(f),levels=levels,cmap=cmap,extend='both')
    for k in (-1,0,1): ax.add_patch(Polygon(blade+[0,k*pitch],closed=True,fc='0.55',ec='k',lw=0.6,zorder=5))
    ax.set_aspect('equal'); ax.set_xlim(3.1,27.3); ax.set_ylim(-31,10)
    ax.set_xlabel('x [mm]'); ax.set_ylabel('y [mm]  (rotor moves toward +y)'); ax.set_title(f'{label}, relative frame  (t = {T} s, solution repeated at ±1 pitch)')
    cb=fig.colorbar(cs,ax=ax,shrink=0.6,pad=0.02); cb.set_label(label)
    fig.tight_layout(); fig.savefig(f'{case}/images/{fname}',dpi=110); plt.close(fig)
img(Ma,'relative Mach number','turbo',np.linspace(0,max(1.6,np.ceil(Ma.max()*10)/10),33),'mach.png')
img(p/PSI,'static pressure [psia]','viridis',np.linspace(p.min()/PSI,p.max()/PSI,40),'pressure.png')
img(speed,'relative speed [m/s]','plasma',np.linspace(0,max(500,speed.max()),41),'velocity.png')
os.system(f'python3 {case}/scripts/plot_mesh.py {case} {case}/images/mesh.png')
# ---- stations
B=foamio.read_boundary(case); P=foamio.read_points(case)*1e3; F=foamio.read_faces(case)
n,s=B['cycLower']; fc=np.array([P[F[i]].mean(0) for i in range(s,s+n)]); o=np.argsort(fc[:,0])
def station(X0,absolute=False):
    ylo=np.interp(X0,fc[o,0],fc[o,1])
    e=np.linspace(ylo,ylo+pitch,1601); ys=0.5*(e[1:]+e[:-1])
    samp=lambda f:np.asarray(mtri.LinearTriInterpolator(tri,cp(f))(np.full_like(ys,X0),ys))
    sp,sT,sUx,sUy=samp(p),samp(Tk),samp(U[:,0]),samp(U[:,1])
    ok=~(np.isnan(sp)|np.isnan(sT)|np.isnan(sUx)|np.isnan(sUy))
    sp,sT,sUx,sUy,ysok=sp[ok],sT[ok],sUx[ok],sUy[ok],ys[ok]
    w=sp/(R*sT)*sUx; w/=w.sum()
    sM=np.hypot(sUx,sUy)/np.sqrt(gam*R*sT)
    sp0=sp*(1+0.5*(gam-1)*sM**2)**(gam/(gam-1)); sT0=sT*(1+0.5*(gam-1)*sM**2)
    av=lambda f:float((w*f).sum())
    d={'x_mm':X0,'p_Pa':av(sp),'p_psia':av(sp)/PSI,'T_K':av(sT),'Mach_rel':av(sM),'speed_rel_m_s':av(np.hypot(sUx,sUy)),
       'Ux_rel_m_s':av(sUx),'Uy_rel_m_s':av(sUy),
       'flow_angle_rel_deg_from_avg_components':float(np.degrees(np.arctan2(av(sUy),av(sUx)))),
       'flow_angle_rel_deg_mass_avg_of_local':av(np.degrees(np.arctan2(sUy,sUx))),
       'p0_rel_Pa':av(sp0),'p0_rel_psia':av(sp0)/PSI,'T0_rel_K':av(sT0),
       'n_samples':int(ok.sum()),'line_coverage_fraction':float(ok.mean()),
       'local_angle_rel_min_max_deg':[float(np.degrees(np.arctan2(sUy,sUx)).min()),float(np.degrees(np.arctan2(sUy,sUx)).max())],
       'local_Mach_rel_min_max':[float(sM.min()),float(sM.max())]}
    if absolute:
        cy=sUy+UB; cs=np.hypot(sUx,cy); a=np.sqrt(gam*R*sT)
        d.update({'Uy_abs_m_s':av(cy),'speed_abs_m_s_mass_avg_of_local':av(cs),'speed_abs_m_s_from_avg_components':float(np.hypot(av(sUx),av(cy))),
                  'flow_angle_abs_deg_from_avg_components':float(np.degrees(np.arctan2(av(cy),av(sUx)))),
                  'flow_angle_abs_deg_mass_avg_of_local':av(np.degrees(np.arctan2(cy,sUx))),
                  'Mach_abs_mass_avg_of_local':av(cs/a),'Mach_abs_from_avg_components_and_avg_T':float(np.hypot(av(sUx),av(cy))/np.sqrt(gam*R*av(sT)))})
    return d,(ysok-ylo,sM,sp/PSI,np.degrees(np.arctan2(sUy,sUx)))
X2=design['stations_x_mm']['2']; X3=design['stations_x_mm']['3']
st2,pr2=station(X2); st3,pr3=station(X3,True)
fig,ax=plt.subplots(2,3,figsize=(13,6.5))
for r,(pr,nm) in enumerate(((pr2,'station 2'),(pr3,'station 3'))):
    for a_,f,l in zip(ax[r],pr[1:],('rel. Mach','p [psia]','rel. flow angle [deg]')):
        a_.plot(pr[0],f); a_.set_xlabel('y - y_lower [mm]'); a_.set_ylabel(l); a_.grid(alpha=.3); a_.set_title(nm)
fig.tight_layout(); fig.savefig(f'{case}/images/station_profiles.png',dpi=100); plt.close(fig)
# ---- mass flow histories (per metre span; domain is 1 mm thick)
def hist(nm):
    d=np.loadtxt(f'{case}/postProcessing/{nm}/0/surfaceFieldValue.dat',comments='#'); return d[:,0],d[:,1]/1e-3
ti,mi=hist('inletFlow'); to,mo=hist('outletFlow')
def tail(t,m,fr):
    k=t>=t[-1]-2e-4; a=abs(m[k]); return {'mean':float(a.mean()),'min':float(a.min()),'max':float(a.max()),'std':float(a.std())}
mass={'window':'last 0.2 ms of run (t >= %.3e s)'%(ti[-1]-2e-4),'inlet_kg_s_per_m':tail(ti,mi,0.2),'outlet_kg_s_per_m':tail(to,mo,0.2),
      'design_kg_s_per_m':design['cfd']['rotor_case_relative_frame']['expected_mdot_per_passage_per_m_span_kg_s_m'],
      'inlet_mean_previous_0.2ms':float(abs(mi[(ti>=ti[-1]-4e-4)&(ti<ti[-1]-2e-4)]).mean()),
      'outlet_mean_previous_0.2ms':float(abs(mo[(to>=to[-1]-4e-4)&(to<to[-1]-2e-4)]).mean()),
      'full_rotor_implied_kg_s':tail(to,mo,0.2)['mean']*SPAN*NB}
fig,ax=plt.subplots(figsize=(7,4)); ax.plot(ti*1e3,abs(mi),label='inlet'); ax.plot(to*1e3,abs(mo),label='outlet'); ax.axhline(mass['design_kg_s_per_m'],c='k',ls='--',lw=.7,label='design')
ax.set_xlabel('t [ms]'); ax.set_ylabel('mass flow [kg/s per m span]'); ax.legend(); ax.grid(alpha=.3); fig.tight_layout(); fig.savefig(f'{case}/images/massflow_history.png',dpi=100); plt.close(fig)
# ---- forces on blade (force exerted BY the fluid ON the blade), per metre span (domain is 1 mm thick)
rows=[]
import glob
for ln in open(sorted(glob.glob(f'{case}/postProcessing/forces/*/force*.dat'))[-1]):
    if ln.startswith('#') or not ln.strip(): continue
    rows.append([float(v) for v in re.sub(r'[()]',' ',ln).split()])
fd=np.array(rows); tf=fd[:,0]; k=tf>=tf[-1]-2e-4
# columns: t, pressure xyz, viscous xyz, moments
def comp(c): return fd[:,c]*1e3
Fxp,Fyp=comp(1),comp(2); Fxv,Fyv=comp(4),comp(5); Fx,Fy=Fxp+Fxv,Fyp+Fyv
m=lambda a:float(a[k].mean())
Fy_m=m(Fy)
power=Fy_m*SPAN*NB*UB
forces={'sign_convention':'force exerted by the fluid on the blade; +x axial (downstream), +y tangential = direction of rotor motion; N per metre of span',
        'window':'last 0.2 ms of run','Fx_total_N_per_m':m(Fx),'Fy_total_N_per_m':Fy_m,'Fx_pressure_N_per_m':m(Fxp),'Fy_pressure_N_per_m':m(Fyp),
        'Fx_viscous_N_per_m':m(Fxv),'Fy_viscous_N_per_m':m(Fyv),'Fy_total_std_N_per_m':float(Fy[k].std()),
        'Fy_total_mean_previous_0.2ms_N_per_m':float(Fy[(tf>=tf[-1]-4e-4)&(tf<tf[-1]-2e-4)].mean()),'Fx_total_mean_previous_0.2ms_N_per_m':float(Fx[(tf>=tf[-1]-4e-4)&(tf<tf[-1]-2e-4)].mean()),
        'shaft_power_full_rotor_W_if_span_5mm':power,'power_formula':'Fy_per_m * 0.005 m * 25 blades * U',
        
        'momentum_check_Fy_from_stations_N_per_m':None}
mdot=mass['outlet_kg_s_per_m']['mean']
forces['momentum_check_Fy_from_stations_N_per_m']=float(mdot*(st2['Uy_rel_m_s']-st3['Uy_rel_m_s']))  # -(force on fluid) ; sign: fluid loses +y momentum -> blade gets +y
forces['momentum_check_Fx_from_stations_N_per_m']=float(mdot*(st2['Ux_rel_m_s']-st3['Ux_rel_m_s'])+(st2['p_Pa']-st3['p_Pa'])*pitch*1e-3)
fig,ax=plt.subplots(figsize=(7,4)); ax.plot(tf*1e3,Fy,label='Fy (tangential)'); ax.plot(tf*1e3,Fx,label='Fx (axial)')
ax.set_xlabel('t [ms]'); ax.set_ylabel('force on blade [N per m span]'); ax.legend(); ax.grid(alpha=.3); fig.tight_layout(); fig.savefig(f'{case}/images/force_history.png',dpi=100); plt.close(fig)
# ---- outlet / inlet patch pressure histories
def phist(nm):
    d=np.loadtxt(f'{case}/postProcessing/{nm}/0/surfaceFieldValue.dat',comments='#'); return d[:,0],d[:,1]
tp,po=phist('outletP'); _,pi_=phist('inletP')
kw=tp>=tp[-1]-2e-4; kw2=(tp>=tp[-1]-4e-4)&(tp<tp[-1]-2e-4)
pout={'outlet_p_mean_last0.2ms_Pa':float(po[kw].mean()),'outlet_p_mean_last0.2ms_psia':float(po[kw].mean()/PSI),'outlet_p_min_max_last0.2ms_Pa':[float(po[kw].min()),float(po[kw].max())],
      'outlet_p_mean_previous0.2ms_Pa':float(po[kw2].mean()) if kw2.any() else None,'target_Pa':690079.3,'deviation_pct':float((po[kw].mean()/690079.3-1)*100),
      'inlet_p_static_mean_last0.2ms_Pa':float(pi_[kw].mean())}
fig,ax=plt.subplots(figsize=(7,4)); ax.plot(tp*1e3,po/PSI,label='outlet patch mean p'); ax.axhline(100.09,c='k',ls='--',lw=.7,label='target 100.09')
ax.set_xlabel('t [ms]'); ax.set_ylabel('p [psia]'); ax.legend(); ax.grid(alpha=.3); fig.tight_layout(); fig.savefig(f'{case}/images/outlet_pressure_history.png',dpi=100); plt.close(fig)
im=int(np.argmax(Ma)); mloc={'Ma_rel_max':float(Ma[im]),'at_x_mm':float(x[im]),'at_y_mm':float(y[im])}
nsup=int((Ma>1.0).sum())
# ---- misc
chk=open(f'{case}/log.checkMesh').read()
ncell=int(re.search(r'cells:\s+(\d+)',chk).group(1)); ok_mesh='Mesh OK' in chk
no=re.search(r'non-orthogonality Max: ([\d.]+) average: ([\d.]+)',chk); sk=re.search(r'Max skewness = ([\d.]+)',chk); ar=re.search(r'Max aspect ratio = ([\d.]+)',chk)
wall=float(open(f'{case}/wallclock_s.txt').read()) if os.path.exists(f'{case}/wallclock_s.txt') else None
mt=open(f'{case}/constant/momentumTransport').read()
res={'cells':ncell,'checkMesh':{'result':'Mesh OK' if ok_mesh else 'FAILED','max_non_orthogonality_deg':float(no.group(1)),'avg_non_orthogonality_deg':float(no.group(2)),
     'max_skewness':float(sk.group(1)),'max_aspect_ratio':float(ar.group(1)),'cyclic_pair':'cycLower/cycUpper matched (translational, 6.0067 mm)'},
     'meshing':'gmsh -> gmshToFoam -> createPatch (cyclic); periodic curves = camber line -/+ pitch/2 extended along end tangents; quad boundary layer (first cell 0.08 mm, 3 layers); blade outline used as given (round LE, 0.25 mm flat TE); inlet 7 mm ahead of LE, outlet 10 mm behind TE',
     'turbulence_model':re.search(r'model\s+(\w+)',mt).group(1) if 'RAS' in mt else 'laminar',
     'solver_module':'shockFluid (foamRun -solver shockFluid, Kurganov flux, vanAlbada reconstruction), perfect gas air, relative (blade) frame, no source terms',
     'boundary_conditions':'inlet: totalPressure p0=1011076 Pa, totalTemperature T0=274.64 K, U directionMixed fixing direction (0.8336,0.5524,0) (valueFraction=I-nn, zero normal component, zero-gradient along n), k intensity 5pct, omega mixingLength 0.3 mm; outlet: p waveTransmissive fieldInf=690079 Pa lInf=0.005 m, U/k/omega inletOutlet, T zeroGradient; blade: noSlip, p/T zeroGradient, kqRWallFunction/omegaWallFunction/nutkWallFunction/alphatWallFunction; cyclic pair; empty front/back',
     'end_time_s':float(T),'solver_wall_clock_s':wall,
     'mass_flow':mass,'station2_x10p116mm_mass_flux_weighted_averages':st2,'station3_x19p116mm_mass_flux_weighted_averages':st3,
     'expected_lossy_meanline':design['cfd']['rotor_case_relative_frame'],
     'static_pressure_drop_2_to_3_Pa':st2['p_Pa']-st3['p_Pa'],
     'blade_forces':forces,
     'outlet_pressure':pout,'max_Mach_location':mloc,'cells_with_Ma_rel_gt_1':nsup,'field_extrema':{'Ma_rel_max':float(Ma.max()),'p_min_psia':float(p.min()/PSI),'p_max_psia':float(p.max()/PSI),'T_min_K':float(Tk.min()),'T_max_K':float(Tk.max())}}
json.dump(res,open(f'{case}/results.json','w'),indent=2); print(json.dumps(res,indent=2))
