"""
Unit tests for the ode_bvp constructor.

Reference problems from docs/theory/ode_bvp/:
  linear:    y'' = -2/x y' + 2/x² y + sin(ln x)/x²,  y(1) = 1, y(2) = 2
  nonlinear: y'' = (32 + 2x³ - y y')/8,              y(1) = 17, y(3) = 43/3
"""

import numpy as np
import pytest

from core.exceptions import ConstructionError
from core.ode_bvp.ode_bvp import BVP
from core.ode_bvp.utils.bvp import bvp_symbols, display_name

LINEAR = "-2/x*y1 + 2/x**2*y + sin(log(x))/x**2"
NONLINEAR = "(32 + 2*x**3 - y*y1)/8"


def make(**overrides):
    data = {
        "mode": "function",
        "calculation_mode": "finite_differences",
        "function": LINEAR,
        "bounds": [1, 2],
        "boundary": {"type": "dirichlet", "alpha": 1, "beta": 2},
        "step": {"mode": "fixed", "n": 10},
    }
    data.update(overrides)
    return data


# ---------------------------------------------------------------- notation
def test_symbols_by_derivative_order():
    assert bvp_symbols(2) == ["x", "y", "y1"]
    assert bvp_symbols(3) == ["x", "y", "y1", "y2"]
    assert [display_name(s) for s in ("y", "y1", "y2", "y3", "x")] == [
        "y",
        "y'",
        "y''",
        "y'''",
        "x",
    ]


# ---------------------------------------------------------------- linear problem
def test_linear_problem_is_detected_with_pqr():
    bvp = BVP(make())
    assert bvp.is_linear
    assert bvp.symbols == ["x", "y", "y1"]
    # values used in theory_finite-differences-bvp.md (first equation, x = 1.1)
    assert bvp.p(1.1) == pytest.approx(-1.8181818, abs=1e-7)
    assert bvp.q(1.1) == pytest.approx(1.6528926, abs=1e-7)
    assert bvp.r(1.1) == pytest.approx(0.0786495, abs=1e-7)


def test_pqr_reconstruct_f():
    bvp = BVP(make())
    x = np.linspace(1, 2, 7)
    y, y1 = np.cos(x), np.sin(x)
    assert np.allclose(bvp.p(x) * y1 + bvp.q(x) * y + bvp.r(x), bvp.f(x, y, y1))


def test_mesh_and_boundary():
    bvp = BVP(make())
    assert (bvp.a, bvp.b, bvp.alpha, bvp.beta, bvp.N) == (1.0, 2.0, 1.0, 2.0, 10)
    assert bvp.h == pytest.approx(0.1)
    assert bvp.x[0] == 1.0 and bvp.x[-1] == 2.0 and len(bvp.x) == 11
    assert bvp.boundary_type == "dirichlet"


# ---------------------------------------------------------------- nonlinear problem
def test_nonlinear_problem_and_partial_derivatives():
    bvp = BVP(
        make(
            calculation_mode="shooting",
            function=NONLINEAR,
            bounds=[1, 3],
            boundary={"alpha": 17, "beta": 43 / 3},
            step={"mode": "fixed", "h": 0.1},
        )
    )
    assert not bvp.is_linear and bvp.p is None and bvp.q is None and bvp.r is None
    assert bvp.N == 20
    # exact solution y = x² + 16/x at x = 1: y = 17, y' = -14, y'' = 34
    assert bvp.f(1.0, 17.0, -14.0) == pytest.approx(34.0)
    assert bvp.f_y(1.0, 17.0, -14.0) == pytest.approx(14 / 8)  # f_y  = -y'/8
    assert bvp.f_y1(1.0, 17.0, -14.0) == pytest.approx(-17 / 8)  # f_y1 = -y/8


@pytest.mark.parametrize(
    "function, linear",
    [
        ("3", True),  # constant
        ("x**2", True),  # f(x) only
        ("y", True),  # y'' = y
        ("sin(x)*y + exp(x)*y1", True),  # variable coefficients
        ("y1 - 2*(y - x)", True),  # needs expansion
        ("y**2", False),
        ("y*y1", False),
        ("sin(y)", False),
        ("y1**2 + x", False),
        ("Piecewise((y, x < 1), (2*y, True))", True),
    ],
)
def test_linearity_detection(function, linear):
    assert BVP(make(function=function, bounds=[0, 2])).is_linear is linear


def test_callables_are_vectorized_and_broadcast_constants():
    bvp = BVP(make(function="3", bounds=[0, 1], step={"mode": "fixed", "n": 4}))
    x = bvp.x
    assert np.array_equal(bvp.f(x, x, x), np.full(5, 3.0))
    assert np.array_equal(bvp.f_y(x, x, x), np.zeros(5))
    assert np.array_equal(bvp.r(x), np.full(5, 3.0))
    assert np.array_equal(bvp.p(x), np.zeros(5))


def test_equation_latex_uses_primes():
    bvp = BVP(make(function=NONLINEAR, bounds=[1, 3]))
    assert bvp.equation.startswith("y'' = ")
    assert "y'" in bvp.equation[6:] and "y_{1}" not in bvp.equation


# ---------------------------------------------------------------- iteration settings
def test_iteration_defaults():
    assert BVP(make()).iteration == {
        "method": "newton",
        "tol": 1e-10,
        "max_iter": 50,
        "initial_slope": None,
    }


def test_iteration_overrides():
    it = BVP(
        make(
            iteration={
                "method": "secant",
                "tol": 1e-8,
                "max_iter": 20,
                "initial_slope": -14,
            }
        )
    ).iteration
    assert it == {"method": "secant", "tol": 1e-8, "max_iter": 20, "initial_slope": -14}


# ---------------------------------------------------------------- invalid inputs
@pytest.mark.parametrize(
    "overrides, match",
    [
        ({"calculation_mode": "rk4"}, "Not supported method"),
        ({"calculation_mode": None}, "Not supported method"),
        ({"mode": "table"}, "mode='function'"),
        ({"function": None}, "'function' as a string"),
        ({"function": ["y", "y1"]}, "'function' as a string"),
        ({"function": ""}, "non-empty"),
        ({"function": "y'' + y"}, "without quotes"),
        ({"function": "-y' + y"}, "without quotes"),
        ({"function": "y2 + y"}, "left-hand side"),
        ({"function": "yp + y"}, "unknown symbols"),
        ({"function": "y + z"}, "unknown symbols"),
        ({"function": "y +* 2"}, "Could not parse"),
        ({"bounds": None}, "Bounds"),
        ({"bounds": [2, 1]}, "Invalid interval"),
        ({"bounds": [[0, 1], [0, 1]]}, "single interval"),
        ({"boundary": None}, "'boundary'"),
        ({"boundary": {"alpha": 1}}, "beta"),
        ({"boundary": {"alpha": "1", "beta": 2}}, "finite number"),
        ({"boundary": {"alpha": float("inf"), "beta": 2}}, "finite number"),
        ({"boundary": {"type": "neumann", "alpha": 0, "beta": 0}}, "not supported yet"),
        ({"step": None}, "Missing 'step'"),
        ({"step": {"mode": "fixed"}}, "exactly one of"),
        ({"step": {"mode": "fixed", "h": 0.3}}, "not an integer"),
        (
            {
                "step": {
                    "mode": "adaptive",
                    "tol": 1e-6,
                    "h0": 0.1,
                    "hmin": 1e-3,
                    "hmax": 0.5,
                }
            },
            "fixed step",
        ),
        ({"iteration": "newton"}, "dictionary"),
        ({"iteration": {"method": "bisection"}}, "Invalid iteration method"),
        ({"iteration": {"tol": 0}}, "'tol'"),
        ({"iteration": {"max_iter": 2.5}}, "'max_iter'"),
        ({"iteration": {"max_iter": True}}, "'max_iter'"),
        ({"iteration": {"initial_slope": "x"}}, "'initial_slope'"),
        ({"iteration": {"maxiter": 10}}, "Unknown keys"),
    ],
)
def test_invalid_inputs(overrides, match):
    with pytest.raises(ConstructionError, match=match):
        BVP(make(**overrides))
