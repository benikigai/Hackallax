#!/usr/bin/env python3
"""Post-process final time: contour images, mesh image, station-2 averages, results.json"""
import sys, os, json, re, subprocess, numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib.tri as mtri
from matplotlib.path import Path
from matplotlib.patches import Polygon
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import foamio
case=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
T=sys.argv[1]; td=f'{case}/{T}'
G='/home/labyoga0/src/reaction-turbine-mvp/geometry/out/'
design=json.load(open(G+'design.json')); pitch=design['pitch_mm']['nozzle']
vane=np.loadtxt(G+'nozzle.csv',delimiter=',',skiprows=1)
R,gam,PSI=287.0,1.4,6894.757
C=foamio.read_field(f'{td}/C')*1e3                    # mm
p=foamio.read_field(f'{td}/p'); Tk=foamio.read_field(f'{td}/T'); U=foamio.read_field(f'{td}/U')
x,y=C[:,0],C[:,1]; speed=np.hypot(U[:,0],U[:,1]); a=np.sqrt(gam*R*Tk); Ma=speed/a; rho=p/(R*Tk)
# ---- three passages
cp=lambda f:np.concatenate([f,f,f])
X=cp(x); Y=np.concatenate([y-pitch,y,y+pitch])
tri=mtri.Triangulation(X,Y)
tt=tri.triangles; ed=np.max([np.hypot(X[tt[:,i]]-X[tt[:,(i+1)%3]],Y[tt[:,i]]-Y[tt[:,(i+1)%3]]) for i in range(3)],axis=0)
tri.set_mask(ed>0.7)
def img(f,name,label,cmap,levels,fname):
    fig,ax=plt.subplots(figsize=(10,13))
    cs=ax.tricontourf(tri,cp(f),levels=levels,cmap=cmap,extend='both')
    for k in (-1,0,1): ax.add_patch(Polygon(vane+[0,k*pitch],closed=True,fc='0.55',ec='k',lw=0.6,zorder=5))
    ax.set_aspect('equal'); ax.set_xlim(-4,18.1); ax.set_ylim(-9,31)
    ax.set_xlabel('x [mm]'); ax.set_ylabel('y [mm]'); ax.set_title(f'{label}  (t = {T} s, solution repeated at ±1 pitch)')
    cb=fig.colorbar(cs,ax=ax,shrink=0.6,pad=0.02); cb.set_label(label)
    fig.tight_layout(); fig.savefig(f'{case}/images/{fname}',dpi=110); plt.close(fig)
os.makedirs(f'{case}/images',exist_ok=True)
img(Ma,'Ma','Mach number','turbo',np.linspace(0,max(1.8,np.ceil(Ma.max()*10)/10),37),'mach.png')
img(p/PSI,'p','static pressure [psia]','viridis',np.linspace(max(0,p.min()/PSI),p.max()/PSI,40),'pressure.png')
img(speed,'U','speed [m/s]','plasma',np.linspace(0,max(500,speed.max()),41),'velocity.png')
subprocess.run(['python3',f'{case}/scripts/plot_mesh.py',case,f'{case}/images/mesh.png'])
# ---- station 2 line x = 10.116 mm
X2=design['stations_x_mm']['2']
B=foamio.read_boundary(case); P=foamio.read_points(case)*1e3; F=foamio.read_faces(case)
n,s=B['cycLower']; fc=np.array([P[F[i]].mean(0) for i in range(s,s+n)]); o=np.argsort(fc[:,0])
ylo=np.interp(X2,fc[o,0],fc[o,1])
ys=np.linspace(ylo,ylo+pitch,1201)[1:-1]; ym=0.5*(ys[1:]+ys[:-1]); 
ysm=0.5*(ys[1:]+ys[:-1]); ys=ysm; dy=(pitch)/1200.0
def samp(f):
    return np.asarray(mtri.LinearTriInterpolator(tri,cp(f))(np.full_like(ys,X2),ys))
sp_,sT,sUx,sUy=samp(p),samp(Tk),samp(U[:,0]),samp(U[:,1])
ok=~(np.isnan(sp_)|np.isnan(sT)|np.isnan(sUx)); 
sp_,sT,sUx,sUy,ysok=sp_[ok],sT[ok],sUx[ok],sUy[ok],ys[ok]
srho=sp_/(R*sT); w=srho*sUx; w/=w.sum()                # mass-flux weights (rho*Ux dy)
sM=np.hypot(sUx,sUy)/np.sqrt(gam*R*sT); sp0=sp_*(1+0.5*(gam-1)*sM**2)**(gam/(gam-1))
av=lambda f:float((w*f).sum())
st={'p_Pa':av(sp_),'p_psia':av(sp_)/PSI,'T_K':av(sT),'Mach':av(sM),'speed_m_s':av(np.hypot(sUx,sUy)),
    'Ux_m_s':av(sUx),'Uy_m_s':av(sUy),
    'flow_angle_deg_from_avg_components':float(np.degrees(np.arctan2(av(sUy),av(sUx)))),
    'flow_angle_deg_mass_avg_of_local':av(np.degrees(np.arctan2(sUy,sUx))),
    'p0_Pa':av(sp0),'p0_psia':av(sp0)/PSI,'n_samples':int(ok.sum()),'line_coverage_fraction':float(ok.mean()),
    'local_angle_min_max_deg':[float(np.degrees(np.arctan2(sUy,sUx)).min()),float(np.degrees(np.arctan2(sUy,sUx)).max())],
    'local_Mach_min_max':[float(sM.min()),float(sM.max())]}
fig,ax=plt.subplots(1,3,figsize=(13,3.6))
for a_,f,l in zip(ax,(sM,sp_/PSI,np.degrees(np.arctan2(sUy,sUx))),('Mach','p [psia]','flow angle [deg]')):
    a_.plot(ysok-ylo,f); a_.set_xlabel('y - y_lower [mm]'); a_.set_ylabel(l); a_.grid(alpha=.3)
fig.suptitle('station 2 (x=%.3f mm) profile'%X2); fig.tight_layout(); fig.savefig(f'{case}/images/station2_profile.png',dpi=100)
# ---- mass flow histories (per metre span; domain is 1 mm thick)
def hist(n):
    import glob
    ds=sorted(glob.glob(f'{case}/postProcessing/{n}/*/surfaceFieldValue.dat'),key=lambda f:float(f.split('/')[-2]))
    d=np.vstack([np.loadtxt(f,comments='#') for f in ds]); d=d[np.unique(d[:,0],return_index=True)[1]]; return d[:,0],d[:,1]/1e-3
ti,mi=hist('inletFlow'); to,mo=hist('outletFlow')
def tail(t,m,fr):
    k=t>=t[-1]*(1-fr); return {'mean':float(abs(m[k]).mean()),'min':float(abs(m[k]).min()),'max':float(abs(m[k]).max())}
mass={'window':'last 20 pct of run (t >= %.3e s)'%(ti[-1]*0.8),'inlet_kg_s_per_m':tail(ti,mi,0.2),'outlet_kg_s_per_m':tail(to,mo,0.2),
      'inlet_last10pct':tail(ti,mi,0.1),'outlet_last10pct':tail(to,mo,0.1),'expected_kg_s_per_m':7.667,
      'full_annulus_implied_kg_s':tail(to,mo,0.2)['mean']*0.005*17,'full_annulus_design_kg_s':design['mass_flow_kg_s']}
fig,ax=plt.subplots(figsize=(7,4)); ax.plot(ti*1e3,abs(mi),label='inlet'); ax.plot(to*1e3,abs(mo),label='outlet'); ax.axhline(7.667,c='k',ls='--',lw=.7,label='design 7.667')
ax.set_xlabel('t [ms]'); ax.set_ylabel('mass flow [kg/s per m span]'); ax.legend(); ax.grid(alpha=.3); fig.tight_layout(); fig.savefig(f'{case}/images/massflow_history.png',dpi=100)
# ---- misc
chk=open(f'{case}/log.checkMesh').read()
ncell=int(re.search(r'cells:\s+(\d+)',chk).group(1)); ok_mesh='Mesh OK' in chk
no=re.search(r'non-orthogonality Max: ([\d.]+) average: ([\d.]+)',chk); sk=re.search(r'Max skewness = ([\d.]+)',chk); ar=re.search(r'Max aspect ratio = ([\d.]+)',chk)
wall=float(open(f'{case}/wallclock_s.txt').read()) if os.path.exists(f'{case}/wallclock_s.txt') else None
res={'cells':ncell,'checkMesh':{'result':'Mesh OK' if ok_mesh else 'FAILED','max_non_orthogonality_deg':float(no.group(1)),'avg_non_orthogonality_deg':float(no.group(2)),
     'max_skewness':float(sk.group(1)),'max_aspect_ratio':float(ar.group(1)),'cyclic_pair':'cycLower/cycUpper matched (translational, 8.4638 mm)'},
     'meshing':'gmsh 4.14 (periodic mid-passage curves = camber +/- pitch/2, quad boundary layer on vane) -> gmshToFoam -> createPatch (cyclic)',
     'turbulence_model':open(f'{case}/constant/momentumTransport').read().split('model')[1].split(';')[0].strip() if 'RAS' in open(f'{case}/constant/momentumTransport').read() else 'laminar',
     'solver_module':'shockFluid (foamRun -solver shockFluid, Kurganov flux, vanAlbada reconstruction)',
     'end_time_s':float(T),'solver_wall_clock_s':wall,
     'mass_flow':mass,'station2_mass_flux_weighted_averages':st,
     'station2_expected':{'p_psia':design['p2_psia'],'T_K':design['T2_K'],'Mach':design['M2'],'speed_m_s':design['c2_m_s'],'Ux_m_s':design['c2x_m_s'],'Uy_m_s':design['c2y_m_s'],'angle_deg':float(np.degrees(np.arctan2(design['c2y_m_s'],design['c2x_m_s'])))},
     'field_extrema':{'Ma_max':float(Ma.max()),'p_min_psia':float(p.min()/PSI),'p_max_psia':float(p.max()/PSI),'T_min_K':float(Tk.min()),'T_max_K':float(Tk.max())}}
json.dump(res,open(f'{case}/results.json','w'),indent=2); print(json.dumps(res,indent=2))
