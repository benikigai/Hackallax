#!/usr/bin/env python3
"""usage: setup_case.py CASE P0 T0 POUT [NPROC]  (CASE built by build_mesh.py). Zones, cyclics, non-conformal couples, MRF, fields, system dicts."""
import sys, os, json, subprocess, shutil, numpy as np
ENV = '. /opt/openfoam14/etc/bashrc ParaView_TYPE=none; '
def sh(cmd, cwd, log=None):
    r = subprocess.run(['bash', '-c', ENV + cmd + (f' > {log} 2>&1' if log else '')], cwd=cwd, capture_output=True, text=True)
    if r.returncode: raise SystemExit(f'FAILED: {cmd}\n' + (open(f'{cwd}/{log}').read()[-1500:] if log else r.stderr[-1500:]))
HDR = lambda cls, obj, loc='': f'FoamFile {{ format ascii; class {cls}; {"location "+chr(34)+loc+chr(34)+";" if loc else ""} object {obj}; }}\n'
def main(case, p0, T0, pout, nproc=8, rpm=60000):
    case = os.path.abspath(case); L = json.load(open(case + '/layout.json')); rows = L['rows']; names = [r['name'] for r in rows]
    # --- topology
    sh('topoSet', case, 'log.topoSet')
    p = HDR('dictionary', 'createPatchDict') + 'pointSync false;\npatches\n(\n'
    for n in names:
        for a, b in (('lo', 'up'), ('up', 'lo')):
            p += f'  {{ name cyc{a}_{n}; patchInfo {{ type cyclic; matchTolerance 1e-3; neighbourPatch cyc{b}_{n}; transformType rotational; rotationAxis (1 0 0); rotationCentre (0 0 0); }} constructFrom patches; patches ({a}_{n}); }}\n'
    open(case + '/system/createPatchDict', 'w').write(p + ');\n')
    sh('createPatch -overwrite', case, 'log.createPatch')
    c = HDR('dictionary', 'createNonConformalCouplesDict') + 'nonConformalCouples\n{\n'
    for a, b in zip(names[:-1], names[1:]): c += f'    if_{a}_{b}\n    {{\n        patches (out_{a} in_{b});\n        transform none;\n    }}\n'
    open(case + '/system/createNonConformalCouplesDict', 'w').write(c + '}\n')
    sh('createNonConformalCouples -overwrite', case, 'log.createNonConformalCouples')
    # --- constant
    os.makedirs(case + '/constant', exist_ok=True)
    open(case + '/constant/physicalProperties', 'w').write(HDR('dictionary', 'physicalProperties', 'constant') + '''thermoType { type hePsiThermo; mixture pureMixture; transport const; thermo hConst; equationOfState perfectGas; specie specie; energy sensibleEnthalpy; }
mixture { specie { molWeight 28.97; } thermodynamics { Cp 1004.5; Hf 0; } transport { mu 1.8e-5; Pr 0.71; } }
''')
    open(case + '/constant/momentumTransport', 'w').write(HDR('dictionary', 'momentumTransport', 'constant') + 'simulationType RAS;\nRAS { model kOmegaSST; turbulence on; }\n')
    m = HDR('dictionary', 'MRFProperties', 'constant')
    for r in rows:
        if r['kind'] == 'r': m += f"MRF_{r['name']}\n{{\n    cellZone {r['name']};\n    origin (0 0 0);\n    axis (1 0 0);\n    omega {rpm} [rpm];\n}}\n"
    open(case + '/constant/MRFProperties', 'w').write(m)
    # --- rothalpy / blade-work energy source for MRF zones: OpenFOAM 14's fluid energy equation omits the
    #     (Omega x r).grad(p) term of the frozen-rotor energy equation  div(rho w H) + (Omega x r).grad(p) = 0
    fm = HDR('dictionary', 'fvModels', 'constant')
    om = rpm * 2 * np.pi / 60
    for r in rows:
        if r['kind'] == 'r':
            fm += f"""rothalpy_{r['name']}
{{
    type            coded;
    cellZone        {r['name']};
    field           h;
    name            rothalpy_{r['name']};
    codeInclude
    #{{
        #include "fvcGrad.H"
    #}};
    codeAddSup
    #{{
    #}};
    codeAddAlphaRhoSup
    #{{
    #}};
    codeAddRhoSup
    #{{
        const volScalarField& pp = mesh().lookupObject<volScalarField>("p");
        const volVectorField gradp(fvc::grad(pp));
        const volVectorField& CC = mesh().C();
        const scalarField& VV = mesh().V();
        const labelList& cells = zone_.zone();
        scalarField& src = eqn.source();
        const scalar Om = {om:.10g};
        forAll(cells, i)
        {{
            const label c = cells[i];
            const vector Ur(0, -Om*CC[c].z(), Om*CC[c].y());
            src[c] += VV[c]*(Ur & gradp[c]);
        }}
    #}};
}}
"""
    open(case + '/constant/fvModels', 'w').write(fm)
    # --- system
    ctl = HDR('dictionary', 'controlDict', 'system') + '''solver fluid;
startFrom latestTime;
startTime 0;
stopAt endTime;
endTime 500;
deltaT 1;
writeControl timeStep;
writeInterval 500;
purgeWrite 2;
writeFormat ascii;
writePrecision 8;
timeFormat general;
runTimeModifiable true;
functions
{
    #includeFunc patchFlowRate(name=inletFlow, patch=inlet)
    #includeFunc patchFlowRate(name=outletFlow, patch=outlet)
'''
    for r in rows:
        if r['kind'] == 'r':
            n = r['name']
            ctl += f'    #includeFunc forcesCompressible(name=forces_{n}, patches=(blade_{n} hub_{n} cas_{n}), CofR=(0 0 0), pitchAxis=(0 1 0))\n'
            ctl += f'    #includeFunc forcesCompressible(name=forcesBlade_{n}, patches=(blade_{n}), CofR=(0 0 0), pitchAxis=(0 1 0))\n'
    open(case + '/system/controlDict', 'w').write(ctl + '}\n')
    open(case + '/system/fvSchemes', 'w').write(HDR('dictionary', 'fvSchemes', 'system') + '''ddtSchemes { default steadyState; }
gradSchemes { default Gauss linear; limited cellLimited Gauss linear 1; grad(U) $limited; grad(k) $limited; grad(omega) $limited; }
divSchemes
{
    default none;
    div(phi,U) bounded Gauss upwind;
    energy bounded Gauss upwind;
    div(phi,h) $energy;
    div(phi,K) $energy;
    turbulence bounded Gauss upwind;
    div(phi,k) $turbulence;
    div(phi,omega) $turbulence;
    div(((rho*nuEff)*dev2(T(grad(U))))) Gauss linear;
}
laplacianSchemes { default Gauss linear corrected; }
interpolationSchemes { default linear; }
snGradSchemes { default corrected; }
wallDist { method meshWave; }
''')
    open(case + '/system/fvSolution', 'w').write(HDR('dictionary', 'fvSolution', 'system') + '''solvers
{
    p { solver GAMG; smoother DIC; tolerance 1e-8; relTol 0.01; }
    "(U|k|omega|h)" { solver PBiCGStab; preconditioner DILU; tolerance 1e-10; relTol 0.1; }
}
PIMPLE { nNonOrthogonalCorrectors 0; transonic no; consistent yes; residualControl { p 1e-5; U 1e-5; h 1e-5; "(k|omega)" 1e-5; } }
relaxationFactors { fields { p 0.3; rho 0.05; } equations { U 0.7; h 0.7; "(k|omega)" 0.7; } }
''')
    open(case + '/system/fvConstraints', 'w').write(HDR('dictionary', 'fvConstraints', 'system') + '#includeConstraint limitPressure(minFactor=0.1, maxFactor=2)\n#includeConstraint limitTemperature(min=80, max=400)\n')
    open(case + '/system/decomposeParDict', 'w').write(HDR('dictionary', 'decomposeParDict', 'system') + f'numberOfSubdomains {nproc};\nmethod scotch;\n')
    # --- fields (0.orig -> 0)
    o = case + '/0'; shutil.rmtree(o, ignore_errors=True); os.makedirs(o)
    pin = 0.5 * (p0 + pout); u0 = 80.0; CON = '    #includeEtc "caseDicts/setConstraintTypes"\n'
    WN = '"(blade|hub|cas)_N.*"'; WR = '"(blade|hub|cas)_R.*"'; WA = '"(blade|hub|cas)_.*"'
    def fld(name, cls, dims, internal, body):
        open(f'{o}/{name}', 'w').write(HDR(cls, name, '0') + f'dimensions {dims};\ninternalField {internal};\nboundaryField\n{{\n{body}{CON}    nonCouple {{ type zeroGradient; }}\n}}\n')
    fld('p', 'volScalarField', '[pressure]', f'uniform {pin:.1f}', f'    inlet {{ type totalPressure; gamma 1.4; psi psi; rho none; p0 uniform {p0:.1f}; value uniform {p0:.1f}; }}\n    outlet {{ type fixedValue; value uniform {pout:.1f}; }}\n    {WA} {{ type zeroGradient; }}\n')
    fld('U', 'volVectorField', '[velocity]', f'uniform ({u0} 0 0)', f'    inlet {{ type pressureDirectedInletVelocity; inletDirection uniform (1 0 0); value uniform ({u0} 0 0); }}\n    outlet {{ type inletOutlet; inletValue uniform (0 0 0); value uniform ({u0} 0 0); }}\n    {WN} {{ type noSlip; }}\n'+''.join(f'    "(blade|hub|cas)_{r["name"]}" {{ type MRFnoSlip; MRFZoneName MRF_{r["name"]}; }}\n' for r in rows if r['kind']=='r'))
    fld('T', 'volScalarField', '[temperature]', f'uniform {0.95*T0:.2f}', f'    inlet {{ type totalTemperature; gamma 1.4; psi psi; T0 uniform {T0:.3f}; value uniform {T0:.3f}; }}\n    outlet {{ type inletOutlet; inletValue uniform 200; value uniform 200; }}\n    {WA} {{ type zeroGradient; }}\n')
    fld('k', 'volScalarField', '[turbulentKineticEnergy]', 'uniform 30', f'    inlet {{ type turbulentKineticEnergy; intensity 0.05; value uniform 30; }}\n    outlet {{ type inletOutlet; inletValue uniform 30; value uniform 30; }}\n    {WA} {{ type kqRWallFunction; value uniform 30; }}\n')
    fld('omega', 'volScalarField', '[turbulentOmega]', 'uniform 30000', f'    inlet {{ type turbulentOmega; mixingLength 0.0003; value uniform 30000; }}\n    outlet {{ type inletOutlet; inletValue uniform 30000; value uniform 30000; }}\n    {WA} {{ type omegaWallFunction; value uniform 30000; }}\n')
    fld('nut', 'volScalarField', '[turbulentViscosity]', 'uniform 0', f'    inlet {{ type calculated; value uniform 0; }}\n    outlet {{ type calculated; value uniform 0; }}\n    {WA} {{ type nutkWallFunction; value uniform 0; }}\n')
    fld('alphat', 'volScalarField', '[dynamicDiffusivity]', 'uniform 0', f'    inlet {{ type calculated; value uniform 0; }}\n    outlet {{ type calculated; value uniform 0; }}\n    {WA} {{ type compressible::alphatWallFunction; nut nut; value uniform 0; }}\n')
    # nonCouple entries for nut/alphat/k/omega: zeroGradient is invalid for calculated fields? use calculated
    for f in ('nut', 'alphat'):
        s = open(f'{o}/{f}').read().replace('nonCouple { type zeroGradient; }', 'nonCouple { type calculated; value uniform 0; }'); open(f'{o}/{f}', 'w').write(s)
    s = open(f'{o}/U').read().replace('nonCouple { type zeroGradient; }', 'nonCouple { type noSlip; }'); open(f'{o}/U', 'w').write(s)
    sh('checkMesh -allGeometry -allTopology', case, 'log.checkMesh')
    init_fields(case, rows, p0, T0, pout)
    print(''.join(l for l in open(case + '/log.checkMesh') if any(k in l for k in ('cells:', 'Mesh OK', 'Failed', '***', 'non-orth', 'skewness', 'openness'))))

def init_fields(case, rows, p0, T0, pout):
    """non-uniform initial p,T,U from 2D interstage pressures (psia) -> linear in x per row."""
    import re
    PS = 6894.757; p2 = {1: 139.82, 2: 75.36, 3: 39.8, 4: 21.0}; p3 = {1: 100.1, 2: 52.8, 3: 27.9, 4: 14.7}
    stg = sorted({r['stage'] for r in rows})
    sh('postProcess -func writeCellCentres -time 0', case, 'log.pp_C0')
    t = open(case + '/0/C').read(); i = t.index('internalField'); n = int(re.search(r'List<vector>\s*(\d+)', t[i:]).group(1))
    s = t[i:]; s = s[s.index('(') + 1:]; C = np.fromstring(s[:s.index('\n)')].replace('(', ' ').replace(')', ' '), sep=' ').reshape(n, 3)
    x = C[:, 0] * 1e3; pc = np.zeros(n)
    for r in rows:
        k = r['stage']; pin = (1.28e6 if k == stg[0] else p3[k - 1] * PS) if r['kind'] == 'n' else p2[k] * PS
        pout_r = p2[k] * PS if r['kind'] == 'n' else p3[k] * PS
        if r['kind'] == 'n': pin = 1.28e6 if k == stg[0] else p3[k - 1] * PS
        m = (x >= r['x_in']) & (x <= r['x_out']); f = (x[m] - r['x_in']) / (r['x_out'] - r['x_in']); pc[m] = pin + (pout_r - pin) * f
    if rows[-1]['kind'] == 'r': pc = np.where(x > rows[-1]['te'], pout, pc)
    Tc = T0 * (pc / p0) ** 0.245
    def wr(name, arr, typ):
        f = f'{case}/0/{name}'; t = open(f).read(); i = t.index('internalField'); j = t.index('boundaryField')
        if arr.ndim == 1: body = '\n'.join(f'{v:.6g}' for v in arr)
        else: body = '\n'.join('(%g %g %g)' % tuple(v) for v in arr)
        open(f, 'w').write(t[:i] + f'internalField nonuniform List<{typ}> {len(arr)}\n(\n{body}\n)\n;\n\n' + t[j:])
    wr('p', pc, 'scalar'); wr('T', Tc, 'scalar'); wr('U', np.tile([60.0, 0, 0], (n, 1)), 'vector')
if __name__ == '__main__':
    a = sys.argv; main(a[1], float(a[2]), float(a[3]), float(a[4]), int(a[5]) if len(a) > 5 else 8)
