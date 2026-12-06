"""Synthetic-signal tests for the audio tachometer.

Tones are built by integrating instantaneous frequency (phase = 2*pi*int f dt).
White noise is scaled to the stated SNR relative to the TOTAL tone power.
"""
import os
import subprocess
import sys

import numpy as np
import pytest
from scipy.io import wavfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tach  # noqa: E402

FS = 44100


def synth(rpm_of_t, dur, teeth=240, blade_amps=(1.0, 0.5, 0.25), mesh_amp=0.5,
          shaft_amp=0.0, snr_db=0.0, seed=0, fs=FS, blades=4):
    """Return (samples, t, rpm_truth). Amplitudes are per-tone peak values."""
    rng = np.random.default_rng(seed)
    t = np.arange(int(dur * fs)) / fs
    rpm = rpm_of_t(t)
    rev_hz = rpm / 60.0
    phase_rev = 2 * np.pi * np.cumsum(rev_hz) / fs  # integral of f dt, per output rev
    x = np.zeros_like(t)
    power = 0.0
    tones = [(blades * (h + 1), a) for h, a in enumerate(blade_amps) if a > 0]
    if mesh_amp > 0:
        tones.append((teeth, mesh_amp))
    if shaft_amp > 0:
        tones.append((15, shaft_amp))
        tones.append((30, shaft_amp / 2))
    for mult, a in tones:
        if mult * rev_hz.max() < fs / 2:
            x += a * np.sin(mult * phase_rev + rng.uniform(0, 2 * np.pi))
            power += a * a / 2
    noise_pow = power / 10 ** (snr_db / 10)
    x += rng.normal(0, np.sqrt(noise_pow), x.size)
    return x, t, rpm


def run_profile(t, k=1e-4, peak=2600.0):
    """3 s spin-up, 10 s steady (slow +-1% wobble), 6 s coast d(rpm)/dt = -k rpm^2."""
    rpm = np.empty_like(t)
    up = t < 3
    st = (t >= 3) & (t < 13)
    co = t >= 13
    rpm[up] = peak * t[up] / 3
    rpm[st] = peak * (1 + 0.01 * np.sin(2 * np.pi * (t[st] - 3) / 7))
    n0 = peak * (1 + 0.01 * np.sin(2 * np.pi * 10 / 7))
    rpm[co] = 1.0 / (1.0 / n0 + k * (t[co] - 13))
    return rpm


def test_steady():
    x, _, _ = synth(lambda t: np.full_like(t, 2400.0), 6.0, blade_amps=(1.0,), snr_db=0.0)
    t, rpm, conf = tach.track_rpm(x, FS)
    s = tach.summarize(t, rpm, conf)
    assert s["steady_rpm"] == pytest.approx(2400, rel=0.01)


def test_run_profile():
    x, _, _ = synth(run_profile, 19.0, shaft_amp=0.8, snr_db=0.0, seed=3)
    t, rpm, conf = tach.track_rpm(x, FS)
    truth = run_profile(t)
    good = conf > 0.5
    assert good.mean() > 0.5, "too few confident frames"
    err = np.abs(rpm[good] - truth[good]) / truth[good]
    assert np.median(err) < 0.01
    s = tach.summarize(t, rpm, conf)
    assert s["steady_rpm"] == pytest.approx(2600, rel=0.02)
    assert s["coast_k"] is not None
    assert s["coast_k"] == pytest.approx(1e-4, rel=0.10)


def test_blade_pass_only():
    x, _, _ = synth(lambda t: np.full_like(t, 2400.0), 6.0, mesh_amp=0.0, snr_db=0.0, seed=1)
    t, rpm, conf = tach.track_rpm(x, FS)
    s = tach.summarize(t, rpm, conf)
    assert s["steady_rpm"] == pytest.approx(2400, rel=0.01)


def test_strong_second_harmonic():
    # second harmonic 6 dB (x2 amplitude) above the fundamental
    x, _, _ = synth(lambda t: np.full_like(t, 2400.0), 6.0, blade_amps=(1.0, 2.0),
                    mesh_amp=0.0, snr_db=0.0, seed=2)
    t, rpm, conf = tach.track_rpm(x, FS)
    s = tach.summarize(t, rpm, conf)
    assert s["steady_rpm"] == pytest.approx(2400, rel=0.01)


def test_other_gear():
    x, _, _ = synth(lambda t: np.full_like(t, 2880.0), 6.0, teeth=200, snr_db=0.0, seed=4)
    t, rpm, conf = tach.track_rpm(x, FS, teeth=200)
    s = tach.summarize(t, rpm, conf)
    assert s["steady_rpm"] == pytest.approx(2880, rel=0.01)


def test_silence():
    rng = np.random.default_rng(5)
    x = rng.normal(0, 0.3, 8 * FS)
    t, rpm, conf = tach.track_rpm(x, FS)
    assert conf.max() < 0.3
    s = tach.summarize(t, rpm, conf)
    assert s["steady_rpm"] is None


def test_paddle_power():
    assert tach.paddle_power_w(80, 2400) == pytest.approx(590, abs=15)
    assert tach.paddle_power_w(80, 4800) == pytest.approx(8 * tach.paddle_power_w(80, 2400))


def test_cli_writes_outputs(tmp_path):
    x, _, _ = synth(lambda t: np.full_like(t, 2400.0), 4.0, snr_db=0.0, seed=6)
    wav = tmp_path / "run.wav"
    wavfile.write(wav, FS, (x / np.abs(x).max() * 30000).astype(np.int16))
    out = tmp_path / "out"
    r = subprocess.run([sys.executable, tach.__file__, str(wav), "--out", str(out)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert (out / "rpm.csv").exists() and (out / "rpm.png").exists()
    assert "steady" in r.stdout.lower()
