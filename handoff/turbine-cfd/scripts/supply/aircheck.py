#!/usr/bin/env python3
"""Independent check of compressed-air supply for a small air turbine.
Assumptions: ideal gas air, gamma=1.4, R=287.05 J/kg/K, cp=1004.7, T0=293 K, patm=14.696 psia.
Hose: adiabatic constant-area Fanno flow, Darcy f. Couplers: Cv gas formula
Q[SCFH]=962*Cv*sqrt((p1^2-p2^2)/(SG*T[R])) (subcritical), std density 1.204 kg/m3 (68F)."""
import math
from scipy.optimize import brentq
g=1.4; R=287.05; cp=g*R/(g-1); T0=293.0; PSI=6894.757; PATM=14.696*PSI
GAL=3.785412e-3; MU=1.81e-5; RHO_STD=1.204; SCFM=4.719474e-4*RHO_STD  # kg/s per SCFM
pa=lambda psig:(psig+14.696)*PSI
psig=lambda p:p/PSI-14.696

print("=== 1. Tank mass 200->110 psig, 15 gal ===")
V=15*GAL; p1=pa(200); p2=pa(110)
m1=p1*V/(R*T0)
dm_iso=(p1-p2)*V/(R*T0)
dm_ad=m1*(1-(p2/p1)**(1/g))
T2ad=T0*(p2/p1)**((g-1)/g)
print(f"V={V*1e3:.2f} L  m(200psig)={m1:.4f} kg")
print(f"isothermal dm={dm_iso:.4f} kg -> {dm_iso/30*1e3:.1f} g/s over 30 s")
print(f"adiabatic  dm={dm_ad:.4f} kg -> {dm_ad/30*1e3:.1f} g/s over 30 s (tank gas ends at {T2ad:.0f} K)")
print(f"compressor 5.0 SCFM = {5*SCFM*1e3:.2f} g/s (rated at 90 psi; less at 110-200 psi, zero until cut-in)")
for reg in (120,):
    print(f"if regulator were {reg} psig: iso {(p1-pa(reg))*V/(R*T0):.3f} kg, adiabatic {m1*(1-(pa(reg)/p1)**(1/g)):.3f} kg")

print("\n=== 2. Isentropic specific work to atmosphere ===")
def w_is(p0): return cp*T0*(1-(PATM/p0)**((g-1)/g))
for ps in (110,105-14.696,90,75,60):
    w=w_is(pa(ps)); print(f"{ps:6.1f} psig ({ps+14.696:6.1f} psia): w={w/1e3:6.1f} kJ/kg  P@10g/s={w*0.01:6.0f} W  Vjet={math.sqrt(2*w):.0f} m/s  M_exit={math.sqrt(2/(g-1)*((pa(ps)/PATM)**((g-1)/g)-1)):.3f}")

print("\n=== 3. Hose: Fanno ===")
def fanno(M): return (1-M*M)/(g*M*M)+(g+1)/(2*g)*math.log((g+1)*M*M/(2+(g-1)*M*M))
def mflux(M,p0): # kg/s/m2
    return p0*math.sqrt(g/(R*T0))*M*(1+(g-1)/2*M*M)**(-(g+1)/(2*(g-1)))
def p0ratio_star(M): return (1/M)*((2+(g-1)*M*M)/(g+1))**((g+1)/(2*(g-1)))
def f_smooth(Re):
    f=0.02
    for _ in range(50): f=(-2*math.log10(2.51/(Re*math.sqrt(f))))**-2
    return f
def cv_drop(mdot,p1,Cv):
    """outlet abs pressure after a Cv restriction; None if choked/insufficient"""
    if Cv is None: return p1
    Q=mdot/SCFM*60  # SCFH
    x=(Q/(962*Cv))**2*(T0*1.8)   # psia^2
    p1p=p1/PSI
    if x>=0.75*p1p**2: return None   # ~critical (p2<0.5 p1)
    return math.sqrt(p1p**2-x)*PSI
def hose(mdot,D,f,L=7.62,p_in=pa(110),Cv=None):
    """returns (arriving total p, exit Mach) or None if flow not possible"""
    A=math.pi*D*D/4
    p0=cv_drop(mdot,p_in,Cv)
    if p0 is None: return None
    G=mdot/A
    if G>=mflux(1,p0): return None
    M1=brentq(lambda M:mflux(M,p0)-G,1e-6,1)
    if f is None: f=f_smooth(4*mdot/(math.pi*D*MU))
    rem=fanno(M1)-f*L/D
    if rem<=0: return None
    M2=brentq(lambda M:fanno(M)-rem,M1,1)
    p02=p0*p0ratio_star(M2)/p0ratio_star(M1)
    p03=cv_drop(mdot,p02,Cv)
    if p03 is None: return None
    return p03,M2
def mmax(D,f,Cv=None,p_in=pa(110)):
    lo,hi=1e-4,0.2
    for _ in range(60):
        mid=(lo+hi)/2
        r=hose(mid,D,f,p_in=p_in,Cv=Cv)
        # open end: need exit total pressure >= atmosphere (always true here before choking)
        if r is None or r[0]<PATM: hi=mid
        else: lo=mid
    return lo
cases=[("6.35mm f=.020",6.35e-3,0.020),("6.35mm f=smooth",6.35e-3,None),("6.35mm f=.025",6.35e-3,0.025),
       ("5.5mm f=smooth",5.5e-3,None),("5.0mm f=smooth",5.0e-3,None),("4.3mm f=smooth",4.3e-3,None)]
flows=[5,8,10,11,12,14,16,18,20]
for Cv,lab in ((None,"NO couplers"),(1.2,"two couplers Cv=1.2 each (in+out)"),(0.8,"two couplers Cv=0.8 each")):
    print(f"\n-- arriving total pressure [psig] vs flow, 110 psig in, 25 ft, {lab} --")
    print(f"{'case':18s}"+"".join(f"{q:>7d}" for q in flows)+"   max g/s")
    for name,D,f in cases:
        row=""
        for q in flows:
            r=hose(q*1e-3,D,f,Cv=Cv)
            row+=f"{psig(r[0]):7.1f}" if r else "   ----"
        print(f"{name:18s}{row}   {mmax(D,f,Cv)*1e3:6.1f}")
print("Re at 10 g/s, 6.35mm:",f"{4*0.01/(math.pi*6.35e-3*MU):.3g}","f_smooth=",f"{f_smooth(4*0.01/(math.pi*6.35e-3*MU)):.4f}")
# incompressible Darcy for comparison
D=6.35e-3;A=math.pi*D*D/4;rho=pa(110)/(R*T0)
for q in (10,14):
    v=q*1e-3/(rho*A); print(f"incompressible Darcy f=.02 at {q} g/s: {0.02*7.62/D*0.5*rho*v*v/PSI:.1f} psi (v_in={v:.0f} m/s)")
print("regulator at 120 psig instead, 6.35 f=.02 no couplers, 10 g/s arrives:",f"{psig(hose(0.01,6.35e-3,0.02,p_in=pa(120))[0]):.1f} psig")

print("\n=== 4. Choked nozzle on hose end ===")
K=math.sqrt(g/R)*(2/(g+1))**((g+1)/(2*(g-1)))
print(f"choked-flow constant = {K:.5f} (m = K p0 A/sqrt(T0)); at 105 psia, 3.37 mm2: {K*105*PSI*3.37e-6/math.sqrt(T0)*1e3:.2f} g/s")
for q in (10,11,12): print(f"A* for {q} g/s at 105 psia: {q*1e-3*math.sqrt(T0)/(K*105*PSI)*1e6:.2f} mm2 (effective, Cd*A)")
def op(At,D,f,Cv=None,mult=1.0,p_in=pa(110)):
    # mult scales friction (f) and coupler loss (Cv/sqrt(mult))
    def arr(m):
        ff=(f if f is not None else f_smooth(4*m/(math.pi*D*MU)))*mult
        r=hose(m,D,ff,Cv=(None if Cv is None else Cv/math.sqrt(mult)),p_in=p_in)
        return r[0] if r else None
    lo,hi=1e-5,0.05
    for _ in range(60):
        mid=(lo+hi)/2; p=arr(mid)
        if p is None or K*p*At/math.sqrt(T0)<mid: hi=mid
        else: lo=mid
    return lo,arr(lo)
for name,D,f,Cv in (("A: 6.35mm f=.02, no couplers (claim model)",6.35e-3,0.02,None),
                    ("B: 6.35mm smooth + 2 couplers Cv1.2 (my baseline)",6.35e-3,None,1.2),
                    ("C: 5.0mm smooth + 2 couplers Cv1.2",5.0e-3,None,1.2)):
    print(f"\n-- {name} --")
    print(" At[mm2]  mdot[g/s]  p0[psia]  w[kJ/kg]  Pideal[W] |  2x loss: mdot  p0[psia]  Pideal[W]  dP%")
    for At in (3.37,4,5,5.5,6,6.5,7,7.5,8,9,10,12):
        m,p=op(At*1e-6,D,f,Cv); m2,p2_=op(At*1e-6,D,f,Cv,mult=2.0)
        P=m*w_is(p); P2=m2*w_is(p2_)
        print(f"{At:7.2f} {m*1e3:9.2f} {p/PSI:9.1f} {w_is(p)/1e3:9.1f} {P:9.0f}  | {m2*1e3:12.2f} {p2_/PSI:8.1f} {P2:9.0f} {100*(P2/P-1):6.1f}")
    for q in (10,11,12):
        try:
            At=brentq(lambda a:op(a,D,f,Cv)[0]-q*1e-3,1e-6,40e-6)
            m,p=op(At,D,f,Cv); m2,p2_=op(At,D,f,Cv,mult=2.0)
            print(f"  throat for {q} g/s: {At*1e6:.2f} mm2 at p0={p/PSI:.1f} psia; with 2x loss same throat gives {m2*1e3:.2f} g/s at {p2_/PSI:.1f} psia, ideal power {100*(m2*w_is(p2_)/(m*w_is(p))-1):.0f}%")
        except Exception as e: print(f"  {q} g/s not reachable")
# fixed throat, 75 vs 90 psig arriving
r=pa(75)/pa(90); print(f"\n75 vs 90 psig at fixed throat: flow {100*(r-1):.1f}%, ideal power {100*(r*w_is(pa(75))/w_is(pa(90))-1):.1f}%")

print("\n=== 5. Blowdown: g/s per psi/s, 15 gal ===")
k_iso=V/(R*T0)*PSI*1e3
print(f"isothermal: {k_iso:.2f} g/s per psi/s")
print(f"adiabatic at T=293K: {k_iso/g:.2f} ({100*(1/g-1):.0f}%); at tank T={T2ad:.0f}K (after 200->110 adiabatic): {k_iso/g*T0/T2ad:.2f} ({100*(T0/T2ad/g-1):.0f}%)")
Tend=T0*(PATM/p1)**((g-1)/g); print(f"full adiabatic blowdown to atm would leave tank gas at {Tend:.0f} K (wall heat transfer prevents this)")

print("\n=== 6. Stored energy, 20 gal @200 psig ===")
V20=20*GAL; m20=p1*V20/(R*T0); r=p1/PATM
W_iso_net=p1*V20*(math.log(r)-1+1/r); W_iso_gross=p1*V20*math.log(r)
W_ad_gross=p1*V20/(g-1)*(1-r**(-(g-1)/g)); Vf=V20*r**(1/g); W_ad_net=W_ad_gross-PATM*(Vf-V20)
# numerical check: adiabatic tank discharging through ideal turbine to atmosphere
N=200000; p=p1; T=T0; m=m20; W=0
for i in range(N):
    dmm=m20*(1-(1/r)**(1/g))/N
    W+=dmm*cp*T*(1-(PATM/p)**((g-1)/g))
    m2_=m-dmm; p=p*(m2_/m)**g; T=T*(m2_/m)**(g-1); m=m2_
print(f"air mass {m20:.3f} kg")
print(f"isothermal: net of atmosphere (exergy) {W_iso_net/1e3:.1f} kJ = {W_iso_net/3.6e6:.4f} kWh; gross p1V ln r = {W_iso_gross/1e3:.1f} kJ")
print(f"adiabatic: gross -dU = {W_ad_gross/1e3:.1f} kJ = {W_ad_gross/3.6e6:.4f} kWh; net shaft (minus p0 dV) = {W_ad_net/1e3:.1f} kJ = {W_ad_net/3.6e6:.4f} kWh; numerical turbine integral = {W/1e3:.1f} kJ")
dm20=(p1-p2)*V20/(R*T0)
print(f"through a 110 psig regulator: usable mass 200->110 = {dm20:.3f} kg iso -> {dm20*w_is(p2)/1e3:.0f} kJ ideal at the regulator outlet")
print(f"15 gal: {dm_iso*w_is(p2)/1e3:.0f} kJ (iso) / {dm_ad*w_is(p2)/1e3:.0f} kJ (adiabatic) at 110 psig; at 105 psia: {dm_iso*w_is(105*PSI)/1e3:.0f}/{dm_ad*w_is(105*PSI)/1e3:.0f} kJ")

print("\n=== 7. Regulator ===")
for q in (10,12,15): print(f"{q} g/s = {q*1e-3/SCFM:.1f} SCFM")
for Cv in (0.5,1.0,1.5,2.0):
    out=[]
    for q in (10,15):
        Q=q*1e-3/SCFM*60; p1p=124.7
        # min inlet pressure for the wide-open regulator to still deliver 124.7 psia out
        pin=math.sqrt(p1p**2+(Q/(962*Cv))**2*T0*1.8)
        out.append(f"{q} g/s: needs tank >= {pin-14.696:.0f} psig")
    print(f"regulator wide-open Cv={Cv}: "+"; ".join(out))
