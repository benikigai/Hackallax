#!/usr/bin/env python3
"""Recalibration of the air-supply model against the measured open-ended dump test (2026-12-05):
15 gal tank 200 -> 120 psig in 30 s, regulator set 125 psig, 25 ft x 6.35 mm ID hose open to atmosphere,
line gauge 120 psig at 30 s.
MODEL (assumed): ideal regulator (outlet = min(tank, set)), smooth-tube Fanno hose 6.35 mm x 7.62 m (Darcy f at
actual Re), plus ONE lumped restriction modelled as an isentropic orifice of effective area Ae with total-pressure
loss (chokes at pd/pu = 0.528), placed either upstream of the hose ("U": regulator outlet/coupler/hose-inlet
fitting) or at the hose exit ("D": hose-end fitting/coupler, still present when the motor is connected).
Air: ideal gas, gamma 1.4, 293 K delivered to the motor. Nozzle area A is effective (Cd*A), exhaust to 14.696 psia."""
import math, sys, numpy as np
from scipy.optimize import brentq
g=1.4; R=287.05; cp=g*R/(g-1); cv=cp-R; T0=293.0; PSI=6894.757; PATM=14.696*PSI
GAL=3.785412e-3; MU=1.81e-5; SCFM=4.719474e-4*1.204
D=6.35e-3; L=7.62; AH=math.pi*D*D/4; V=15*GAL; MCOMP=5*SCFM
pa=lambda x:(x+14.696)*PSI; psig=lambda p:p/PSI-14.696; kx=(g-1)/g; RC=(2/(g+1))**(g/(g-1))
KCH=math.sqrt(g/R)*(2/(g+1))**((g+1)/(2*(g-1)))
def fanno(M): return (1-M*M)/(g*M*M)+(g+1)/(2*g)*math.log((g+1)*M*M/(2+(g-1)*M*M))
def mflux(M,p0): return p0*math.sqrt(g/(R*T0))*M*(1+(g-1)/2*M*M)**(-(g+1)/(2*(g-1)))
def p0r(M): return (1/M)*((2+(g-1)*M*M)/(g+1))**((g+1)/(2*(g-1)))
def fsm(Re):
    f=0.02
    for _ in range(30): f=(-2*math.log10(2.51/(Re*math.sqrt(f))))**-2
    return f
def hose(m,p0):
    if p0 is None: return None
    G=m/AH
    if G>=mflux(1,p0): return None
    M1=brentq(lambda M:mflux(M,p0)-G,1e-7,1)
    rem=fanno(M1)-fsm(4*m/(math.pi*D*MU))*L/D
    if rem<=0: return None
    M2=brentq(lambda M:fanno(M)-rem,M1,1)
    return p0*p0r(M2)/p0r(M1)
def orif(pu,pd,A):
    r=max(pd/pu,RC)
    return 0.0 if r>=1 else A*pu*math.sqrt(2*g/((g-1)*R*T0)*(r**(2/g)-r**((g+1)/g)))
noz=lambda p0,A: orif(p0,PATM,A)
def orif_pd(m,pu,A):
    if pu is None or m>=orif(pu,0,A): return None
    return pu*brentq(lambda r:orif(pu,r*pu,A)-m,RC,1.0)
def supply(m,p_in,Ae,place):
    """total pressure delivered at the hose end for flow m; None if the path cannot pass m"""
    if Ae is None: return hose(m,p_in)
    return hose(m,orif_pd(m,p_in,Ae)) if place=="U" else orif_pd(m,hose(m,p_in),Ae)
def w_is(p0): return cp*T0*(1-(PATM/p0)**kx) if p0>PATM else 0.0
def dumpflow(p_in,Ae,place):
    lo,hi=1e-5,0.06
    for _ in range(45):
        mid=(lo+hi)/2; r=supply(mid,p_in,Ae,place)
        if r is None or r<PATM: hi=mid
        else: lo=mid
    return lo
def op(A,p_in,Ae,place):
    """nozzle of effective area A on the hose end: (flow, nozzle inlet total pressure)"""
    lo,hi=1e-6,0.06
    for _ in range(45):
        mid=(lo+hi)/2; r=supply(mid,p_in,Ae,place)
        if r is None or noz(r,A)<mid: hi=mid
        else: lo=mid
    # nozzle total pressure from continuity (also correct when the supply path is choked upstream)
    p0=brentq(lambda p:noz(p,A)-lo,PATM*1.0000001,3e6)
    return lo,p0
def tank_step(state,md,mc,tank,dt):
    m,Tt=state
    if tank=="iso": m+=(mc-md)*dt
    else:
        U=m*cv*Tt+(mc*cp*T0-md*cp*Tt)*dt; m+=(mc-md)*dt; Tt=U/(m*cv)
    return (m,Tt),m*R*Tt/V
def dump_sim(Ae,place,tank,cutin,pset=pa(125),T=30.0,dt=0.05):
    pg=np.array([pa(x) for x in (100,110,118,125)]); mg=np.array([dumpflow(p,Ae,place) for p in pg])
    P=pa(200); st=(P*V/(R*T0),T0); on=False; used=0; m0=None; tset=None
    for i in range(int(round(T/dt))):
        pin=min(P,pset); md=float(np.interp(pin,pg,mg)); m0=m0 or md
        if cutin is not None and P<pa(cutin): on=True
        if P<pset and tset is None: tset=i*dt
        st,P=tank_step(st,md,MCOMP if on else 0.0,tank,dt); used+=md*dt
    return P,used,m0,tset

print("=== 1. Mean flow in the dump test (200 -> 120 psig, 30 s) ===")
m1=pa(200)*V/(R*T0)
di=(pa(200)-pa(120))*V/(R*T0); da=m1*(1-(pa(120)/pa(200))**(1/g))
print(f"tank air removed: isothermal {di*1e3:.0f} g, adiabatic {da*1e3:.0f} g (tank gas would end at {T0*(pa(120)/pa(200))**kx:.0f} K)")
for lab,d in (("isothermal",di),("adiabatic",da)):
    print(f"  {lab}: {d/30*1e3:.1f} g/s compressor off; {(d/30+MCOMP)*1e3:.1f} g/s compressor on all 30 s")
print(f"  smooth 6.35 mm hose alone would pass {dumpflow(pa(125),None,None)*1e3:.1f} g/s at 125 psig")

print("\n=== 2. Calibrated lumped restriction (effective orifice area Ae, mm2) ===")
CAL=[("adi","never"),("adi",160),("iso","never"),("iso",160),("iso",1000)]
cal={}
print("  tank  comp-cut-in | place  Ae[mm2] (eq. bore mm)  dump flow at 125 psig  mean hose flow  tank<125 at | hose-inlet / hose-exit total p at dump start [psig]")
for tank,cut in CAL:
    for place in "UD":
        f=lambda a:dump_sim(a*1e-6,place,tank,None if cut=="never" else cut)[0]-pa(120)
        Ae=brentq(f,2.0,15.0,xtol=1e-3)*1e-6
        P,used,m0,tset=dump_sim(Ae,place,tank,None if cut=="never" else cut)
        cal[(tank,cut,place)]=Ae
        pin=pa(125)
        if place=="U": ph=orif_pd(m0*0.999,pin,Ae); pe=hose(m0*0.999,ph)
        else: ph=pin; pe=hose(m0,pin)
        print(f"  {tank}   {str(cut):>6s}      |  {place}   {Ae*1e6:6.2f}   ({math.sqrt(4*Ae/math.pi)*1e3:.2f})        {m0*1e3:6.1f} g/s          {used/30*1e3:6.1f} g/s    {tset if tset else float('nan'):5.1f} s   | {psig(ph):6.1f} / {psig(pe):6.1f}")
print("  (comp-cut-in 1000 = compressor running for the whole test)")

print("\n=== 3a. Arriving total pressure [psig] vs flow, 125 psig set ===")
fl=[4,5,6,7,8,9,10,11,12,13,14]
print("  calibration        "+"".join(f"{q:7d}" for q in fl))
for tank,cut in CAL:
    for place in "UD":
        Ae=cal[(tank,cut,place)]
        row="".join((f"{psig(r):7.1f}" if (r:=supply(q*1e-3,pa(125),Ae,place)) else "   ----") for q in fl)
        print(f"  {tank} {str(cut):>5s} {place}        {row}")

print("\n=== 3b. Steady ideal power vs effective throat area (125 psig set) ===")
AG=[float(x) for x in np.arange(2,12.01,0.25)]
PG=np.linspace(16.0,140.0,32)*PSI
tabs={}
def table(A,Ae,place):
    k=(A,Ae,place)
    if k not in tabs:
        r=[op(A*1e-6,p,Ae,place) for p in PG]; tabs[k]=(np.array([x[0] for x in r]),np.array([x[1] for x in r]))
    return tabs[k]
def run_sim(A,Ae,place,tank,cutin,pset=pa(125),T=30.0,dt=0.1):
    mt,pt=table(A,Ae,place)
    P=pa(200); st=(P*V/(R*T0),T0); on=False; rec=[]
    n=int(round(T/dt))
    for i in range(n+1):
        pin=min(P,pset); md=float(np.interp(pin,PG,mt)); p0=float(np.interp(pin,PG,pt))
        rec.append((i*dt,md,p0,md*w_is(p0),P))
        if cutin is not None and P<pa(cutin): on=True
        st,P=tank_step(st,md,MCOMP if on else 0.0,tank,dt)
    a=np.array(rec); E=np.trapezoid(a[:,3],a[:,0]); used=np.trapezoid(a[:,1],a[:,0])
    at=lambda t:a[int(round(t/dt))]
    return dict(E=E,Pm=E/T,used=used,m0=a[0,1],p=[at(0)[2],at(15)[2],at(30)[2]],Pw=[at(0)[3],at(15)[3],at(30)[3]],pavg=a[:,2].mean(),
                tset=next((r[0] for r in rec if r[4]<pset),None),Pend=a[-1,4])
steady={}
for tank,cut in CAL:
    for place in "UD":
        Ae=cal[(tank,cut,place)]
        steady[(tank,cut,place)]={A:op(A*1e-6,pa(125),Ae,place) for A in AG}
show=[2,3,3.5,4,4.5,5,5.5,6,7,8,10,12]
for tank,cut in (("adi","never"),("adi",160),("iso",1000)):
    for place in "UD":
        s=steady[(tank,cut,place)]
        print(f"-- calibration {tank}/{cut}, restriction {place} (Ae={cal[(tank,cut,place)]*1e6:.2f} mm2) --")
        print("   A[mm2]: "+"".join(f"{A:7.1f}" for A in show))
        print("   g/s   : "+"".join(f"{s[A][0]*1e3:7.2f}" for A in show))
        print("   p0psia: "+"".join(f"{s[A][1]/PSI:7.1f}" for A in show))
        print("   kJ/kg : "+"".join(f"{w_is(s[A][1])/1e3:7.1f}" for A in show))
        print("   P[W]  : "+"".join(f"{s[A][0]*w_is(s[A][1]):7.0f}" for A in show))
        bA=max(AG,key=lambda A:s[A][0]*w_is(s[A][1])); bP=s[bA][0]*w_is(s[bA][1])
        ok=[A for A in AG if s[A][0]*w_is(s[A][1])>=0.95*bP]
        print(f"   peak {bP:.0f} W at A={bA} ({s[bA][0]*1e3:.1f} g/s, {s[bA][1]/PSI:.0f} psia); within 5%: A={min(ok)}-{max(ok)}")

print("\n=== 3c. 30 s run from 200 psig (run thermo/compressor = same assumption as the calibration) ===")
print("  cal(tank/comp) place | bestA  Pmean[W]  flow0[g/s]  p0 psia @0/15/30  air[kg]  tank@30[psig] | A within 3% | peak-power A, P[W], p0 | at A=4.0: Pmean  p0@0/30 | at A=4.5: Pmean")
RES={}
for tank,cut in CAL:
    for place in "UD":
        Ae=cal[(tank,cut,place)]; c=None if cut=="never" else cut
        res={A:run_sim(A,Ae,place,tank,c) for A in AG}; RES[(tank,cut,place)]=res
        bA=max(AG,key=lambda A:res[A]["E"]); r=res[bA]; ok=[A for A in AG if res[A]["E"]>=0.97*r["E"]]
        s=steady[(tank,cut,place)]; pA=max(AG,key=lambda A:s[A][0]*w_is(s[A][1]))
        r4=res[4.0]; r45=res[4.5]
        print(f"  {tank}/{str(cut):>5s}  {place}      | {bA:5.2f} {r['Pm']:8.0f} {r['m0']*1e3:9.1f}     {r['p'][0]/PSI:4.0f}/{r['p'][1]/PSI:4.0f}/{r['p'][2]/PSI:4.0f}     {r['used']:6.3f}   {psig(r['Pend']):6.0f}      | {min(ok):.2f}-{max(ok):.2f}  | {pA:5.2f} {s[pA][0]*w_is(s[pA][1]):6.0f} {s[pA][1]/PSI:4.0f}    | {r4['Pm']:6.0f}  {r4['p'][0]/PSI:4.0f}/{r4['p'][2]/PSI:4.0f}    | {r45['Pm']:6.0f}")
print("\n-- fixed candidate throats across all calibrations: mean ideal power [W] over 30 s (min / max over the 10 cases; worst shortfall vs each case's own best) --")
for A in (3.0,3.5,4.0,4.5,5.0,5.5,6.0,7.0,8.0,10.0):
    pm=[RES[k][A]["Pm"] for k in RES]; sh=[1-RES[k][A]["E"]/max(RES[k][a]["E"] for a in AG) for k in RES]
    p0s=[RES[k][A]["p"][0]/PSI for k in RES]; m0s=[RES[k][A]["m0"]*1e3 for k in RES]
    print(f"  A={A:4.1f}: Pmean {min(pm):5.0f}-{max(pm):5.0f} W; worst shortfall {100*max(sh):4.1f}%; start flow {min(m0s):.1f}-{max(m0s):.1f} g/s; start p0 {min(p0s):.0f}-{max(p0s):.0f} psia; U cases {min(RES[k][A]['Pm'] for k in RES if k[2]=='U'):.0f}-{max(RES[k][A]['Pm'] for k in RES if k[2]=='U'):.0f}, D cases {min(RES[k][A]['Pm'] for k in RES if k[2]=='D'):.0f}-{max(RES[k][A]['Pm'] for k in RES if k[2]=='D'):.0f}")

print("\n=== 3d. Set-point sensitivity (calibration adi/160), steady: regulator at 110 / 120 / 125 psig ===")
for place in "UD":
    Ae=cal[("adi",160,place)]
    for ps in (110,120,125):
        best=max(((m*w_is(p),A,m,p) for A in AG for m,p in [op(A*1e-6,pa(ps),Ae,place)]))
        m4,p4=op(4.0e-6,pa(ps),Ae,place)
        print(f"  {place} set {ps}: peak {best[0]:.0f} W at A={best[1]} ({best[2]*1e3:.1f} g/s, {best[3]/PSI:.0f} psia); at A=4.0: {m4*1e3:.2f} g/s, {p4/PSI:.0f} psia, {m4*w_is(p4):.0f} W")
for PR in (5,5.5,6,6.5,7,7.5,8):
    M=math.sqrt(5*(PR**kx-1)); print(f"PR {PR}: p0 {PR*14.696:.0f} psia, exit Mach {M:.2f}, area ratio {(1/M)*((1+0.2*M*M)/1.2)**3:.3f}")
