#!/usr/bin/env python3
"""Follow-up: optimise nozzle throat for 6.35 mm x 25 ft hose fed at 125 psig.
Assumptions: ideal-gas air g=1.4, T0=293 K at the motor (hose/regulator rewarm the air even if the tank cools),
Fanno hose with smooth-tube Darcy f at actual Re, couplers by Cv gas formula, nozzle A = effective (Cd*A)."""
import math, numpy as np
from scipy.optimize import brentq
g=1.4; R=287.05; cp=g*R/(g-1); cv=cp-R; T0=293.0; PSI=6894.757; PATM=14.696*PSI
GAL=3.785412e-3; MU=1.81e-5; SCFM=4.719474e-4*1.204
D=6.35e-3; L=7.62; AH=math.pi*D*D/4; V=15*GAL; MCOMP=5*SCFM
pa=lambda x:(x+14.696)*PSI; psig=lambda p:p/PSI-14.696; kx=(g-1)/g
def fanno(M): return (1-M*M)/(g*M*M)+(g+1)/(2*g)*math.log((g+1)*M*M/(2+(g-1)*M*M))
def mflux(M,p0): return p0*math.sqrt(g/(R*T0))*M*(1+(g-1)/2*M*M)**(-(g+1)/(2*(g-1)))
def p0r(M): return (1/M)*((2+(g-1)*M*M)/(g+1))**((g+1)/(2*(g-1)))
def fsm(Re):
    f=0.02
    for _ in range(30): f=(-2*math.log10(2.51/(Re*math.sqrt(f))))**-2
    return f
def cvdrop(m,p1,Cv):
    if Cv is None: return p1
    x=(m/SCFM*60/(962*Cv))**2*T0*1.8; q=p1/PSI
    return None if x>=0.75*q*q else math.sqrt(q*q-x)*PSI
def hose(m,p_in,Cv=None,fmult=1.0):
    p0=cvdrop(m,p_in,Cv)
    if p0 is None: return None
    G=m/AH
    if G>=mflux(1,p0): return None
    M1=brentq(lambda M:mflux(M,p0)-G,1e-7,1)
    f=fsm(4*m/(math.pi*D*MU))*fmult
    rem=fanno(M1)-f*L/D
    if rem<=0: return None
    M2=brentq(lambda M:fanno(M)-rem,M1,1)
    p02=p0*p0r(M2)/p0r(M1)
    p03=cvdrop(m,p02,Cv)
    return None if p03 is None else (p03,M2,p02,f)
def noz(p0,A):
    r=max(PATM/p0,(2/(g+1))**(g/(g-1)))
    if r>=1: return 0.0
    return A*p0*math.sqrt(2*g/((g-1)*R*T0)*(r**(2/g)-r**((g+1)/g)))
def w_is(p0): return cp*T0*(1-(PATM/p0)**kx) if p0>PATM else 0.0
def op(A,p_in,Cv=None,fmult=1.0):
    lo,hi=1e-6,0.06
    for _ in range(45):
        mid=(lo+hi)/2; r=hose(mid,p_in,Cv,fmult)
        if r is None or noz(r[0],A)<mid: hi=mid
        else: lo=mid
    r=hose(lo,p_in,Cv,fmult); return lo,(r[0] if r else PATM)

print("=== 1. Hose characteristic, 125 psig in ===")
PIN=pa(125)
for Cv,lab in ((None,"no couplers"),(1.2,"two couplers Cv 1.2")):
    lo,hi=1e-4,0.1
    for _ in range(50):
        mid=(lo+hi)/2; r=hose(mid,PIN,Cv)
        if r is None or r[0]<PATM: hi=mid
        else: lo=mid
    r=hose(lo,PIN,Cv); Ts=T0/(1+0.2*r[1]**2); pe=r[2]*(1+0.2*r[1]**2)**-3.5
    print(f"open end, {lab}: {lo*1e3:.1f} g/s = {lo/SCFM:.1f} SCFM; hose-exit Mach {r[1]:.2f}, hose-exit static {pe/PSI:.1f} psia, f={r[3]:.4f}, Re={4*lo/(math.pi*D*MU):.3g}")
    print(f"   tank fall rate during dump: {lo*1e3/4.654:.1f} psi/s isothermal, {lo*1e3/3.324:.1f} psi/s adiabatic (while regulator holds 125)")
print("arriving total pressure [psig] vs flow:")
fl=[4,6,8,10,12,14,16,18,20]
print("  g/s        "+"".join(f"{q:7d}" for q in fl))
for Cv,lab in ((None,"no couplers "),(1.2,"2x Cv1.2    ")):
    print("  "+lab+"".join((f"{psig(hose(q*1e-3,PIN,Cv)[0]):7.1f}" if hose(q*1e-3,PIN,Cv) else "   ----") for q in fl))

print("\n=== 2. Steady optimum, 125 psig held at hose inlet ===")
AS=[3,4,5,6,7,8,9,10,11,12,13,14,15,16,18,20]
for Cv,lab in ((None,"no couplers"),(1.2,"two couplers Cv 1.2")):
    print(f"-- {lab} --\n  A[mm2]  g/s   p0[psia]  w[kJ/kg]  P_ideal[W]  w/w(125psig)")
    best=(0,0)
    for A in np.arange(3,20.01,0.25):
        m,p=op(A*1e-6,PIN,Cv); P=m*w_is(p)
        if P>best[0]: best=(P,A)
        if A in AS: print(f"  {A:5.1f} {m*1e3:6.2f} {p/PSI:8.1f} {w_is(p)/1e3:9.1f} {P:10.0f} {w_is(p)/w_is(PIN):10.2f}")
    rng=[A for A in np.arange(3,20.01,0.25) if (lambda mp:mp[0]*w_is(mp[1]))(op(A*1e-6,PIN,Cv))>=0.95*best[0]]
    rng2=[A for A in np.arange(3,20.01,0.25) if (lambda mp:mp[0]*w_is(mp[1]))(op(A*1e-6,PIN,Cv))>=0.90*best[0]]
    print(f"  peak ideal power {best[0]:.0f} W at A={best[1]:.2f} mm2; within 5% for A={min(rng):.2f}-{max(rng):.2f}; within 10% for A={min(rng2):.2f}-{max(rng2):.2f} mm2")

print("\n=== 3. 30 s run simulation ===")
PG=np.linspace(16.0,140.0,63)*PSI   # hose-inlet abs pressure grid
tabs={}
def table(A,Cv):
    k=(A,Cv)
    if k not in tabs:
        mm=[];pp=[]
        for p in PG:
            m,pr=op(A*1e-6,p,Cv); mm.append(m); pp.append(pr)
        tabs[k]=(np.array(mm),np.array(pp))
    return tabs[k]
def veq_power(m,p0,PRd):
    """ASSUMED off-design model: fixed area-ratio nozzle designed for pressure ratio PRd, isentropic inside,
    no separation/shocks; jet power = 0.5*m*Veq^2 with momentum-equivalent Veq = Ve + (pe-pa)/(rho_e*Ve)."""
    if p0<=PATM*1.05: return 0.0
    Te=T0*PRd**-kx; Ve=math.sqrt(2*cp*(T0-Te)); pe=p0/PRd; rho=pe/(R*Te)
    ve=Ve+(pe-PATM)/(rho*Ve)
    return 0.5*m*ve*ve if ve>0 else 0.0
def sim(A,tank,cutin,regCv,hoseCv,pset=pa(125),T=30.0,dt=0.1):
    mt,pt=table(A,hoseCv)
    mf=lambda p:float(np.interp(p,PG,mt)); pf=lambda p:float(np.interp(p,PG,pt))
    P=pa(200); Tt=T0; m=P*V/(R*T0); on=False
    rec=[]; E=0; used=0
    n=int(round(T/dt))
    for i in range(n+1):
        t=i*dt
        # hose inlet pressure
        pin=min(P,pset)
        if regCv is not None:
            d=cvdrop(mf(pin),P,regCv)
            if d is None or d<pin:
                gfun=lambda x:(cvdrop(mf(x),P,regCv) or 0)-x
                pin=brentq(gfun,PG[0],pin) if gfun(PG[0])>0 else PG[0]
        md=mf(pin); p0=pf(pin); Pw=md*w_is(p0)
        rec.append((t,md,p0,Pw,P))
        if i==n: break
        if cutin is not None and P<pa(cutin): on=True
        mc=MCOMP if on else 0.0
        if tank=="iso":
            m+=(mc-md)*dt; P=m*R*T0/V
        else:
            U=m*cv*Tt+(mc*cp*T0-md*cp*Tt)*dt; m+=(mc-md)*dt; Tt=U/(m*cv); P=m*R*Tt/V
    a=np.array(rec); E=np.trapezoid(a[:,3],a[:,0]); used=np.trapezoid(a[:,1],a[:,0])
    pavg=a[:,2].mean(); PRd=max(pavg/PATM,2.0)
    Efix=np.trapezoid([veq_power(r[1],r[2],PRd) for r in rec],a[:,0])
    at=lambda t:a[int(round(t/dt))]
    return dict(E=E,Pmean=E/T,used=used,wkg=E/used,p0=[at(0)[2],at(15)[2],at(30)[2]],Pw=[at(0)[3],at(15)[3],at(30)[3]],
                pavg=pavg,Efix=Efix,ptank=a[-1,4],tdrop=next((r[0] for r in rec if r[4]<pset),None))
AG=[float(x) for x in np.arange(3,20.01,0.5)]
scen=[("iso","never",None,None),("iso",160,None,None),("adi","never",None,None),("adi",160,None,None),
      ("iso",160,0.5,None),("adi",160,0.5,None),("adi","never",0.5,None),("iso",160,None,1.2),("adi",160,None,1.2),("adi","never",0.5,1.2)]
summary=[]
for tank,cut,rcv,hcv in scen:
    res={A:sim(A,tank,None if cut=="never" else cut,rcv,hcv) for A in AG}
    bA=max(AG,key=lambda A:res[A]["E"]); bC=max(AG,key=lambda A:res[A]["Efix"]); bW=max(AG,key=lambda A:res[A]["wkg"])
    lab=f"tank={tank}, compressor cut-in={cut}, regulator={'ideal' if rcv is None else 'Cv '+str(rcv)}, hose couplers={'none' if hcv is None else '2x Cv1.2'}"
    summary.append((lab,bA,res[bA],bC,res[bC],res))
    print(f"\n-- {lab} --")
    print("  A   Pmean[W]  E30[kJ] air[kg] kJ/kg | p0 psia @0/15/30 s | P[W] @0/15/30 s | tank<125 at | Efix[kJ] (PRd)")
    for A in (4,5,6,7,8,9,10,11,12,14,16,20):
        r=res[float(A)]
        td=f"{r['tdrop']:5.1f} s" if r['tdrop'] is not None else "  never"
        print(f" {A:3d} {r['Pmean']:8.0f} {r['E']/1e3:8.1f} {r['used']:7.3f} {r['wkg']/1e3:6.1f} | {r['p0'][0]/PSI:5.0f}/{r['p0'][1]/PSI:4.0f}/{r['p0'][2]/PSI:4.0f}      | {r['Pw'][0]:5.0f}/{r['Pw'][1]:5.0f}/{r['Pw'][2]:5.0f} | {td}    | {r['Efix']/1e3:6.1f} ({r['pavg']/PATM:.2f})")
    print(f"  best (a) mean power: A={bA} ({res[bA]['Pmean']:.0f} W); (b) kJ/kg: A={bW} (smallest tried; monotonic); (c) fixed-nozzle: A={bC} ({res[bC]['Efix']/30:.0f} W jet, PRd={res[bC]['pavg']/PATM:.2f})")
    ok=[A for A in AG if res[A]['E']>=0.97*res[bA]['E']]; print(f"  within 3% of best energy: A={min(ok)}-{max(ok)} mm2")
print("\n=== Summary of optima ===")
for lab,bA,r,bC,rc,res in summary:
    r8=res[8.0]; r9=res[9.0]; r7=res[7.0]
    print(f"{lab}\n   best A(ideal)={bA}: {r['Pmean']:.0f} W; best A(fixed)={bC}: {rc['Efix']/30:.0f} W | at A=7: {r7['Pmean']:.0f} W, A=8: {r8['Pmean']:.0f} W, A=9: {r9['Pmean']:.0f} W (fixed-nozzle {r7['Efix']/30:.0f}/{r8['Efix']/30:.0f}/{r9['Efix']/30:.0f})")
for PR in (5.5,6,6.5,7,7.5,8,8.5):
    print(f"PR {PR}: exit Mach {math.sqrt(5*(PR**kx-1)):.2f}, area ratio {(1/math.sqrt(5*(PR**kx-1)))*((1+0.2*5*(PR**kx-1))/1.2)**3:.3f}, p0 {PR*14.696:.0f} psia")
