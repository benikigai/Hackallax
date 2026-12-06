import functools
import math

import cadquery as cq
import pytest

import build as b

TOL = 0.01  # mm^3
BED = (350.0, 320.0)


@functools.lru_cache(maxsize=None)
def parts():
    return b.build_parts()


def plates4(name="plate_80"):
    p = parts()[name]
    return [p.rotate((0, 0, 0), (0, 0, 1), 90 * k) for k in range(4)]


def test_part_names():
    assert set(parts()) == {"housing", "spline_adapter", "spider", "spacer", "plate_80", "plate_40", "bare_arm_plug"}


@pytest.mark.parametrize("name", ["housing", "spline_adapter", "spider", "spacer", "plate_80", "plate_40", "bare_arm_plug"])
def test_bed_fit(name):
    x, y, _ = b.print_footprint(name)
    assert (x <= BED[0] and y <= BED[1]) or (y <= BED[0] and x <= BED[1]), (name, x, y)


def test_no_mutual_interference():
    p = parts()
    for a, c in (("housing", "spline_adapter"), ("housing", "spider"), ("spline_adapter", "spider")):
        assert b.overlap(p[a], p[c]) < TOL, (a, c)
    for pl in plates4():
        assert b.overlap(pl, p["housing"]) < TOL
        assert b.overlap(pl, p["spider"]) < TOL      # plate sits in the slot with clearance


def test_spline_fits_gear():
    # crop the real gear to a cylinder around the bore: same bore faces, far fewer teeth to boolean
    gear = b.gear_240_in_frame()
    crop = cq.Workplane("XY", origin=(0, 0, -40)).circle(30).extrude(40).val().intersect(gear)
    assert crop.Volume() > 1000
    adapter = parts()["spline_adapter"]
    assert b.overlap(adapter, crop) < TOL
    grown = b.spline_solid(-33.2, 6.8, grow=0.2)
    assert b.overlap(grown, crop) > 1.0


def test_clears_blockout():
    h = parts()["housing"]
    for name, s in b.team_solids():
        assert b.overlap(h, s) < TOL, name
    # swept volume of everything that turns with the paddle
    swept = (b._cyl(b.ARM_R, b.ARM_Z0, b.ARM_Z1)
             .union(b._cyl(160, 61, 141).cut(b._cyl(60, 60, 142)))
             .union(b._cyl(15, 94, 126)))
    for name, s in b.team_solids():
        assert b.overlap(swept, s) < TOL, name
    assert b.overlap(swept, h) < TOL
    assert b.overlap(swept, parts()["spline_adapter"]) < TOL
    # the whole Ø340 envelope z 55..147 minus the tower region
    env = b._cyl(170, 55, 147).cut(b._cyl(25, 54, 94.01))
    for name, s in b.team_solids():
        assert b.overlap(env, s) < TOL, name
    assert b.overlap(env, h) < TOL


def test_bolt_pattern():
    h, plate = parts()["housing"], b.plate_solid()
    for x, y in b.PLATE_HOLES:
        pin = b._cyl(2.5, -b.plate_top_z() * 0 - 3.175, 9, x, y)     # Ø5 from the far plate face into the insert
        assert b.overlap(pin, plate) < TOL, (x, y)
        assert b.overlap(pin, h) < TOL, (x, y)
        # insert hole really is open: Ø6.4 x 9 void at the plate face
        assert b.overlap(b._cyl(3.2, 0.01, 8.99, x, y), h) < TOL
        # and bosses surround it
        assert b.overlap(b._cyl(8, 0.01, 11.99, x, y), h) > 1000


def test_rotating_clearance():
    h = parts()["housing"]
    rot = [parts()["spline_adapter"], parts()["spacer"], parts()["spider"]] + plates4()
    for w in rot:
        d, p1, p2 = b.min_distance(w, h)
        assert d >= 1.0, (d, p1, p2)


def test_paddle_power():
    assert abs(b.paddle_power_w(80, 2400) - 590) <= 15
    assert abs(b.paddle_power_w(40, 2400) / b.paddle_power_w(80, 2400) - 0.5) < 1e-9
    assert abs(b.paddle_power_w(80, 4800) / b.paddle_power_w(80, 2400) - 8.0) < 1e-9
