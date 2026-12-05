#!/usr/bin/env python3
"""Generate gmsh .geo (mm units) for ONE outlet-stator vane passage, periodic in y.
Periodic boundaries = camber line shifted by -/+ pitch/2 (straight upstream,
straight at exit camber angle downstream). Usage: make_geo.py LC BW NL"""
import json, numpy as np, sys
G='/home/labyoga0/src/reaction-turbine-mvp/geometry/out/'
d=np.loadtxt(G+'outlet_stator.csv',delimiter=',',skiprows=1)
pitch=json.load(open(G+'design.json'))['pitch_mm']['outlet_stator']
X_IN,X_OUT=14.1,37.25
LC=float(sys.argv[1]); BW=float(sys.argv[2]); NL=int(sys.argv[3])
imax=int(d[:,0].argmax())            # first pressure-side point (TE bottom)
suc=d[:imax]; prs=np.vstack([d[imax:],d[:1]])[::-1]   # both LE->TE
def resamp(c,n=200):
    s=np.r_[0,np.cumsum(np.hypot(*np.diff(c,axis=0).T))];s/=s[-1]
    t=np.linspace(0,1,n);return np.c_[np.interp(t,s,c[:,0]),np.interp(t,s,c[:,1])]
cam=0.5*(resamp(suc)+resamp(prs))
tang=cam[-1]-cam[-15]; ang=np.arctan2(tang[1],tang[0])
t0=cam[14]-cam[0]; ang0=np.arctan2(t0[1],t0[0]); print('camber inlet angle deg',np.degrees(ang0),file=sys.stderr)
print('camber exit angle deg',np.degrees(ang),'pitch',pitch,file=sys.stderr)
cam=cam[np.r_[np.arange(0,len(cam),8),len(cam)-1]]
low=[(x,cam[0,1]-pitch/2+(x-cam[0,0])*np.tan(ang0)) for x in np.linspace(X_IN,cam[0,0]-1.0,5)]
low+=[(x,y-pitch/2) for x,y in cam[1:]]
xe,ye=cam[-1]
low+=[(x,ye-pitch/2+(x-xe)*np.tan(ang)) for x in np.linspace(xe+1.5,X_OUT,5)]
low=np.array(low); assert np.all(np.diff(low[:,0])>0)
up=low+np.array([0,pitch])
o=[];n=[0]
def P(x,y,lc):
    n[0]+=1;o.append(f'Point({n[0]})={{{x:.6f},{y:.6f},0,{lc}}};');return n[0]
lp=[P(x,y,LC) for x,y in low]; upp=[P(x,y,LC) for x,y in up]
sp=[P(x,y,0.05) for x,y in d[:-1]]
S=lambda i:sp[i]
o.append('Spline(1)={%s};'%','.join(map(str,lp)))
o.append('Spline(2)={%s};'%','.join(map(str,upp)))
o.append(f'Line(3)={{{lp[0]},{upp[0]}}};')
o.append(f'Line(4)={{{lp[-1]},{upp[-1]}}};')
o.append('Spline(5)={%s};'%','.join(str(S(i)) for i in range(0,imax)))
o.append(f'Line(7)={{{S(imax-1)},{S(imax)}}};')
o.append('Spline(6)={%s};'%','.join([str(S(i)) for i in range(imax,len(sp))]+[str(S(0))]))
o+=['Curve Loop(1)={1,4,-2,-3};','Curve Loop(2)={5,7,6};','Plane Surface(1)={1,2};']
o.append('Periodic Curve{2}={1} Translate{0,%.8f,0};'%pitch)
o.append('Field[1]=Distance; Field[1].CurvesList={5,6,7}; Field[1].Sampling=400;')
o.append(f'Field[2]=Threshold; Field[2].InField=1; Field[2].SizeMin=0.08; Field[2].SizeMax={LC*0.8}; Field[2].DistMin=0.1; Field[2].DistMax=2.0;')
o.append(f'Field[3]=Box; Field[3].VIn={LC*0.6}; Field[3].VOut={LC}; Field[3].XMin=19.5; Field[3].XMax=33; Field[3].YMin=-30; Field[3].YMax=40; Field[3].Thickness=2.5;')
o.append(f'Field[4]=Distance; Field[4].PointsList={{{S(imax-1)},{S(imax)}}};')
o.append(f'Field[5]=Threshold; Field[5].InField=4; Field[5].SizeMin=0.07; Field[5].SizeMax={LC}; Field[5].DistMin=0.3; Field[5].DistMax=5;')
th=BW*((1.2**NL-1)/0.2)
o.append(f'Field[6]=BoundaryLayer; Field[6].CurvesList={{5,6,7}}; Field[6].PointsList={{{S(0)},{S(imax-1)},{S(imax)}}}; Field[6].Quads=1; Field[6].hwall_n={BW}; Field[6].ratio=1.2; Field[6].thickness={th}; Field[6].AnisoMax=10; Field[6].IntersectMetrics=0;')
o.append('Field[7]=Min; Field[7].FieldsList={2,3,5};')
o+=['BoundaryLayer Field=6;','Background Field=7;',
 'Mesh.MeshSizeExtendFromBoundary=0; Mesh.MeshSizeFromPoints=0; Mesh.MeshSizeFromCurvature=0;',
 'Mesh.Algorithm=8; Mesh.RecombineAll=1; Mesh.RecombinationAlgorithm=3; Mesh.SubdivisionAlgorithm=0;',
 'Mesh.MshFileVersion=2.2;',
 'out[]=Extrude{0,0,1}{Surface{1}; Layers{1}; Recombine;};',
 'Physical Surface("lower")={out[2]};','Physical Surface("outlet")={out[3]};','Physical Surface("upper")={out[4]};',
 'Physical Surface("inlet")={out[5]};','Physical Surface("vane")={out[6],out[7],out[8]};',
 'Physical Surface("front")={1};','Physical Surface("back")={out[0]};','Physical Volume("fluid")={out[1]};']
print('\n'.join(o))
