"""Checks for the nozzle exit plug.  Run: python -m pytest -s test_build.py

The first run reads the 24 MB STEP (about 40 s); the L1 solid is then cached as a BREP in the
temp dir.  Measured numbers are printed (use -s).
"""
import math

import pytest
from OCP.BRepExtrema import BRepExtrema_DistShapeShape

import build as B

TOL_VOL = 1e-3


@pytest.fixture(scope="module")
def p():
    return B.passage()


@pytest.fixture(scope="module")
def plug():
    return B.make_plug()["plug"]


def test_radii_and_throat_measured(p):
    assert p["rh"] == pytest.approx(26.75, abs=1e-3)
    assert p["rt"] == pytest.approx(31.75, abs=1e-3)
    assert 2.3 < p["throat_width"] < 2.6          # survey: 2.44 mm
    print(f"\nthroat width {p['throat_width']:.3f} mm, screw direction {p['alpha']:.2f} deg from tangential")


def test_single_valid_solid(plug):
    assert len(plug.Solids()) == 1
    assert plug.isValid()
    print(f"\nplug volume {plug.Volume():.2f} mm3")


def test_no_interference_installed(plug, p):
    v = plug.intersect(p["l1"]).Volume()
    print(f"\nplug ^ L1 volume {v:.2e} mm3")
    assert v < TOL_VOL


def test_glue_gap(plug, p):
    ds = BRepExtrema_DistShapeShape(plug.wrapped, p["l1"].wrapped)
    ds.Perform()
    print(f"\nmin plug-to-L1 distance {ds.Value():.4f} mm (GLUE_GAP {B.GLUE_GAP})")
    assert ds.Value() >= B.GLUE_GAP - 1e-4         # fuzzy-boolean tolerance 1e-6


def test_stays_below_exit_face(plug):
    zmax = plug.BoundingBox().zmax
    print(f"\nplug max z {zmax:.6f}, gap to rotor {B.Z_ROTOR - zmax:.3f} mm")
    assert zmax <= B.Z_EXIT - B.RECESS + 1e-6
    assert B.Z_ROTOR - zmax >= 1.2


def test_passage_closed(plug, p):
    c = B.closure(p, plug)
    print(f"\nthroat area {c['a_throat']:.3f} mm2 (perimeter {c['per_throat']:.2f} mm); open area left "
          f"{c['a_open']:.3f} mm2; glue-gap ring {c['ring']:.3f} mm2")
    assert c["a_throat"] > 8.0
    assert c["a_open"] <= 1.3 * c["ring"]


def test_insertion_motion(plug, p):
    res = B.insertion_sweep(plug, p)
    print(f"\n{len(res)} steps, backing out along {p['alpha']:.2f} deg screw; "
          f"max interference {max(v for _, v in res):.2e} mm3")
    assert len(res) >= 20
    assert max(v for _, v in res) < TOL_VOL
    # fully clear at the end: plug entirely above the exit plane
    last = B.screw(plug, res[-1][0], p["dvec"], p["rm"])
    assert last.BoundingBox().zmin >= B.Z_EXIT - 1e-6


@pytest.mark.parametrize("dev", [-0.4, 0.4])
def test_insertion_motion_tolerant_to_angle(plug, p, dev):
    """The pull direction is not knife-edge: +-0.4 deg still clears (< 1e-3 mm3 at every step)."""
    import numpy as np
    q = dict(p)
    a = math.radians(p["alpha"] + dev)
    q["dvec"] = np.array([math.cos(a), math.sin(a)])
    res = B.insertion_sweep(plug, q)
    print(f"\n{dev:+.1f} deg: max interference {max(v for _, v in res):.2e} mm3")
    assert max(v for _, v in res) < TOL_VOL


def test_bond_area(plug, p):
    a = B.bond_area(plug, p["l1"])
    print(f"\nbond area {a:.1f} mm2")
    assert a >= 40.0


def test_min_wall(plug):
    t = B.min_wall(plug)
    print(f"\nmin wall (inward normal rays, edge samples skipped) {t:.3f} mm")
    assert t >= B.MIN_WALL


def test_pick_hole_policy(plug):
    h = B.make_plug()["hole"]
    print(f"\npick hole: {h}")
    if h["added"]:
        assert h["wall_left_mm"] >= B.HOLE_MIN_REMAIN
