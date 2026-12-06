#!/usr/bin/env python3
"""Audio tachometer: output-shaft rpm against time from a phone recording.

Tracks the paddle blade-pass tone (blades per output rev, harmonics 1-3) and
the gear-mesh whine (teeth per output rev, when below Nyquist). Every candidate
output speed is scored in every frame by how far each expected tone stands above
the local noise floor; a dynamic-programming pass picks a continuous path.

Depends on numpy, scipy, matplotlib; ffmpeg only for non-WAV input.
"""
import argparse
import io
import os
import shutil
import subprocess
import sys

import numpy as np
from scipy.io import wavfile

HOP_S = 0.05            # frame spacing
LONG_S = 0.15           # window for blade-pass harmonics
MESH_S = 0.04           # short window for the (fast-chirping) mesh tone
STEP = 0.0015           # candidate grid spacing (relative)
HARM_W = (1.0, 0.8, 0.6)  # blade harmonic weights (prefer the fundamental)
MESH_W = 1.0
Z_THRESH = 0.7          # log power-ratio floor below which a tone counts as nothing
Z_CAP = 4.0             # one tone cannot contribute more than this
JUMP_PEN = 0.05         # DP penalty per grid step of change between frames


# ---------------------------------------------------------------- input ----
def load_audio(path):
    """Return (mono float samples, fs). WAV is read directly; others via ffmpeg."""
    if path.lower().endswith((".wav", ".wave")):
        try:
            return _wav_to_mono(*_read_wav(path))
        except ValueError:
            pass  # exotic WAV encoding: try ffmpeg
    if shutil.which("ffmpeg") is None:
        raise RuntimeError(
            f"'{path}' is not a plain WAV file and ffmpeg was not found on PATH. "
            "Install ffmpeg (e.g. 'sudo apt install ffmpeg' or 'brew install ffmpeg'), "
            "or convert the recording to WAV first.")
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1",
                        "-f", "wav", "-acodec", "pcm_s16le", "pipe:1"],
                       capture_output=True)
    if p.returncode != 0 or not p.stdout:
        raise RuntimeError("ffmpeg could not decode the file: " + p.stderr.decode(errors="replace"))
    fs, x = wavfile.read(io.BytesIO(p.stdout))
    return _wav_to_mono(fs, x)


def _read_wav(path):
    fs, x = wavfile.read(path)
    return fs, x


def _wav_to_mono(fs, x):
    if np.issubdtype(x.dtype, np.integer):
        x = x.astype(np.float64) / np.iinfo(x.dtype).max if x.dtype != np.uint8 \
            else (x.astype(np.float64) - 128) / 128
    else:
        x = x.astype(np.float64)
    if x.ndim > 1:
        x = x.mean(axis=1)
    return x, int(fs)


# ------------------------------------------------------------- spectra -----
def _frames(x, centres, n):
    """Hann-windowed frames of length n centred on sample indices `centres`."""
    start = centres - n // 2
    idx = start[:, None] + np.arange(n)[None, :]
    seg = x[idx]
    seg = seg - seg.mean(axis=1, keepdims=True)
    return seg * np.hanning(n)[None, :]


def _power_spec(x, centres, win_s, fs):
    """Power spectrogram (frames x bins), bin spacing df, zero-padded 2x+ for interpolation."""
    n = int(round(win_s * fs))
    nfft = 1 << int(np.ceil(np.log2(n * 2)))
    out = np.empty((len(centres), nfft // 2 + 1), dtype=np.float32)
    for a in range(0, len(centres), 64):
        seg = _frames(x, centres[a:a + 64], n)
        out[a:a + 64] = np.abs(np.fft.rfft(seg, nfft, axis=1)) ** 2 / n
    return out, fs / nfft


def _floor(P, block=32):
    """Local noise floor (mean-equivalent) from block medians along frequency."""
    nb = P.shape[1] // block
    med = np.median(P[:, :nb * block].reshape(P.shape[0], nb, block), axis=2) / np.log(2)
    centres = (np.arange(nb) + 0.5) * block
    k = np.arange(P.shape[1])
    fl = np.empty(P.shape, dtype=np.float64)
    for i in range(P.shape[0]):
        fl[i] = np.interp(k, centres, med[i])
    return np.maximum(fl, 1e-14 * max(float(P.mean()), 1e-30))


class _Spec:
    """Power spectrogram with cumulative sums of power and noise floor for band ratios."""

    def __init__(self, x, centres, win_s, fs):
        P, self.df = _power_spec(x, centres, win_s, fs)
        self.nbin = P.shape[1]
        self.C = np.concatenate([np.zeros((P.shape[0], 1)), np.cumsum(P, axis=1, dtype=np.float64)], axis=1)
        self.Cf = np.concatenate([np.zeros((P.shape[0], 1)), np.cumsum(_floor(P), axis=1)], axis=1)

    def log_ratio(self, freqs, w_min_hz, w_rel):
        """log(band power / noise floor) at freqs, shape (M,) or (frames, M); band half-width
        max(w_min_hz, w_rel*f)."""
        freqs = np.broadcast_to(freqs, (self.C.shape[0],) + np.shape(freqs)[-1:])
        w = np.maximum(w_min_hz, w_rel * freqs)
        lo = np.clip(np.round((freqs - w) / self.df).astype(int), 0, self.nbin - 1)
        hi = np.clip(np.round((freqs + w) / self.df).astype(int) + 1, lo + 1, self.nbin)
        num = np.take_along_axis(self.C, hi, 1) - np.take_along_axis(self.C, lo, 1)
        den = np.take_along_axis(self.Cf, hi, 1) - np.take_along_axis(self.Cf, lo, 1)
        return np.log(np.maximum(num, 1e-300) / den)


# ------------------------------------------------------------ tracking -----
def track_rpm(samples, fs, teeth=240, blades=4, rpm_min=200, rpm_max=6000):
    """Return (time_s, output_rpm, confidence 0..1)."""
    x = np.asarray(samples, dtype=np.float64)
    if x.ndim > 1:
        x = x.mean(axis=1)
    half = int(round(LONG_S * fs)) // 2 + 1
    hop = int(round(HOP_S * fs))
    if x.size < 2 * half + hop:
        raise ValueError("recording too short to analyse")
    centres = np.arange(half, x.size - half, hop)
    time_s = centres / fs

    n_c = int(np.ceil(np.log(rpm_max / rpm_min) / np.log1p(STEP))) + 1
    cand = rpm_min * (1 + STEP) ** np.arange(n_c)
    rev_hz = cand / 60.0

    long_s = _Spec(x, centres, LONG_S, fs)
    mesh_s = _Spec(x, centres, MESH_S, fs)
    score = np.zeros((len(centres), n_c))
    wsum = np.zeros(n_c)
    for h, wgt in enumerate(HARM_W, start=1):
        f = blades * h * rev_hz
        ok = f < 0.45 * fs
        z = np.clip(long_s.log_ratio(np.where(ok, f, 0.0), 6.0, 0.015) - Z_THRESH, 0, Z_CAP)
        z[:, ~ok] = 0
        score += wgt * z
        wsum += wgt * ok
    mesh_f = teeth * rev_hz
    ok = mesh_f < 0.45 * fs
    z = np.clip(mesh_s.log_ratio(np.where(ok, mesh_f, 0.0), 40.0, 0.01) - Z_THRESH, 0, Z_CAP)
    z[:, ~ok] = 0
    score += MESH_W * z
    wsum += MESH_W * ok

    path = _viterbi(score)
    rpm = _refine(cand[path], long_s, mesh_s, fs, teeth, blades)
    s = score[np.arange(len(path)), path] / (Z_CAP * wsum[path])
    conf = np.clip((s - 0.15) / 0.35, 0, 1)
    return time_s, rpm, conf


def _refine(rpm0, long_s, mesh_s, fs, teeth, blades, span=0.03, step=0.001):
    """Sharpen the DP path: per frame, search +-span around it with narrow bands."""
    off = 1 + np.arange(-span, span + step / 2, step)
    r = rpm0[:, None] * off[None, :] / 60.0  # (frames, offsets) output rev/s
    tot = np.zeros(r.shape)
    for h, wgt in enumerate(HARM_W, start=1):
        f = blades * h * r
        tot += wgt * np.clip(long_s.log_ratio(np.minimum(f, 0.45 * fs), 3.0, 0.002), 0, 8) * (f < 0.45 * fs)
    f = teeth * r
    tot += MESH_W * np.clip(mesh_s.log_ratio(np.minimum(f, 0.45 * fs), 25.0, 0.004), 0, 8) * (f < 0.45 * fs)
    # smooth over the offset axis a little so single-bin noise spikes do not win
    k = np.ones(5) / 5
    tot = np.apply_along_axis(lambda v: np.convolve(v, k, mode="same"), 1, tot)
    return rpm0 * off[np.argmax(tot, axis=1)]


def _viterbi(score):
    """Max-sum path with L1 penalty on grid jumps."""
    T, N = score.shape
    idx = np.arange(N, dtype=np.float64)
    acc = np.empty_like(score)
    acc[0] = score[0]
    for t in range(1, T):
        prev = acc[t - 1]
        fwd = np.maximum.accumulate(prev + JUMP_PEN * idx) - JUMP_PEN * idx
        bwd = (np.maximum.accumulate((prev - JUMP_PEN * idx)[::-1]))[::-1] + JUMP_PEN * idx
        acc[t] = score[t] + np.maximum(fwd, bwd)
    path = np.empty(T, dtype=int)
    path[-1] = int(np.argmax(acc[-1]))
    for t in range(T - 2, -1, -1):
        j = path[t + 1]
        path[t] = int(np.argmax(acc[t] - JUMP_PEN * np.abs(idx - j)))
    return path


# ------------------------------------------------------------- summary -----
def summarize(time_s, rpm, conf, conf_min=0.5, band=0.025, min_steady_s=1.0):
    """Steady speed, steady interval, peak and coast-down constant k (d rpm/dt = -k rpm^2)."""
    out = {"steady_rpm": None, "steady_start_s": None, "steady_end_s": None,
           "peak_rpm": None, "coast_k": None}
    time_s, rpm, conf = map(np.asarray, (time_s, rpm, conf))
    good = conf >= conf_min
    if good.sum() < 5:
        return out
    tg, rg = time_s[good], rpm[good]
    dt = float(np.median(np.diff(time_s)))
    # peak: robust (5-frame median) maximum
    k = 5
    sm = np.array([np.median(rg[max(0, i - k // 2): i + k // 2 + 1]) for i in range(len(rg))])
    out["peak_rpm"] = float(sm.max())
    # steady: the speed holding the most confident frames within +-band
    lr = np.log(rg)
    counts = np.array([np.sum(np.abs(lr - v) <= band) for v in lr])
    centre = np.median(rg[np.abs(lr - lr[np.argmax(counts)]) <= band])
    inb = np.abs(np.log(rg / centre)) <= band
    # longest cluster allowing gaps up to 1 s
    ts = tg[inb]
    if ts.size == 0:
        return out
    splits = np.where(np.diff(ts) > 1.0)[0] + 1
    groups = np.split(np.arange(ts.size), splits)
    best = max(groups, key=lambda g: ts[g[-1]] - ts[g[0]] + dt)
    s0, s1 = ts[best[0]], ts[best[-1]]
    if s1 - s0 + dt < min_steady_s:
        return out
    sel = good & (time_s >= s0) & (time_s <= s1)
    sel &= np.abs(np.log(np.maximum(rpm, 1e-9) / centre)) <= band
    out["steady_rpm"] = float(np.median(rpm[sel]))
    out["steady_start_s"] = float(s0)
    out["steady_end_s"] = float(s1)
    out["coast_k"] = _coast_k(time_s, rpm, good, s1, out["steady_rpm"], dt)
    return out


def _coast_k(time_s, rpm, good, t_end, steady, dt):
    """Fit 1/rpm = 1/rpm0 + k t after the steady interval (equivalent to d rpm/dt = -k rpm^2)."""
    m = good & (time_s > t_end + 0.3) & (rpm < 0.97 * steady)
    if m.sum() < 10:
        return None
    t, y = time_s[m], 1.0 / rpm[m]
    if t[-1] - t[0] < 1.0:
        return None
    for _ in range(3):  # least squares with outlier trimming
        a, b = np.polyfit(t, y, 1)
        res = y - (a * t + b)
        keep = np.abs(res) <= 3 * max(1.4826 * np.median(np.abs(res)), 1e-12)
        if keep.all() or keep.sum() < 10:
            break
        t, y = t[keep], y[keep]
    a, b = np.polyfit(t, y, 1)
    return float(a) if a > 0 else None


# --------------------------------------------------------------- power -----
def paddle_power_w(width_mm, rpm, r_in=60, r_out=160, blades=4, cd=1.2, rho=1.2):
    """Flat-plate drag power: blades * cd * rho/2 * w * w_rad^3 * (r_out^4 - r_in^4)/4."""
    w = rpm * 2 * np.pi / 60
    ri, ro, wd = r_in / 1000.0, r_out / 1000.0, width_mm / 1000.0
    return blades * cd * 0.5 * rho * wd * w ** 3 * (ro ** 4 - ri ** 4) / 4


# ----------------------------------------------------------------- CLI -----
def _plot(path, x, fs, t, rpm, conf, blades, ratio):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    centres = np.round(t * fs).astype(int)
    P, df = _power_spec(x, centres, LONG_S, fs)
    fmax = float(np.clip(3.3 * blades * np.nanmax(rpm) / 60, 200, fs / 2))
    kmax = int(fmax / df)
    db = 10 * np.log10(P[:, :kmax].T + 1e-20)
    db -= np.median(db, axis=1, keepdims=True)  # whiten so tones stand out of the noise slope
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(11, 8), sharex=True)
    a1.imshow(db, origin="lower", aspect="auto", cmap="magma", vmin=0, vmax=30,
              extent=[t[0], t[-1], 0, kmax * df])
    hi = conf >= 0.5
    for h in (1, 2, 3):
        f = blades * h * rpm / 60
        a1.plot(np.where(hi, t, np.nan), f, color="cyan", lw=0.8, alpha=0.6,
                label="track (blade-pass harmonics 1-3)" if h == 1 else None)
    a1.set_ylim(0, fmax)
    a1.set_ylabel("Hz (whitened dB)")
    a1.legend(loc="upper right")
    a1.set_title("Spectrogram with tracked blade-pass harmonics (confident frames)")
    a2.plot(t, rpm, color="0.7", lw=1, label="all frames")
    a2.plot(np.where(hi, t, np.nan), rpm, color="C0", lw=2, label="confidence >= 0.5")
    a2.set_xlabel("time (s)")
    a2.set_ylabel("output rpm")
    a2.grid(alpha=0.3)
    a2.legend(loc="upper right")
    ax2 = a2.twinx()
    lo, up = a2.get_ylim()
    ax2.set_ylim(lo * ratio, up * ratio)
    ax2.set_ylabel(f"turbine rpm (x{ratio:g})")
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Output rpm vs time from an audio recording.")
    ap.add_argument("recording")
    ap.add_argument("--teeth", type=int, default=240)
    ap.add_argument("--blades", type=int, default=4)
    ap.add_argument("--ratio", type=float, default=15.0, help="turbine rpm / output rpm")
    ap.add_argument("--plates", type=int, default=80, choices=(80, 40, 0),
                    help="paddle plate width in mm (0 = bare arms)")
    ap.add_argument("--out", default=".")
    a = ap.parse_args(argv)

    try:
        x, fs = load_audio(a.recording)
        t, rpm, conf = track_rpm(x, fs, teeth=a.teeth, blades=a.blades)
    except (RuntimeError, ValueError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    s = summarize(t, rpm, conf)
    os.makedirs(a.out, exist_ok=True)
    np.savetxt(os.path.join(a.out, "rpm.csv"), np.column_stack([t, rpm, rpm * a.ratio, conf]),
               delimiter=",", header="time_s,output_rpm,turbine_rpm,confidence", comments="",
               fmt=["%.3f", "%.2f", "%.1f", "%.3f"])
    _plot(os.path.join(a.out, "rpm.png"), x, fs, t, rpm, conf, a.blades, a.ratio)

    if s["steady_rpm"] is None:
        print("No steady speed found (no confident, stable tone). Check rpm.png.")
        return 0
    print(f"steady output rpm : {s['steady_rpm']:.0f}  ({s['steady_rpm'] * a.ratio:.0f} turbine rpm)")
    print(f"steady interval   : {s['steady_start_s']:.1f} s to {s['steady_end_s']:.1f} s")
    print(f"peak output rpm   : {s['peak_rpm']:.0f}")
    if s["coast_k"] is not None:
        print(f"coast-down k      : {s['coast_k']:.3e} 1/(rpm s)   [d rpm/dt = -k rpm^2]")
    else:
        print("coast-down k      : none (no usable coast-down)")
    width = {80: 80, 40: 40, 0: 10}[a.plates]
    p = paddle_power_w(width, s["steady_rpm"], blades=a.blades)
    print(f"est. paddle power : {p:.0f} W at steady speed "
          f"({'bare arms' if a.plates == 0 else str(a.plates) + ' mm plates'}); uncertain by about +-40%")
    return 0


if __name__ == "__main__":
    sys.exit(main())
