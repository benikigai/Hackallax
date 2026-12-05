#!/usr/bin/env python3
"""gmsh .geo (mm) for ONE rotor passage. Periodic curves = camber line -/+ pitch/2,
extended straight along the camber end tangents (+60 up, -60 down) up/downstream.
Usage: make_geo.py LC BW NL"""
import json, numpy as np, sys
from matplotlib.path import Path
G='/home/labyoga0/src/reaction-turbine-mvp/geometry/out/'
d=np.loadtxt(G+'rotor.csv',delimiter=',',skiprows=1)
pitch=json.load(open(G+'design.json'))['pitch_mm']['rotor']
LE,TE=float(d[:,0].min()),float(d[:,0].max())
X_IN,X_OUT=LE-6.0,TE+7.0
LC=float(sys.argv[1]); BW=float(sys.argv[2]); NL=int(sys.argv[3])
ite=int(d[:,0].argmax())          # lower side d[0..ite] LE->TE ; upper d[ite+1..] TE->LE
low_s=d[:ite+1]; up_s=d[ite+1:][::-1]
def resamp(c,n=200):
    s=np.r_[0,np.cumsum(np.hypot(*np.diff(c,axis=0).T))];s/=s[-1]
    t=np.linspace(0,1,n);return np.c_[np.interp(t,s,c[:,0]),np.interp(t,s,c[:,1])]
cam=0.5*(resamp(low_s)+resamp(up_s))
a_in=np.arctan2(*(cam[5]-cam[0])[::-1]); a_out=np.arctan2(*(cam[-1]-cam[-6])[::-1])
print('camber tangent deg in/out',np.degrees(a_in),np.degrees(a_out),file=sys.stderr)
cam=cam[np.r_[np.arange(0,len(cam),8),len(cam)-1]]
x0,y0=cam[0]; xe,ye=cam[-1]
pts=[(x,y0+(x-x0)*np.tan(a_in)) for x in np.linspace(X_IN,x0-1.0,6)]
pts+=[tuple(p) for p in cam]
pts+=[(x,ye+(x-xe)*np.tan(a_out)) for x in np.linspace(xe+1.0,X_OUT,6)]
mid=np.array(pts); assert np.all(np.diff(mid[:,0])>0)
low=mid-[0,pitch/2]; up=low+[0,pitch]
bl=Path(np.vstack([d,d[:1]]))
for k in (-1,0,1):
    dd=np.min(np.hypot(*(low[:,None,:]-(d+[0,k*pitch])[None]).transpose(2,0,1)),axis=1)
    print('min dist lower curve to blade shifted',k,dd.min(),file=sys.stderr)
for c in (low,up): assert not bl.contains_points(c).any()
o=[];n=[0]
def P(x,y,lc):
    n[0]+=1;o.append(f'Point({n[0]})={{{x:.6f},{y:.6f},0,{lc}}};');return n[0]
lp=[P(x,y,LC) for x,y in low]; upp=[P(x,y,LC) for x,y in up]
sp=[P(x,y,0.05) for x,y in d]
S=lambda i:sp[i]; N=len(d)
o.append('Spline(1)={%s};'%','.join(map(str,lp)))
o.append('Spline(2)={%s};'%','.join(map(str,upp)))
o.append(f'Line(3)={{{lp[0]},{upp[0]}}};')
o.append(f'Line(4)={{{lp[-1]},{upp[-1]}}};')
# small fillets (r~0.1 mm) at the two lower LE/TE corners avoid BL fan cells (bad checkMesh)
def U(v): return v/np.hypot(*v)
r=0.2
pa1=d[0]+r*U(d[N-1]-d[0]); pm1=d[0]+0.35*((pa1+d[1])/2-d[0])
pa2=d[ite]+r*U(d[ite+1]-d[ite]); pm2=d[ite]+0.35*((pa2+d[ite-1])/2-d[ite])
Pa1=P(*pa1,0.05);Pm1=P(*pm1,0.05);Pa2=P(*pa2,0.05);Pm2=P(*pm2,0.05)
o.append('Spline(5)={%s};'%','.join(str(S(i)) for i in range(1,ite)))
o.append(f'Spline(10)={{{S(ite-1)},{Pm2},{Pa2}}};')
o.append(f'Line(7)={{{Pa2},{S(ite+1)}}};')
o.append('Spline(6)={%s};'%','.join(str(S(i)) for i in range(ite+1,N)))
o.append(f'Line(8)={{{S(N-1)},{Pa1}}};')
o.append(f'Spline(9)={{{Pa1},{Pm1},{S(1)}}};')
o+=['Curve Loop(1)={1,4,-2,-3};','Curve Loop(2)={5,10,7,6,8,9};','Plane Surface(1)={1,2};']
o.append('Periodic Curve{2}={1} Translate{0,%.8f,0};'%pitch)
o.append('Field[1]=Distance; Field[1].CurvesList={5,6,7,8,9,10}; Field[1].Sampling=500;')
o.append(f'Field[2]=Threshold; Field[2].InField=1; Field[2].SizeMin=0.07; Field[2].SizeMax={LC*0.8}; Field[2].DistMin=0.1; Field[2].DistMax=1.5;')
o.append(f'Field[3]=Box; Field[3].VIn={LC*0.6}; Field[3].VOut={LC}; Field[3].XMin={LE-1}; Field[3].XMax={TE+5}; Field[3].YMin=-40; Field[3].YMax=40; Field[3].Thickness=3;')
o.append(f'Field[4]=Distance; Field[4].PointsList={{{Pa2},{S(ite+1)},{Pa1},{S(N-1)}}};')
o.append(f'Field[5]=Threshold; Field[5].InField=4; Field[5].SizeMin=0.07; Field[5].SizeMax={LC}; Field[5].DistMin=0.3; Field[5].DistMax=4;')
import os
FAN=''
th=BW*((1.2**NL-1)/0.2)
o.append(f'Field[6]=BoundaryLayer; Field[6].CurvesList={{5,6,7,8,9,10}}; Field[6].PointsList={{{FAN}}}; Field[6].Quads=1; Field[6].hwall_n={BW}; Field[6].ratio=1.2; Field[6].thickness={th}; Field[6].AnisoMax=10; Field[6].IntersectMetrics=0;')
o.append('Field[7]=Min; Field[7].FieldsList={2,3,5};')
o+=['BoundaryLayer Field=6;','Background Field=7;',
 'Mesh.MeshSizeExtendFromBoundary=0; Mesh.MeshSizeFromPoints=0; Mesh.MeshSizeFromCurvature=0;',
 'Mesh.Algorithm=8; Mesh.RecombineAll=1; Mesh.RecombinationAlgorithm=3; Mesh.SubdivisionAlgorithm=0;',
 'Mesh.MshFileVersion=2.2;',
 'out[]=Extrude{0,0,1}{Surface{1}; Layers{1}; Recombine;};',
 'Physical Surface("lower")={out[2]};','Physical Surface("outlet")={out[3]};','Physical Surface("upper")={out[4]};',
 'Physical Surface("inlet")={out[5]};','Physical Surface("blade")={out[6],out[7],out[8],out[9],out[10],out[11]};',
 'Physical Surface("front")={1};','Physical Surface("back")={out[0]};','Physical Volume("fluid")={out[1]};']
print('\n'.join(o))
