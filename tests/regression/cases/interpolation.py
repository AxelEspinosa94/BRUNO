"""Golden regression cases for the legacy ``interpolation`` module.

Inputs use the legacy input format, with one change so they can live in JSON:
table data is ``{column: [values]}`` instead of a DataFrame (the test's
``adapt_input`` builds the DataFrame).

Optional keys per case (see tests/regression/README.md):
- ``expect_error``: exception type the legacy is expected to raise; the generator
  refuses to write the golden file if the legacy behaves differently.
- ``rtol`` / ``atol``: override the module defaults.
- ``legacy_bug`` + ``corrected_output``: documented legacy bug and the correct
  values of the affected fields.
- ``ignore``: with ``legacy_bug``, output fields that may legitimately differ
  once the bug is fixed (e.g. iterations). Every other field is compared.
"""

DEFAULT_RTOL = 1e-9
DEFAULT_ATOL = 1e-12

# Hermite: the legacy builds the divided-difference table wrong (Q[2i][1] is
# never set to f'(x_i), and Q[2i+1][1] is overwritten), so f'(x) is ignored.
# Corrected values are those of the osculating polynomial (exact for
# polynomials of degree <= 2n - 1; for sin, solved exactly with sympy).
HERMITE_BUG = (
    "Hermite ignores the derivative column: the divided-difference table "
    "never stores f'(x_i), so the result is not the osculating polynomial"
)

RUNGE = "1/(1 + 25*x**2)"


def _table(x, fx, dfx=None):
    data = {"x": list(x), "f(x)": list(fx)}
    if dfx is not None:
        data["f'(x)"] = list(dfx)
    return data


def _table_case(case_id, method, data, xk, **extra):
    return {
        "id": case_id,
        "method": method,
        "input": {
            "mode": "table",
            "calculation_mode": method,
            "data": data,
            "xk": xk,
        },
        **extra,
    }


def _function_case(case_id, method, function, interval, step, xk, **extra):
    key = "function" if method == "hermite" else "data"
    return {
        "id": case_id,
        "method": method,
        "input": {
            "mode": "function",
            "calculation_mode": method,
            key: function,
            "interval": interval,
            "step": step,
            "xk": xk,
        },
        **extra,
    }


CASES = [
    # ------------------------------------------------------------------
    # Lagrange
    # ------------------------------------------------------------------
    _table_case(
        "lagrange-quadratic-table", "lagrange", _table([1, 2, 4], [1, 4, 16]), 3.0
    ),
    _function_case("lagrange-sin-function", "lagrange", "sin(x)", [0, 2], 0.5, 1.3),
    _table_case("lagrange-min-nodes-2", "lagrange", _table([0, 2], [1, 5]), 0.5),
    _table_case("lagrange-single-node", "lagrange", _table([1.0], [3.0]), 5.0),
    _table_case(
        "lagrange-xk-at-left-end", "lagrange", _table([1, 2, 4], [1, 4, 16]), 1.0
    ),
    _table_case(
        "lagrange-extrapolation", "lagrange", _table([1, 2, 4], [1, 4, 16]), 6.0
    ),
    _function_case(
        "lagrange-runge-11-nodes",
        "lagrange",
        RUNGE,
        [-1, 1],
        0.2,
        0.9,
        rtol=1e-7,
        atol=1e-10,
    ),
    _table_case(
        "lagrange-duplicate-x",
        "lagrange",
        _table([0, 1, 1], [0, 1, 2]),
        0.5,
        expect_error="ValidationError",
    ),
    _table_case(
        "lagrange-unsorted-x",
        "lagrange",
        _table([2, 0, 1], [4, 0, 1]),
        0.5,
        expect_error="ValidationError",
    ),
    _table_case(
        "lagrange-missing-value",
        "lagrange",
        _table([0, 1, 2], [0, None, 4]),
        0.5,
        expect_error="ValidationError",
    ),
    _table_case(
        "lagrange-xk-not-numeric",
        "lagrange",
        _table([0, 1, 2], [0, 1, 4]),
        "1.5",
        expect_error="ValidationError",
    ),
    # ------------------------------------------------------------------
    # Newton (divided differences)
    # ------------------------------------------------------------------
    _table_case(
        "newton-cubic-table", "newton", _table([0, 1, 2, 3], [1, 0, 5, 22]), 1.5
    ),
    _function_case("newton-exp-function", "newton", "exp(x)", [0, 1], 0.25, 0.6),
    _table_case("newton-min-nodes-2", "newton", _table([0, 2], [1, 5]), 0.5),
    _table_case(
        "newton-xk-at-right-end", "newton", _table([0, 1, 2, 3], [1, 0, 5, 22]), 3.0
    ),
    _function_case(
        "newton-runge-11-nodes",
        "newton",
        RUNGE,
        [-1, 1],
        0.2,
        0.9,
        rtol=1e-7,
        atol=1e-10,
    ),
    # np.arange(a, b + step, step) with a float step: freezes which nodes
    # (and how many) the legacy builds near the right end of the interval.
    _function_case(
        "newton-float-step-interval-end", "newton", "cos(x)", [0, 1], 0.1, 0.95
    ),
    _function_case(
        "newton-reversed-interval",
        "newton",
        "x**2",
        [1, 0],
        0.25,
        0.5,
        expect_error="ValidationError",
    ),
    # ------------------------------------------------------------------
    # Natural cubic spline
    # ------------------------------------------------------------------
    _table_case(
        "spline-sin-table",
        "spline_cubic",
        _table(
            [0, 0.5, 1, 1.5, 2],
            [
                0.0,
                0.479425538604203,
                0.841470984807897,
                0.997494986604054,
                0.909297426825682,
            ],
        ),
        1.3,
    ),
    _function_case("spline-exp-function", "spline_cubic", "exp(x)", [0, 2], 0.5, 1.25),
    _table_case(
        "spline-quadratic-3-nodes", "spline_cubic", _table([0, 1, 2], [0, 1, 4]), 1.5
    ),
    _table_case("spline-min-nodes-2", "spline_cubic", _table([0, 2], [1, 5]), 0.5),
    _table_case(
        "spline-xk-at-left-end", "spline_cubic", _table([0, 1, 2], [0, 1, 4]), 0.0
    ),
    _table_case(
        "spline-xk-at-right-end", "spline_cubic", _table([0, 1, 2], [0, 1, 4]), 2.0
    ),
    _table_case(
        "spline-xk-outside-range",
        "spline_cubic",
        _table([0, 1, 2], [0, 1, 4]),
        3.0,
        expect_error="InternalError",
    ),
    _table_case(
        "spline-unsorted-x",
        "spline_cubic",
        _table([2, 0, 1], [4, 0, 1]),
        0.5,
        expect_error="ValidationError",
    ),
    # ------------------------------------------------------------------
    # Hermite
    # ------------------------------------------------------------------
    _function_case(
        "hermite-sin-function-3-nodes",
        "hermite",
        "sin(x)",
        [0, 1],
        0.5,
        0.25,
        legacy_bug=HERMITE_BUG,
        corrected_output={"value": 0.24740531280906687},
    ),
    _table_case(
        "hermite-quintic-table-3-nodes",
        "hermite",
        _table([0, 1, 2], [0, 1, 32], [0, 5, 80]),
        1.5,
        legacy_bug=HERMITE_BUG,
        corrected_output={"value": 7.59375},
    ),
    _function_case(
        "hermite-cubic-min-nodes-2",
        "hermite",
        "x**3",
        [0, 1],
        1,
        0.5,
        legacy_bug=HERMITE_BUG,
        corrected_output={"value": 0.125},
    ),
    # At a node every Hermite polynomial returns f(x_i): not affected by the bug.
    _function_case("hermite-xk-at-right-end", "hermite", "sin(x)", [0, 1], 0.5, 1.0),
    _table_case(
        "hermite-missing-derivative-column",
        "hermite",
        _table([0, 1, 2], [0, 1, 4]),
        0.5,
        expect_error="ConstructionError",
    ),
    _table_case(
        "hermite-unsorted-x",
        "hermite",
        _table([1, 0], [1, 0], [3, 0]),
        0.5,
        expect_error="ValidationError",
    ),
]
