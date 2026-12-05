#!/usr/bin/env python3
"""usage: vtk_export.py CASE OUTDIR  -> OUTDIR/work/ (copied case parts + VTK/), OUTDIR/<case>_vtk.tar.gz. Never writes into CASE."""
import sys, os, re, shutil, subprocess, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from foamio import *
HDR = '''FoamFile { version 2.0; format ascii; class %s; location "%s"; object %s; }
dimensions [0 0 0 0 0 0 0];
'''
def write_lines(f, npz):
    d = np.load(npz); P = d['pos'] * 1e-3; n = d['npts']; N = len(P); st = np.r_[0, np.cumsum(n)[:-1]]
    with open(f, 'w') as o:
        o.write('# vtk DataFile Version 3.0\nstreamlines (absolute velocity in nozzles, relative in rotors), metres\nASCII\nDATASET POLYDATA\n')
        o.write(f'POINTS {N} float\n'); np.savetxt(o, P, fmt='%.6g')
        o.write(f'LINES {len(n)} {N + len(n)}\n')
        for a, k in zip(st, n): o.write(str(k) + ' ' + ' '.join(map(str, range(a, a + k))) + '\n')
        o.write(f'POINT_DATA {N}\n')
        for nm, key in (('p_psia', 'p'), ('T', 'T'), ('Mach_row', 'M'), ('speed', 'speed'), ('row', 'row')):
            o.write(f'SCALARS {nm} float 1\nLOOKUP_TABLE default\n'); np.savetxt(o, d[key].astype(float), fmt='%.6g')

def write_walls(f, pts, flat, off, own, bnd, S, npass=24):
    """blade + hub patches, all 24 passages, legacy binary polydata (quads), point data p_psia and Mach_row (adjacent-cell values)."""
    PP = []; QQ = []; VP = []; VM = []; base = 0
    for b in bnd:
        if b['type'] != 'wall' or not (b['name'].startswith('blade_') or b['name'].startswith('hub_')) or b['n'] == 0: continue
        fi = np.arange(b['start'], b['start'] + b['n']); sz = off[fi + 1] - off[fi]
        for k in np.unique(sz):
            m = sz == k; vi = flat[off[fi[m]][:, None] + np.arange(k)]; cells = own[fi[m]]
            up, inv = np.unique(vi.ravel(), return_inverse=True); q = inv.reshape(-1, k)
            vp = np.bincount(inv, np.repeat(S['p'][cells] / PSI, k), len(up)); vm = np.bincount(inv, np.repeat(S['Mach_row'][cells], k), len(up)); c = np.bincount(inv, minlength=len(up))
            PP.append(pts[up]); QQ.append(q + base); VP.append(vp / c); VM.append(vm / c); base += len(up)
    P = np.vstack(PP); Q = np.vstack(QQ) if len({q.shape[1] for q in QQ}) == 1 else None; VP = np.concatenate(VP); VM = np.concatenate(VM)
    ang = 2 * np.pi / npass; nP, nQ = len(P), len(Q)
    allP = np.vstack([np.c_[P[:, 0], P[:, 1] * np.cos(k * ang) - P[:, 2] * np.sin(k * ang), P[:, 1] * np.sin(k * ang) + P[:, 2] * np.cos(k * ang)] for k in range(npass)])
    allQ = np.vstack([Q + k * nP for k in range(npass)]); poly = np.c_[np.full(len(allQ), Q.shape[1]), allQ]
    with open(f, 'wb') as o:
        o.write(b'# vtk DataFile Version 3.0\nblade and hub walls, all passages, metres\nBINARY\nDATASET POLYDATA\n')
        o.write(f'POINTS {len(allP)} float\n'.encode()); o.write(allP.astype('>f4').tobytes())
        o.write(f'\nPOLYGONS {len(allQ)} {poly.size}\n'.encode()); o.write(poly.astype('>i4').tobytes())
        o.write(f'\nPOINT_DATA {len(allP)}\n'.encode())
        for nm, v in (('p_psia', VP), ('Mach_row', VM)):
            o.write(f'SCALARS {nm} float 1\nLOOKUP_TABLE default\n'.encode()); o.write(np.tile(v, npass).astype('>f4').tobytes()); o.write(b'\n')
    print('walls', os.path.getsize(f) / 1e6, 'MB')

def main(case, out, slnpz=None):
    case = os.path.abspath(case); out = os.path.abspath(out); name = os.path.basename(case); work = out + '/work'
    shutil.rmtree(work, ignore_errors=True); os.makedirs(work + '/constant')
    mesh = case + '/constant/polyMesh'; t = latest(case)
    shutil.copytree(mesh, work + '/constant/polyMesh', ignore=shutil.ignore_patterns('sets'))
    for f in os.listdir(case + '/constant'):
        if f != 'polyMesh': (shutil.copytree if os.path.isdir(f'{case}/constant/{f}') else shutil.copy)(f'{case}/constant/{f}', f'{work}/constant/{f}')
    shutil.copytree(case + '/system', work + '/system'); os.makedirs(f'{work}/{t}')
    for f in ('p', 'T', 'U'): shutil.copy(f'{case}/{t}/{f}', f'{work}/{t}/{f}')
    bnd = read_boundary(mesh); own = read_labels(mesh + '/owner')
    S = cell_state(case, t, (read_points(mesh), *read_faces(mesh), own, read_labels(mesh + '/neighbour')))
    Wv = S['W']
    s = [HDR % ('volVectorField', t, 'Urel') + 'internalField nonuniform List<vector> %d\n(' % len(Wv), *('(%r %r %r)' % tuple(r) for r in Wv.tolist()), ')\n;\nboundaryField\n{']
    for b in bnd:
        if b['type'] in ('cyclic', 'nonConformalCyclic', 'nonConformalError', 'empty', 'symmetryPlane', 'wedge'): s += [f'  {b["name"]} {{ type {b["type"]}; }}']; continue
        s += [f'  {b["name"]} {{ type calculated; value nonuniform List<vector> {b["n"]}\n(', *('(%r %r %r)' % tuple(r) for r in Wv[own[b['start']:b['start'] + b['n']]].tolist()), '); }']
    open(f'{work}/{t}/Urel', 'w').write('\n'.join(s + ['}']) + '\n')
    for fld in ('Mach', 'Mach_row'):
        v = S[fld]; s = [HDR % ('volScalarField', t, fld) + 'internalField nonuniform List<scalar> %d\n(' % len(v), *map(repr, v.tolist()), ')\n;\nboundaryField\n{']
        for b in bnd:
            if b['type'] in ('cyclic', 'nonConformalCyclic', 'nonConformalError', 'empty', 'symmetryPlane', 'wedge'): s += [f'  {b["name"]} {{ type {b["type"]}; }}']; continue
            vv = v[own[b['start']:b['start'] + b['n']]]
            s += [f'  {b["name"]} {{ type calculated; value nonuniform List<scalar> {b["n"]}\n(', *map(repr, vv.tolist()), '); }']
        s += ['}']; open(f'{work}/{t}/{fld}', 'w').write('\n'.join(s) + '\n')
    cmd = f". /opt/openfoam14/etc/bashrc ParaView_TYPE=none; foamToVTK -latestTime -fields '(p T U Urel Mach Mach_row)' > log.foamToVTK 2>&1"
    subprocess.run(['bash', '-c', cmd], cwd=work); print(open(work + '/log.foamToVTK').read()[-600:])
    pts = read_points(mesh); flat, off = read_faces(mesh)
    write_walls(f'{work}/VTK/walls_fullannulus.vtk', pts, flat, off, own, bnd, S)
    if slnpz is None: slnpz = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work', name + '_sl.npz')
    if os.path.exists(slnpz): write_lines(f'{work}/VTK/streamlines.vtk', slnpz)
    shutil.rmtree(work + '/' + t); shutil.rmtree(work + '/constant/polyMesh')    # keep VTK/ only in the archive
    arc = f'{out}/{name}_vtk.tar.gz'
    subprocess.run(['tar', '-czf', arc, '-C', work, 'VTK'], check=True); print(arc, os.path.getsize(arc) / 1e6, 'MB'); print(subprocess.run(['tar', '-tzf', arc], capture_output=True, text=True).stdout[:800])
if __name__ == '__main__': main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
