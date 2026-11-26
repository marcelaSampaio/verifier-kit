import math

import pytest

from verifier_kit import Measurement, failed


def test_upper_bound():
    m = Measurement("deviation", 0.5, 1.0)
    assert m.ok
    assert m.margin == pytest.approx(0.5)
    assert m.ratio == pytest.approx(0.5)


def test_upper_bound_broken():
    m = Measurement("deviation", 2.0, 1.0)
    assert not m.ok
    assert m.margin == pytest.approx(-1.0)


def test_lower_bound():
    assert Measurement("distance", 1.5, 1.0, ">=").ok
    assert not Measurement("distance", 0.5, 1.0, ">=").ok


def test_nan_never_passes():
    m = Measurement("deviation", float("nan"), 1.0)
    assert not m.ok
    assert m.margin == -math.inf


def test_infinity_never_passes():
    assert not Measurement("deviation", float("inf"), 1.0).ok


def test_failed_measurement_carries_the_reason():
    m = failed("deviation", "output was not a polygon")
    assert not m.ok
    assert "not a polygon" in m.render()
    assert m.ratio is None


def test_render_is_readable():
    assert Measurement("max deviation", 0.414214, 1e-6, unit="units").render() == (
        "max deviation 0.414214 units <= 1.00e-06 units"
    )
