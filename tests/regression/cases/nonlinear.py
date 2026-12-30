"""Golden regression cases for the legacy ``nonlinear`` module.

Inputs use the legacy input format (``mode`` is always "function"). The golden
output includes the iterates, so a refactor that changes the stopping rule or
the iteration count shows up as a regression. Optional keys: see
``tests/regression/cases/interpolation.py``.
"""

DEFAULT_RTOL = 1e-9
DEFAULT_ATOL = 1e-12

BISECTION_ENDPOINT_BUG = (
    "Bisection does not detect a root at an endpoint: f(a) = 0 makes "
    "f(a)*f(c) = 0, so the interval always moves right and the method "
    "returns a point near b, where f(b) != 0"
)


def _case(case_id, method, function, **params):
    expect = {
        key: params.pop(key)
        for key in (
            "expect_error",
            "rtol",
            "atol",
            "legacy_bug",
            "corrected_output",
            "ignore",
        )
        if key in params
    }
    input_data = {
        "mode": "function",
        "calculation_mode": method,
        "function": function,
        **params,
    }
    return {"id": case_id, "method": method, "input": input_data, **expect}


CASES = [
    # ------------------------------------------------------------------
    # Bisection
    # ------------------------------------------------------------------
    _case("bisection-sqrt2", "bisection", "x**2 - 2", interval=[0, 2]),
    _case(
        "bisection-cos-tight-tol",
        "bisection",
        "cos(x) - x",
        interval=[0, 1],
        tol=1e-10,
        max_iter=100,
    ),
    _case(
        "bisection-root-at-left-end",
        "bisection",
        "x**2 - 4",
        interval=[2, 3],
        tol=1e-8,
        max_iter=100,
        legacy_bug=BISECTION_ENDPOINT_BUG,
        corrected_output={"value": 2.0},
        # A fixed bisection stops at once (or within a few steps): its iterates
        # cannot match the legacy ones.
        ignore=["iterations", "vector", "table"],
    ),
    _case("bisection-root-at-midpoint", "bisection", "x - 1", interval=[0, 2]),
    _case(
        "bisection-same-sign",
        "bisection",
        "x**2 + 1",
        interval=[-1, 1],
        expect_error="ExecutionError",
    ),
    _case(
        "bisection-max-iter-too-small",
        "bisection",
        "x**2 - 2",
        interval=[0, 2],
        tol=1e-12,
        max_iter=5,
        expect_error="ExecutionError",
    ),
    _case(
        "bisection-missing-interval",
        "bisection",
        "x**2 - 2",
        expect_error="ConstructionError",
    ),
    # ------------------------------------------------------------------
    # False position (regula falsi)
    # ------------------------------------------------------------------
    _case("false-position-sqrt2", "false_position", "x**2 - 2", interval=[0, 2]),
    _case(
        "false-position-cubic",
        "false_position",
        "x**3 - x - 2",
        interval=[1, 2],
        tol=1e-10,
        max_iter=200,
    ),
    _case(
        "false-position-root-at-left-end",
        "false_position",
        "x**2 - 4",
        interval=[2, 3],
    ),
    # One endpoint stays fixed: convergence is slow (stagnation).
    _case(
        "false-position-stagnation",
        "false_position",
        "x**10 - 1",
        interval=[0, 1.3],
        tol=1e-6,
        max_iter=20,
        expect_error="ExecutionError",
    ),
    _case(
        "false-position-same-sign",
        "false_position",
        "exp(x)",
        interval=[0, 1],
        expect_error="ExecutionError",
    ),
    # ------------------------------------------------------------------
    # Newton-Raphson
    # ------------------------------------------------------------------
    _case("newton-sqrt2", "newton", "x**2 - 2", x0=1.0),
    _case("newton-cos", "newton", "cos(x) - x", x0=0.5, tol=1e-12),
    # Double root: linear convergence, many iterations.
    _case(
        "newton-double-root",
        "newton",
        "(x - 1)**2",
        x0=2.0,
        tol=1e-8,
        max_iter=100,
    ),
    _case("newton-x0-is-root", "newton", "x**2 - 4", x0=2.0),
    _case(
        "newton-zero-derivative",
        "newton",
        "x**2 - 2",
        x0=0.0,
        expect_error="ExecutionError",
    ),
    # x0 = 0 cycles between 0 and 1.
    _case(
        "newton-cycle",
        "newton",
        "x**3 - 2*x + 2",
        x0=0.0,
        max_iter=30,
        expect_error="ExecutionError",
    ),
    _case(
        "newton-missing-x0",
        "newton",
        "x**2 - 2",
        expect_error="ConstructionError",
    ),
    # ------------------------------------------------------------------
    # Secant
    # ------------------------------------------------------------------
    _case("secant-sqrt2", "secant", "x**2 - 2", x0=1.0, x1=2.0),
    _case("secant-exp", "secant", "exp(-x) - x", x0=0.0, x1=1.0, tol=1e-12),
    _case("secant-far-start", "secant", "x**3 - 8", x0=10.0, x1=9.0, max_iter=100),
    _case(
        "secant-equal-points",
        "secant",
        "x**2 - 2",
        x0=1.0,
        x1=1.0,
        expect_error="ExecutionError",
    ),
    # ------------------------------------------------------------------
    # Fixed point
    # ------------------------------------------------------------------
    _case("fixed-point-cos", "fixed_point", "cos(x) - x", g="cos(x)", x0=0.5),
    _case(
        "fixed-point-babylonian-sqrt2",
        "fixed_point",
        "x**2 - 2",
        g="(x + 2/x)/2",
        x0=1.0,
        tol=1e-12,
    ),
    _case(
        "fixed-point-slow-contraction",
        "fixed_point",
        "x - 0.9*x - 0.1",
        g="0.9*x + 0.1",
        x0=0.0,
        tol=1e-8,
        max_iter=500,
    ),
    _case(
        "fixed-point-divergent-g",
        "fixed_point",
        "x**2 - 2",
        g="x**2 + x - 2",
        x0=1.0,
        expect_error="ExecutionError",
    ),
    _case(
        "fixed-point-max-iter-too-small",
        "fixed_point",
        "cos(x) - x",
        g="cos(x)",
        x0=0.5,
        tol=1e-12,
        max_iter=3,
        expect_error="ExecutionError",
    ),
    _case(
        "fixed-point-missing-g",
        "fixed_point",
        "cos(x) - x",
        x0=0.5,
        expect_error="ConstructionError",
    ),
    _case(
        "unknown-method",
        "brent",
        "x**2 - 2",
        interval=[0, 2],
        expect_error="ValidationError",
    ),
]
