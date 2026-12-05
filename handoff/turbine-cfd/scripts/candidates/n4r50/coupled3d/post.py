#!/usr/bin/env python3
"""usage: post.py CASE OUTDIR [label]  -> results fragments (OUTDIR/post_<label>.json) + images. Needs reconstructed latest time (post_run does it)."""
import sys, os, re, json, glob, subprocess, numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.tri as mtri
from matplotlib.path import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import geom
ENV = '. /opt/openfoam14/etc/bashrc ParaView_TYPE=none; '
RGAS = 8314.462 / 28.97; CP = 1004.5; GAM = CP / (CP - RGAS); PSI = 6894.757; OMEGA = 60000 * 2 * np.pi / 60
def sh(cmd, cwd):
    r = subprocess.run(['bash', '-c', ENV + cmd], cwd=cwd, capture_output=True, text=True)
    if r.returncode: print(r.stdout[-500:], r.stderr[-500:])
def latest(case):
    ts = [d for d in os.listdir(case) if re.fullmatch(r'[0-9]+', d) and d != '0']; return str(max(map(int, ts)))
def readfield(f):
    t = open(f).read(); i = t.index('internalField'); m = re.match(r'internalField\s+(uniform\s+([^;]+);|nonuniform\s+List<(\w+)>\s*(\d+)\s*\()', t[i:])
    if m.group(2) is not None: return ('u', m.group(2))
    n = int(m.group(4)); s = t[i + m.end():]; typ = m.group(3)
    if typ == 'scalar': return np.fromstring(s[:s.index('\n)')], sep=' ', count=n)
    s = s[:s.index('\n)')].replace('(', ' ').replace(')', ' '); return np.fromstring(s, sep=' ', count=3 * n).reshape(n, 3)
def load(case, t):
    d = f'{case}/{t}/'
    out = {k: readfield(d + k) for k in ('p', 'T', 'U', 'C', 'Vc')}
    for k in ('p', 'T', 'U'): assert not isinstance(out[k], tuple), k
    return out
def rd_dat(f):
    rows = []
    for l in open(f):
        if l.startswith('#') or not l.strip(): continue
        rows.append(re.sub(r'[()]', ' ', l).split())
    return np.array(rows, float)
def pp(case, name, fn):
    ds = sorted([d for d in os.listdir(f'{case}/postProcessing/{name}') if re.fullmatch(r'[0-9.]+', d)], key=float)
    parts = [rd_dat(f'{case}/postProcessing/{name}/{d}/{fn}') for d in ds]
    a = np.vstack(parts); _, idx = np.unique(a[:, 0], return_index=True)   # later restarts overwrite earlier rows with same iteration
    last = {}
    for k, row in enumerate(a): last[row[0]] = k
    return a[sorted(last.values())]
def parse_residuals(case):
    its = []; R = {}
    for lf in sorted(glob.glob(case + '/log.fluid_*'), key=lambda f: int(re.search(r'_(\d+)', f).group(1)) if re.search(r'_(\d+)$', f) else 0):
        it = 0
        for l in open(lf, errors='ignore'):
            if l.startswith('Time = '):
                it = int(float(l.split('=')[1].strip().rstrip('s')))
            m = re.search(r'Solving for (\w+), Initial residual = ([\d.e+-]+)', l)
            if m: R.setdefault(m.group(1), {})[it] = float(m.group(2))     # last solve per iteration wins (p corrector)
    return R

def main(case, outdir, label='run'):
    case = os.path.abspath(case); os.makedirs(outdir, exist_ok=True)
    L = json.load(open(case + '/layout.json')); rowsL = L['rows']; info = {i['name']: i for i in L['info']}
    t = latest(case)
    if not os.path.exists(f'{case}/{t}/Vc'):
        sh(f'postProcess -func writeCellCentres -latestTime > log.pp_C 2>&1; postProcess -func writeCellVolumes -latestTime > log.pp_V 2>&1', case)
    D = load(case, t); p, T, U, C, V = D['p'], D['T'], D['U'], D['C'], D['Vc']
    x = C[:, 0] * 1e3; r = np.hypot(C[:, 1], C[:, 2]) * 1e3; th = np.arctan2(C[:, 2], C[:, 1])
    rho = p / (RGAS * T)
    # rotor frame
    isR = np.zeros(len(p), bool); rowid = np.full(len(p), -1)
    for j, rw in enumerate(rowsL):
        m = (x >= rw['x_in']) & (x <= rw['x_out']); rowid[m] = j; isR |= m & (rw['kind'] == 'r')
    Urot = OMEGA * np.c_[np.zeros(len(p)), -C[:, 2], C[:, 1]]
    Wv = np.where(isR[:, None], U - Urot, U)                  # relative in rotors, absolute elsewhere
    a = np.sqrt(GAM * RGAS * T); Mach = np.linalg.norm(U, axis=1) / a; Mrel = np.linalg.norm(Wv, axis=1) / a
    Mrow = np.where(isR, Mrel, Mach)                          # absolute in stators, relative in rotors
    T0 = T + np.sum(U * U, 1) / (2 * CP); p0 = p * (T0 / T) ** (GAM / (GAM - 1))
    T0r = T + np.sum(Wv * Wv, 1) / (2 * CP); p0r = p * (T0r / T) ** (GAM / (GAM - 1))
    # ---- station averages (slab, rho*|Ux|*V weighted)
    def station(xs, rel=False, hw=0.4):
        m = np.abs(x - xs) < hw; w = rho[m] * np.abs(U[m, 0]) * V[m]; w = w / w.sum()
        g = lambda q: float((w * q[m]).sum())
        return dict(x_mm=float(xs), p_Pa=g(p), p_psia=g(p) / PSI, T_K=g(T), p0_Pa=g(p0r if rel else p0), T0_K=g(T0r if rel else T0), p0abs_Pa=g(p0), T0abs_K=g(T0),
                    Mach=g(Mrel if rel else Mach), Ux=g(U[:, 0]), alpha_abs_deg=float(np.degrees(np.arctan2(g(U[:, 2] * np.cos(th) - U[:, 1] * np.sin(th)), g(U[:, 0])))),
                    ncells=int(m.sum()))
    res = {'rows': {}, 'stages': {}}
    st = {}
    for j, rw in enumerate(rowsL):
        n = rw['name']; res['rows'][n] = dict(inlet=station(rw['x_in'] + 0.4 if j == 0 else rw['x_in']), exit=station(rw['x_out'] if j < len(rowsL) - 1 else rw['x_out'] - 0.4))
        m = rowid == j; res['rows'][n]['peak_Mach'] = float(Mrow[m].max()); res['rows'][n]['supersonic_cells'] = int((Mrow[m] > 1).sum()); res['rows'][n]['ncells'] = int(m.sum())
        res['rows'][n]['frame'] = 'relative' if rw['kind'] == 'r' else 'absolute'
        res['rows'][n]['peak_Mach_location'] = dict(zip(('x_mm', 'r_mm'), map(float, (x[m][Mrow[m].argmax()], r[m][Mrow[m].argmax()]))))
    # ---- stage quantities
    fl_in = pp(case, 'inletFlow', 'surfaceFieldValue.dat'); fl_out = pp(case, 'outletFlow', 'surfaceFieldValue.dat')
    md_in, md_out = abs(fl_in[-1, 1]), abs(fl_out[-1, 1])
    res['mass_flow_per_passage_in_kg_s'] = float(md_in); res['mass_flow_per_passage_out_kg_s'] = float(md_out); res['mass_flow_imbalance_pct'] = float(100 * (md_out - md_in) / md_in)
    res['mass_flow_x24_kg_s'] = float(24 * md_in)
    stages = sorted({rw['stage'] for rw in rowsL}); P = 0.0
    for s in stages:
        nn = [r_ for r_ in rowsL if r_['stage'] == s and r_['kind'] == 'n'][0]; rr = [r_ for r_ in rowsL if r_['stage'] == s and r_['kind'] == 'r'][0]
        s1 = station(nn['le'] - 2.0); s2 = station(nn['x_out']); s3 = station(rr['te'] + 2.0)
        mom = pp(case, f"forces_{rr['name']}", 'forces.dat')[-1]; momb = pp(case, f"forcesBlade_{rr['name']}", 'forces.dat')[-1]
        # columns: t, Fp(3) Fv(3), Mp(3) Mv(3)
        Mx = mom[7] + mom[10]; Mxb = momb[7] + momb[10]
        Ppass = Mx * OMEGA; P += Ppass * 24
        md = md_in
        res['stages'][str(s)] = dict(st1=s1, st2=s2, st3=s3, interstage_p2_psia=s2['p_psia'], exit_p3_psia=s3['p_psia'],
            reaction_pressure=(s2['p_Pa'] - s3['p_Pa']) / (s1['p_Pa'] - s3['p_Pa']), reaction_enthalpy=(s2['T_K'] - s3['T_K']) / (s1['T_K'] - s3['T_K']),
            torque_per_passage_Nm=float(Mx), torque_blade_only_per_passage_Nm=float(Mxb), power_x24_W=float(Ppass * 24),
            work_torque_kJ_kg=float(Ppass / md / 1e3), work_blade_only_kJ_kg=float(Mxb * OMEGA / md / 1e3), work_T0_kJ_kg=float(CP * (s1['T0abs_K'] - s3['T0abs_K']) / 1e3),
            p0_loss_nozzle_pct=float(100 * (s1['p0abs_Pa'] - s2['p0abs_Pa']) / s1['p0abs_Pa']), p0rel_loss_rotor_pct=float(100 * (station(rr['le'] - 1.0, True)['p0_Pa'] - station(rr['te'] + 2.0, True)['p0_Pa']) / station(rr['le'] - 1.0, True)['p0_Pa']))
    res['total_shaft_power_W'] = float(P); res['total_work_kJ_kg'] = float(P / (24 * md_in) / 1e3)
    sl = res['stages']; first, last = sl[str(stages[0])], sl[str(stages[-1])]
    pin0 = first['st1']['p0abs_Pa']; T0in = first['st1']['T0abs_K']; pout = last['st3']['p_Pa']
    wid = CP * T0in * (1 - (pout / pin0) ** ((GAM - 1) / GAM))
    res['ideal_work_total_to_static_kJ_kg'] = float(wid / 1e3); res['eta_ts_from_torque'] = float(res['total_work_kJ_kg'] * 1e3 / wid)
    res['eta_ts_from_T0'] = float(sum(v['work_T0_kJ_kg'] for v in sl.values()) * 1e3 / wid)
    res['peak_Mach_overall'] = max(v['peak_Mach'] for v in res['rows'].values()); res['any_supersonic'] = any(v['supersonic_cells'] > 0 for v in res['rows'].values())
    res['time_dir'] = t; res['ncells'] = int(len(p))
    json.dump(res, open(f'{outdir}/post_{label}.json', 'w'), indent=1)
    # =================== images ===================
    rm_of = lambda s: geom.ST[s]['rm']; rowsG = {rw['name']: rw for rw in geom.make_rows(stages)}
    rhub, ramps = geom.hub_profile(list(rowsG.values()))
    # plot coordinates: y = Yoff_row + rm*(theta - theta_in_row)
    Y = {}; yoff = 0.0
    for rw in rowsL:
        n = rw['name']; i = info[n]; Y[n] = yoff; yoff += rm_of(rw['stage']) * np.radians(i['theta_out_deg'] - i['theta_in_deg'])
    fig_w = 6 + 0.28 * (rowsL[-1]['x_out'] - rowsL[0]['x_in'])
    def bb_plot(fld, cmap, title, fname, vmin=None, vmax=None, cb='', levels=40):
        fig, ax = plt.subplots(figsize=(fig_w, 8)); allx, ally, allv = [], [], []
        for j, rw in enumerate(rowsL):
            n = rw['name']; i = info[n]; rm = rm_of(rw['stage']); h = geom.RTIP - geom.ST[rw['stage']]['rhub']
            m = (rowid == j) & (np.abs(r - (geom.RTIP - 0.5 * (geom.RTIP - rhub(x)))) < 0.12 * (geom.RTIP - rhub(x)) + 0.05)
            th0 = np.radians(i['theta_in_deg']); thw = (th[m] - th0 + np.pi) % (2 * np.pi) - np.pi      # unwrap about row inlet window start
            # theta within row is in [th0 - slack, th0 + (theta_out-theta_in)+15deg]; rebuild by choosing the branch that fits
            dth = np.radians(i['theta_out_deg'] - i['theta_in_deg']); thw = (th[m] - th0) % (2 * np.pi); thw = np.where(thw > np.pi + dth, thw - 2 * np.pi, thw)
            xx = x[m]; yy = Y[n] + rm * thw; vv = fld[m]; pitch = geom.ST[rw['stage']]['pitch']
            # blade polygon in plot coords
            ro = rowsG[n]; o = ro['prof']['outline'] + [ro['xshift'], 0]
            ylo = geom.write_geo(ro, 0.5, 0.1, 3, 2, '/tmp/claude-1000/s/351810409490/scratchpad/_g.geo')[0]
            poly0 = np.c_[o[:, 0], o[:, 1] - ylo + Y[n]]
            for k in (-1, 0, 1):
                ally.append(yy + k * pitch); allx.append(xx); allv.append(vv)
            ax._polys = getattr(ax, '_polys', []) + [poly0 + [0, k * pitch] for k in (-1, 0, 1)]
        X = np.concatenate(allx); Yp = np.concatenate(ally); Vv = np.concatenate(allv)
        tri = mtri.Triangulation(X, Yp); xc, yc = X[tri.triangles].mean(1), Yp[tri.triangles].mean(1)
        e = np.max([np.hypot(X[tri.triangles][:, a] - X[tri.triangles][:, b], Yp[tri.triangles][:, a] - Yp[tri.triangles][:, b]) for a, b in ((0, 1), (1, 2), (2, 0))], axis=0)
        mask = e > 1.0
        for pg in ax._polys: mask |= Path(pg).contains_points(np.c_[xc, yc])
        tri.set_mask(mask)
        cs = ax.tricontourf(tri, Vv, levels=levels, cmap=cmap, vmin=vmin, vmax=vmax)
        for pg in ax._polys: ax.fill(pg[:, 0], pg[:, 1], fc='0.25', ec='k', lw=0.4)
        for rw in rowsL: ax.axvline(rw['x_in'], color='w', lw=0.6, ls=':')
        for rw in rowsL: ax.text(0.5 * (rw['x_in'] + rw['x_out']), Y[rw['name']] - 1.2 * geom.ST[rw['stage']]['pitch'], rw['name'], ha='center', va='top', fontsize=10, color='k')
        ax.set_aspect('equal'); ax.set_xlabel('x [mm]'); ax.set_ylabel('tangential, r_mid*theta, rows chained [mm]')
        fig.colorbar(cs, ax=ax, label=cb, shrink=0.6, orientation='horizontal', pad=0.12); ax.set_title(title)
        fig.tight_layout(); fig.savefig(f'{outdir}/{fname}', dpi=110); plt.close(fig)
    bb_plot(Mrow, 'turbo', f'Mid-span Mach ({label}): absolute in nozzles, relative in rotors (3 passages shown)', f'mach_midspan_{label}.png', cb='Mach')
    bb_plot(p / PSI, 'viridis', f'Mid-span static pressure [psia] ({label})', f'pressure_midspan_{label}.png', cb='p [psia]')
    # meridional circumferential average: bin by (row, x-bin, spanwise layer) -> volume-weighted mean, plotted at mean (x, r)
    zeta = (geom.RTIP - r) / np.maximum(geom.RTIP - rhub(x), 1e-9); lay = np.zeros(len(p), int); key_row = np.maximum(rowid, 0)
    for j, rw in enumerate(rowsL):
        m = rowid == j; edges = np.r_[0, geom.zeta_levels(info[rw['name']]['nz'])]; lay[m] = np.clip(np.searchsorted(edges, zeta[m]) - 1, 0, len(edges) - 2)
    xb = np.floor((x - rowsL[0]['x_in']) / 0.4).astype(int); key = (key_row * 100 + lay) * 100000 + xb
    uk, inv = np.unique(key, return_inverse=True); ws = np.bincount(inv, V)
    mx = np.bincount(inv, V * x) / ws; mr = np.bincount(inv, V * r) / ws
    mer = lambda q: np.bincount(inv, V * q) / ws
    fig, axs = plt.subplots(2, 1, figsize=(24, 9), sharex=True)
    tri = mtri.Triangulation(mx, mr); ee = np.max([np.hypot(mx[tri.triangles][:, a_] - mx[tri.triangles][:, b_], mr[tri.triangles][:, a_] - mr[tri.triangles][:, b_]) for a_, b_ in ((0, 1), (1, 2), (2, 0))], axis=0); tri.set_mask(ee > 2.5)
    xs_ = np.linspace(rowsL[0]['x_in'], rowsL[-1]['x_out'], 1000)
    for ax, q, ttl, cm in ((axs[0], p / PSI, 'Circumferentially averaged static pressure [psia]', 'viridis'), (axs[1], Mrow, 'Circumferentially averaged Mach (absolute in nozzles, relative in rotors)', 'turbo')):
        cs = ax.tricontourf(tri, mer(q), levels=40, cmap=cm); ax.plot(xs_, rhub(xs_), 'k', lw=1.5); ax.axhline(geom.RTIP, color='k', lw=1.5)
        for rw in rowsL: ax.axvline(rw['x_in'], color='w', lw=0.6, ls=':'); ax.text(0.5 * (rw['x_in'] + rw['x_out']), geom.RTIP + 0.3, rw['name'], ha='center', fontsize=9)
        ax.set_ylabel('r [mm] (radial scale exaggerated)'); ax.set_title(ttl); fig.colorbar(cs, ax=ax, pad=0.01); ax.set_ylim(rhub(xs_).min() - 0.3, geom.RTIP + 1.0)
    axs[1].set_xlabel('x [mm]'); fig.tight_layout(); fig.savefig(f'{outdir}/meridional_{label}.png', dpi=110); plt.close(fig)
    # convergence
    R = parse_residuals(case)
    fig, axs = plt.subplots(3, 1, figsize=(11, 11), sharex=True)
    for k, d in R.items():
        if k in ('Uy', 'Uz'): continue
        its = sorted(d); axs[0].semilogy(its, [d[i] for i in its], label=k, lw=0.9)
    axs[0].legend(ncol=6, fontsize=8); axs[0].set_ylabel('initial residual'); axs[0].grid(alpha=.3)
    axs[1].plot(fl_in[:, 0], np.abs(fl_in[:, 1]) * 24, label='inlet x24'); axs[1].plot(fl_out[:, 0], np.abs(fl_out[:, 1]) * 24, label='outlet x24'); axs[1].set_ylabel('mass flow [kg/s]'); axs[1].legend(); axs[1].grid(alpha=.3)
    for rw in rowsL:
        if rw['kind'] == 'r':
            fm = pp(case, f"forces_{rw['name']}", 'forces.dat'); axs[2].plot(fm[:, 0], (fm[:, 7] + fm[:, 10]) * 24, label=f"torque {rw['name']} x24")
    axs[2].set_ylabel('torque about x [N m]'); axs[2].set_xlabel('iteration'); axs[2].legend(ncol=4, fontsize=8); axs[2].grid(alpha=.3)
    fig.tight_layout(); fig.savefig(f'{outdir}/convergence_{label}.png', dpi=100); plt.close(fig)
    print(json.dumps({k: v for k, v in res.items() if k not in ('rows',)}, indent=1)[:3000])
if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else 'run')
