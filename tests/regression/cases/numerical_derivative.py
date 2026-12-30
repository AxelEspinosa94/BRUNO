"""Golden regression cases for the legacy ``numerical_derivative`` module.

Inputs use the legacy input format. Optional keys: see
``tests/regression/cases/interpolation.py``.

Cases with a tiny ``h`` use polynomials on purpose: they only involve IEEE
arithmetic, so the catastrophic cancellation they show is the same on every
platform (with sin/exp, libm differences of 1 ulp get amplified by 1/h^k).
"""

DEFAULT_RTOL = 1e-9
DEFAULT_ATOL = 1e-12


def _case(case_id, method, function, x, h, **extra):
    input_data = {
        "calculation_mode": method,
        "function": function,
        "x": x,
        "h": h,
    }
    for key in ("y", "richardson_order"):
        if key in extra:
            input_data[key] = extra.pop(key)
    return {"id": case_id, "method": method, "input": input_data, **extra}


CASES = [
    # ------------------------------------------------------------------
    # First derivative
    # ------------------------------------------------------------------
    _case("forward-sin", "forward", "sin(x)", 1.0, 0.1),
    _case("forward-exp-small-h", "forward", "exp(x)", 0.0, 1e-3),
    _case("forward-cubic-tiny-h", "forward", "x**3", 1.0, 1e-8),
    # f(x0) is evaluated: 1/x at 0 fails during execution.
    _case(
        "forward-singular-point",
        "forward",
        "1/x",
        0.0,
        0.1,
        expect_error="ExecutionError",
    ),
    _case("backward-sin", "backward", "sin(x)", 1.0, 0.1),
    _case("backward-cubic", "backward", "x**3", 2.0, 0.5),
    # x0 - h = -0.05 is outside the domain of log: the value is NaN.
    _case("backward-log-domain-edge", "backward", "log(x)", 0.05, 0.1),
    _case("central-sin", "central", "sin(x)", 1.0, 0.1),
    _case("central-quadratic-exact", "central", "x**2 + 3*x", 2.0, 0.5),
    _case("central-cubic-tiny-h", "central", "x**3", 1.0, 1e-10),
    # f(x0) is not needed by the central formula: works around 1/x at 0.
    _case("central-around-singular-point", "central", "1/x", 0.0, 0.1),
    # ------------------------------------------------------------------
    # Richardson extrapolation
    # ------------------------------------------------------------------
    _case("richardson-sin-default-order", "richardson", "sin(x)", 1.0, 0.1),
    _case(
        "richardson-exp-order-4", "richardson", "exp(x)", 0.5, 0.2, richardson_order=4
    ),
    _case("richardson-order-1", "richardson", "cos(x)", 0.3, 0.1, richardson_order=1),
    _case(
        "richardson-order-zero",
        "richardson",
        "sin(x)",
        1.0,
        0.1,
        richardson_order=0,
        expect_error="ConstructionError",
    ),
    # ------------------------------------------------------------------
    # Higher-order derivatives
    # ------------------------------------------------------------------
    _case("second-forward-sin", "second_forward", "sin(x)", 1.0, 0.1),
    _case("second-forward-cubic", "second_forward", "x**3", 1.0, 0.25),
    _case("second-central-exp", "second_central", "exp(x)", 0.0, 0.1),
    _case("second-central-quartic-tiny-h", "second_central", "x**4", 1.0, 1e-5),
    _case("third-forward-sin", "third_forward", "sin(x)", 1.0, 0.1),
    _case("third-forward-cubic", "third_forward", "x**3", 2.0, 0.5),
    # ------------------------------------------------------------------
    # Partial derivatives
    # ------------------------------------------------------------------
    _case("partial-x-polynomial", "partial_x", "x**2*y", 1.0, 0.01, y=2.0),
    _case("partial-x-trig", "partial_x", "sin(x)*cos(y)", 0.5, 0.1, y=1.0),
    _case("partial-y-polynomial", "partial_y", "x**2*y**3", 1.0, 0.01, y=2.0),
    _case("partial-y-exp", "partial_y", "exp(x*y)", 0.5, 0.1, y=-1.0),
    _case(
        "partial-y-missing-y",
        "partial_y",
        "x*y",
        1.0,
        0.1,
        expect_error="ConstructionError",
    ),
    # ------------------------------------------------------------------
    # Rejected input
    # ------------------------------------------------------------------
    _case("zero-step", "central", "sin(x)", 1.0, 0.0, expect_error="ValidationError"),
    _case(
        "negative-step",
        "forward",
        "sin(x)",
        1.0,
        -0.1,
        expect_error="ValidationError",
    ),
    _case(
        "unknown-variable",
        "forward",
        "sin(z)",
        1.0,
        0.1,
        expect_error="ConstructionError",
    ),
    _case("caret-power", "forward", "x^2", 1.0, 0.1, expect_error="ValidationError"),
    _case(
        "unknown-method",
        "fourth_forward",
        "x**4",
        1.0,
        0.1,
        expect_error="ValidationError",
    ),
]
