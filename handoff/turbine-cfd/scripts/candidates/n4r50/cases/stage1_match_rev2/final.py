#!/usr/bin/env python3
"""Matched-point report: usage final.py <tag> -> results.json + images in nozzle_<tag>/images, rotor_<tag>/images"""
import sys,os,json,re,glob,numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.tri as mtri
from matplotlib.patches import Polygon
import match as m
tag=sys.argv[1]; nc,rc=f'{m.HERE}/nozzle_{tag}',f'{m.HERE}/rotor_{tag}'; O='/home/labyoga0/src/reaction-turbine-mvp/candidates/n4r50/rev2/out/'
G,cp_,R,UB,PSI=m.G,m.CP,m.R,m.UB,m.PSI
def imgs(case,pitch,poly,xl,yl,rel):
    C,p,Tk,U=m.fields(case,pitch); x,y=C[:,0],C[:,1]; sp=np.hypot(U[:,0],U[:,1]); Ma=sp/np.sqrt(1.4*R*Tk)
    cp3=lambda f:np.concatenate([f,f,f]); X=cp3(x); Y=np.concatenate([y-pitch,y,y+pitch]); tri=mtri.Triangulation(X,Y); tt=tri.triangles
    ed=np.max([np.hypot(X[tt[:,i]]-X[tt[:,(i+1)%3]],Y[tt[:,i]]-Y[tt[:,(i+1)%3]]) for i in range(3)],axis=0); tri.set_mask(ed>0.7)
    os.makedirs(f'{case}/images',exist_ok=True)
    for f,lab,cm,fn,lv in((Ma,('relative ' if rel else '')+'Mach','turbo','mach.png',np.linspace(0,np.ceil(Ma.max()*10)/10+0.1,37)),(p/PSI,'static pressure [psia]','viridis','pressure.png',np.linspace(p.min()/PSI,p.max()/PSI,40))):
        fig,ax=plt.subplots(figsize=(11,9)); cs=ax.tricontourf(tri,cp3(f),levels=lv,cmap=cm,extend='both')
        for k in(-1,0,1): ax.add_patch(Polygon(poly+[0,k*pitch],closed=True,fc='0.55',ec='k',lw=0.6,zorder=5))
        ax.set_aspect('equal'); ax.set_xlim(*xl); ax.set_ylim(*yl); ax.set_xlabel('x [mm]'); ax.set_ylabel('y [mm]')
        ax.set_title(f'{lab} ({"rotor, relative frame" if rel else "nozzle"}, steady, p2={tag})'); fig.colorbar(cs,ax=ax,shrink=0.7).set_label(lab); fig.tight_layout(); fig.savefig(f'{case}/images/{fn}',dpi=110); plt.close(fig)
    return float(Ma.max()),int((Ma>1).sum()),int(len(Ma))
for c in(nc,rc):
    if not os.path.exists(f'{c}/{m.latest(c)}/C'): m.sh('postProcess -latestTime -func writeCellCentres',c,'log.cc')
Mn,nsn,_=imgs(nc,m.PN,np.loadtxt(O+'nozzle.csv',delimiter=',',skiprows=1),(-8,18.1),(-8,16.5),False)
Mr,nsr,_=imgs(rc,m.PR,np.loadtxt(O+'rotor.csv',delimiter=',',skiprows=1),(3.1,27.3),(-31,10),True)
n1=m.station(nc,m.PN,-2.0,'nozzle'); n2=m.station(nc,m.PN,m.X2,'nozzle')
r2=m.station(rc,m.PR,m.X2,'rotor'); r3=m.station(rc,m.PR,m.X3,'rotor'); ri=m.rotor_inlet(n2)
mn=m.mdot(nc)[1]; mr=m.mdot(rc)[1]; mrin=m.mdot(rc)[0]
# forces
fs=sorted(glob.glob(f'{rc}/postProcessing/forces/*/force*.dat'),key=lambda f:float(f.split('/')[-2])); row=None
for ln in open(fs[-1]):
    if ln.startswith('#') or not ln.strip(): continue
    row=[float(v) for v in re.sub(r'[()]',' ',ln).split()]
Fx=(row[1]+row[4])/m.TH; Fy=(row[2]+row[5])/m.TH
work=Fy*m.UB/mr   # J/kg  (Fy per m span / mdot per m span per blade)
p01,T01,p3=1307936.0,293.0,690079.0
ts=work/(cp_*T01*(1-(r3['p_Pa']/p01)**0.2857)); ts_bc=work/(cp_*T01*(1-(p3/p01)**0.2857))
dh_n=cp_*(n1['T_K']-n2['T_K']); dh_r=cp_*(n2['T_K']-r3['T_K']); 
res={'tag':tag,'p2_bc_psia':float(tag[1:]) if tag.startswith('p') else None,'design_p2_psia':139.82,
 'mdot_per_passage_kg_s_m':{'nozzle':mn,'rotor':mr,'rotor_inlet':mrin},'matched_total_kg_s_m':{'21x_nozzle':21*mn,'25x_rotor':25*mr,'mismatch_pct':100*(21*mn/(25*mr)-1),'meanline_134.1':134.1},
 'nozzle_station1_x-2mm':n1,'nozzle_station2_abs':{'p_psia':n2['p_psia'],'Mach':n2['Mach'],'speed':n2['speed'],'angle_deg':n2['angle_deg'],'T_K':n2['T_K'],'p0_Pa':n2['p0_Pa'],'T0_K':n2['T0_K']},
 'rotor_inlet_relative_from_nozzle_station2':{**{k:v for k,v in ri.items()},'design_beta2_deg':33.53,'incidence_deg_flow_minus_metal':ri['angle_rel_deg']-33.53},
 'rotor_station2_in_rotor_domain':r2,'rotor_station3':r3,
 'static_pressure_drop_Pa':{'nozzle_(station1-station2)':n1['p_Pa']-n2['p_Pa'],'rotor_(station2_nozzle-station3_rotor)':n2['p_Pa']-r3['p_Pa'],'rotor_p3_rotor_domain_psia':r3['p_psia']},
 'degree_of_reaction':{'enthalpy_based':dh_r/(dh_n+dh_r),'pressure_drop_based':(n2['p_Pa']-r3['p_Pa'])/(n1['p_Pa']-r3['p_Pa']),'dh_nozzle_J_kg':dh_n,'dh_rotor_J_kg':dh_r},
 'max_Mach':{'nozzle_abs':Mn,'rotor_rel':Mr,'cells_supersonic_nozzle':nsn,'cells_supersonic_rotor':nsr},
 'total_pressure_loss':{'nozzle_Pa':p01-n2['p0_Pa'],'nozzle_pct_of_p01':100*(1-n2['p0_Pa']/p01),'nozzle_pct_of_dynamic(p01-p2)':100*(p01-n2['p0_Pa'])/(p01-n2['p_Pa']),
   'rotor_rel_Pa':ri['p0_rel']-r3['p0_Pa'],'rotor_pct_of_p0rel_in':100*(1-r3['p0_Pa']/ri['p0_rel']),'rotor_pct_of_(p0rel_in-p3)':100*(ri['p0_rel']-r3['p0_Pa'])/(ri['p0_rel']-r3['p_Pa'])},
 'forces_per_m_span_N':{'Fy_tangential':Fy,'Fx_axial':Fx,'meanline_Fy':1399.7},
 'stage_work_kJ_kg':work/1e3,'meanline_work_kJ_kg':39.19,'stage_work_from_Euler_kJ_kg':(UB*(r2['Uy_abs']*0+ (r3['Uy_abs']*-1+ (ri['speed_rel']*np.sin(np.radians(ri['angle_rel_deg']))+UB))))/1e3 if False else None,
 'efficiency_total_to_static':{'using_rotor_station3_p':ts,'using_p3_bc':ts_bc},
 'rotor_total_state_exit_abs':{'p0_abs_Pa':r3['p0_abs_Pa'],'T0_abs_K':r3['T0_abs_K'],'T0_drop_K':293-r3['T0_abs_K'],'work_from_T0_drop_kJ_kg':cp_*(293-r3['T0_abs_K'])/1e3}}
json.dump(res,open(f'{m.HERE}/results.json','w'),indent=2); print(json.dumps(res,indent=1))
