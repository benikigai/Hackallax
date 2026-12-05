#!/usr/bin/env python3
"""usage: build_mesh.py CASE STAGES(e.g. 1 or 1234) LC BW NL  -> CASE/constant/polyMesh (merged rows, per-row patches, cellZones via topoSet)
Row meshes are in CASE/rows/<name>; merged with mergeMeshes; zones created by boxToCell in system/topoSetDict (written here)."""
import sys, os, re, json, shutil, subprocess, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import geom
ENV = '. /opt/openfoam14/etc/bashrc ParaView_TYPE=none; '
def sh(cmd, cwd, log=None):
    r = subprocess.run(['bash', '-c', ENV + cmd + (f' > {log} 2>&1' if log else '')], cwd=cwd, capture_output=True, text=True)
    if r.returncode: raise SystemExit(f'FAILED: {cmd}\n{r.stdout[-800:]}{r.stderr[-800:]}')
def nz_for(stage): return {1: 18, 2: 20, 3: 24, 4: 28}[stage]
def snap_periodic(rd, name):
    """make up_<row> points an exact rotation (2pi/24 about x) of lo_<row> points (gmsh periodic nodes differ by ~um)."""
    from scipy.spatial import cKDTree
    pm = rd + '/constant/polyMesh/'; t = open(pm + 'points').read().split('\n'); i0 = next(i for i, l in enumerate(t) if l.strip().isdigit()); n = int(t[i0])
    P = np.array([l.strip('()').split() for l in t[i0 + 2:i0 + 2 + n]], float)
    b = open(pm + 'boundary').read(); fl = open(pm + 'faces').read().split('\n'); j0 = next(i for i, l in enumerate(fl) if l.strip().isdigit()); nf = int(fl[j0])
    def pts(pn):
        m = re.search(r'\n\s*' + pn + r'\s*\{[^}]*?nFaces\s+(\d+);\s*startFace\s+(\d+);', b); nF, sF = int(m.group(1)), int(m.group(2))
        ids = set()
        for l in fl[j0 + 2 + sF: j0 + 2 + sF + nF]: ids.update(int(v) for v in l[l.index('(') + 1:l.index(')')].split())
        return np.array(sorted(ids))
    lo, up = pts('lo_' + name), pts('up_' + name); a = 2 * np.pi / 24; c, s_ = np.cos(a), np.sin(a)
    Rm = lambda X: np.c_[X[:, 0], c * X[:, 1] - s_ * X[:, 2], s_ * X[:, 1] + c * X[:, 2]]
    L = open(rd + '/row.msh').read().split('\n'); i1 = L.index('$Nodes'); nn = int(L[i1 + 1]); N0 = np.array([l.split()[1:] for l in L[i1 + 2:i1 + 2 + nn]], float)
    assert nn == n
    def order(ids):
        z = np.round(N0[ids, 2], 7); o = np.lexsort((N0[ids, 0], z)); return ids[o], z[o]   # by layer, then by x along the curve
    lo_s, zl = order(lo); up_s, zu = order(up); assert len(lo_s) == len(up_s) and np.allclose(zl, zu), (name, len(lo_s), len(up_s))
    d = np.linalg.norm(Rm(P[lo_s]) - P[up_s], axis=1); assert d.max() < 3e-4, (name, d.max())
    print(name, 'periodic snap max move [um]', d.max() * 1e6, flush=True)
    P[up_s] = Rm(P[lo_s])
    with open(pm + 'points', 'w') as fh:
        fh.write('\n'.join(t[:i0 + 2]) + '\n'); np.savetxt(fh, P, fmt='(%.9g %.9g %.9g)'); fh.write(')\n')
def main(case, stages, LC, BW, NL, nzscale=1.0):
    case = os.path.abspath(case); stages = [int(c) for c in stages]; os.makedirs(case + '/system', exist_ok=True)
    rows = geom.make_rows(stages); rhub, ramps = geom.hub_profile(rows)
    HERE = os.path.dirname(os.path.abspath(__file__))
    theta_in = 0.0; info = []
    for i, row in enumerate(rows):
        name = row['name']; rd = f'{case}/rows/{name}'; os.makedirs(rd + '/system', exist_ok=True)
        open(rd + '/system/controlDict', 'w').write('FoamFile{format ascii;class dictionary;object controlDict;}\napplication foamRun;startFrom startTime;startTime 0;stopAt endTime;endTime 1;deltaT 1;writeControl timeStep;writeInterval 1;\n')
        for f in ('fvSchemes', 'fvSolution'): open(f'{rd}/system/{f}', 'w').write('FoamFile{format ascii;class dictionary;object %s;}\n' % f)
        nz = int(round(nz_for(row['stage']) * nzscale))
        ylo_in, ylo_out = geom.write_geo(row, LC, BW, NL, nz, rd + '/row.geo')
        reuse = os.environ.get('REUSE') == '1'
        if not reuse:
            sh('gmsh -3 row.geo -o row.msh -format msh2', rd, 'log.gmsh')
            shutil.rmtree(rd + '/constant', ignore_errors=True)
            sh('gmshToFoam row.msh', rd, 'log.gmshToFoam')
            geom.write_points(rd, row, rhub, theta_in, ylo_in)
        # rewrite boundary
        b = open(rd + '/constant/polyMesh/boundary').read() if not reuse else ''
        pats = re.findall(r'\n\s*(\w+)\s*\{[^}]*?nFaces\s+(\d+);\s*startFace\s+(\d+);', b)
        out = 'FoamFile{format ascii;class polyBoundaryMesh;object boundary;}\n%d\n(\n' % len(pats)
        first, last = (i == 0), (i == len(rows) - 1)
        for pn, nf, sf in pats:
            new = {'lower': 'lo_' + name, 'upper': 'up_' + name, 'blade': 'blade_' + name, 'hub': 'hub_' + name, 'cas': 'cas_' + name,
                   'inlet': 'inlet' if first else 'in_' + name, 'outlet': 'outlet' if last else 'out_' + name}[pn]
            typ = 'wall' if pn in ('blade', 'hub', 'cas') else 'patch'
            grp = '        inGroups List<word> 1(nonCouple);\n' if new.startswith(('in_', 'out_')) else ''
            out += f'    {new}\n    {{\n        type {typ};\n{grp}        nFaces {nf};\n        startFace {sf};\n    }}\n'
        if not reuse: open(rd + '/constant/polyMesh/boundary', 'w').write(out + ')\n')
        snap_periodic(rd, name)
        row['theta_in'] = theta_in; row['y_lo_in'] = ylo_in
        info.append(dict(name=name, theta_in_deg=np.degrees(theta_in), theta_out_deg=np.degrees(theta_in + (ylo_out - ylo_in) / geom.ST[row['stage']]['rm']), x_in=row['x_in'], x_out=row['x_out'], le=row['le'], te=row['te'], nz=nz))
        theta_in += (ylo_out - ylo_in) / geom.ST[row['stage']]['rm']
        sh('checkMesh', rd, 'log.checkMesh'); ck = open(rd + '/log.checkMesh').read()
        info[-1]['checkMesh_ok'] = 'Mesh OK' in ck; info[-1]['cells'] = int(re.search(r'cells:\s+(\d+)', ck).group(1))
        print(name, info[-1]['cells'], 'rowMeshOK' if info[-1]['checkMesh_ok'] else 'ROW MESH BAD', flush=True)
    # merge
    for f in ('controlDict','fvSchemes','fvSolution'): shutil.copy(f"{case}/rows/{rows[0]['name']}/system/{f}", f'{case}/system/{f}')
    for sub in ('constant', 'system', '0'): shutil.rmtree(f'{case}/{sub}' if sub != 'system' else f'{case}/system_old', ignore_errors=True)
    shutil.copytree(rows[0]['name'] and f"{case}/rows/{rows[0]['name']}/constant", case + '/constant')
    for row in rows[1:]:
        sh(f"mergeMeshes -case {case} -addCases '(\"{case}/rows/{row['name']}\")' -overwrite", case, f"{case}/log.merge_{row['name']}")
    # transform: nothing (points already in metres)
    # cell zones
    zs = ''.join('    {\n        name %s;\n        type cellSet;\n        action new;\n        source boxToCell;\n        box (%g -1 -1) (%g 1 1);\n    }\n    {\n        name %s;\n        type cellZoneSet;\n        action new;\n        source setToCellZone;\n        set %s;\n    }\n' % (r['name'], r['x_in'] * 1e-3 - (1e-4 if j == 0 else 0), r['x_out'] * 1e-3 + (1e-4 if j == len(rows) - 1 else 0), r['name'], r['name']) for j, r in enumerate(rows))
    # centres exactly on interface planes are impossible (cell centres are interior), so closed boxes are safe
    open(case + '/system/topoSetDict', 'w').write('FoamFile{format ascii;class dictionary;object topoSetDict;}\nactions\n(\n' + zs + ');\n')
    json.dump(dict(rows=[{k: v for k, v in r.items() if k in ('name', 'stage', 'kind', 'x_in', 'x_out', 'le', 'te')} for r in rows], info=info,
                   ramps=ramps, ST={str(k): v for k, v in geom.ST.items()}), open(case + '/layout.json', 'w'), indent=1)
if __name__ == '__main__':
    a = sys.argv; main(a[1], a[2], float(a[3]), float(a[4]), int(a[5]), float(a[6]) if len(a) > 6 else 1.0)
