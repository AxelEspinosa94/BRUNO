"""Golden regression cases for the legacy ``linear_algebra`` module.

Inputs use the legacy input format (``calculation_type`` is "matrix_operations"
or "ec-system"). Optional keys: see ``tests/regression/cases/interpolation.py``.
"""

DEFAULT_RTOL = 1e-9
DEFAULT_ATOL = 1e-12

# Ill-conditioned inputs: results are reproducible on one machine, but LAPACK
# builds differ in the last digits, amplified by the condition number.
ILL_CONDITIONED = {"rtol": 1e-6, "atol": 1e-9}

LU_BUG = (
    "LU solves L y = b instead of L y = P b: when partial pivoting swaps rows "
    "the returned solution is wrong (L, U and P themselves are correct)"
)


def _hilbert(n):
    return [[1.0 / (i + j + 1) for j in range(n)] for i in range(n)]


def _matrix_case(case_id, method, A, **extra):
    return {
        "id": case_id,
        "method": method,
        "input": {
            "calculation_type": "matrix_operations",
            "calculation_mode": method,
            "A": A,
        },
        **extra,
    }


def _system_case(case_id, method, A, b, **extra):
    return {
        "id": case_id,
        "method": method,
        "input": {
            "calculation_type": "ec-system",
            "calculation_mode": method,
            "A": A,
            "b": b,
        },
        **extra,
    }


A3 = [[2.0, -1.0, 0.0], [-1.0, 2.0, -1.0], [0.0, -1.0, 2.0]]  # SPD, tridiagonal
A3_PIVOT = [[0.0, 2.0, 1.0], [1.0, 1.0, 1.0], [2.0, 1.0, 0.0]]  # zero a11
DIAG_DOMINANT = [[10.0, -1.0, 2.0], [-1.0, 11.0, -1.0], [2.0, -1.0, 10.0]]
SINGULAR = [[1.0, 2.0], [2.0, 4.0]]
RANK_2 = [[1.0, 2.0, 3.0], [4.0, 5.0, 6.0], [7.0, 8.0, 9.0]]
RECT_2X3 = [[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]]

CASES = [
    # ------------------------------------------------------------------
    # Matrix operations
    # ------------------------------------------------------------------
    _matrix_case("determinant-3x3", "determinant", A3),
    _matrix_case("determinant-1x1", "determinant", [[-3.5]]),
    _matrix_case("determinant-singular", "determinant", RANK_2, atol=1e-9),
    _matrix_case(
        "determinant-hilbert-5", "determinant", _hilbert(5), **ILL_CONDITIONED
    ),
    _matrix_case(
        "determinant-not-square",
        "determinant",
        RECT_2X3,
        expect_error="ValidationError",
    ),
    _matrix_case("inverse-3x3", "inverse", A3),
    _matrix_case("inverse-hilbert-4", "inverse", _hilbert(4), **ILL_CONDITIONED),
    _matrix_case("inverse-singular", "inverse", SINGULAR, expect_error="InternalError"),
    _matrix_case("norm-rectangular", "norm", RECT_2X3),
    _matrix_case("norm-zero-matrix", "norm", [[0.0, 0.0], [0.0, 0.0]]),
    _matrix_case(
        "condition-number-identity", "condition_number", [[1.0, 0.0], [0.0, 1.0]]
    ),
    _matrix_case("condition-number-3x3", "condition_number", A3),
    _matrix_case(
        "condition-number-hilbert-6",
        "condition_number",
        _hilbert(6),
        **ILL_CONDITIONED,
    ),
    _matrix_case("transpose-rectangular", "transpose", RECT_2X3),
    _matrix_case("transpose-1x1", "transpose", [[7.0]]),
    _matrix_case("rank-full", "rank", A3),
    _matrix_case("rank-deficient", "rank", RANK_2),
    _matrix_case("rank-zero-matrix", "rank", [[0.0, 0.0], [0.0, 0.0]]),
    _matrix_case(
        "unknown-matrix-operation",
        "trace",
        A3,
        expect_error="ValidationError",
    ),
    # ------------------------------------------------------------------
    # Gauss elimination (partial pivoting)
    # ------------------------------------------------------------------
    _system_case("gauss-3x3", "gauss", A3, [1.0, 0.0, 1.0]),
    _system_case("gauss-needs-pivoting", "gauss", A3_PIVOT, [1.0, 2.0, 3.0]),
    _system_case("gauss-1x1", "gauss", [[4.0]], [2.0]),
    _system_case("gauss-hilbert-5", "gauss", _hilbert(5), [1.0] * 5, **ILL_CONDITIONED),
    _system_case(
        "gauss-singular", "gauss", SINGULAR, [1.0, 2.0], expect_error="ExecutionError"
    ),
    _system_case(
        "gauss-dimension-mismatch",
        "gauss",
        A3,
        [1.0, 2.0],
        expect_error="ValidationError",
    ),
    # ------------------------------------------------------------------
    # Gauss-Jordan
    # ------------------------------------------------------------------
    _system_case("gauss-jordan-3x3", "gauss_jordan", A3, [1.0, 0.0, 1.0]),
    _system_case(
        "gauss-jordan-needs-pivoting", "gauss_jordan", A3_PIVOT, [1.0, 2.0, 3.0]
    ),
    _system_case("gauss-jordan-1x1", "gauss_jordan", [[4.0]], [2.0]),
    _system_case(
        "gauss-jordan-singular",
        "gauss_jordan",
        SINGULAR,
        [1.0, 2.0],
        expect_error="ExecutionError",
    ),
    # ------------------------------------------------------------------
    # LU (partial pivoting)
    # ------------------------------------------------------------------
    _system_case("lu-no-row-swaps", "lu", DIAG_DOMINANT, [11.0, 9.0, 11.0]),
    _system_case(
        "lu-needs-pivoting",
        "lu",
        A3_PIVOT,
        [1.0, 2.0, 3.0],
        legacy_bug=LU_BUG,
        corrected_output={"solution": [4.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0]},
    ),
    _system_case("lu-1x1", "lu", [[4.0]], [2.0]),
    _system_case(
        "lu-singular", "lu", SINGULAR, [1.0, 2.0], expect_error="ExecutionError"
    ),
    # ------------------------------------------------------------------
    # Cholesky
    # ------------------------------------------------------------------
    _system_case("cholesky-spd-3x3", "cholesky", A3, [1.0, 0.0, 1.0]),
    _system_case(
        "cholesky-hilbert-5", "cholesky", _hilbert(5), [1.0] * 5, **ILL_CONDITIONED
    ),
    _system_case(
        "cholesky-symmetric-not-positive-definite",
        "cholesky",
        [[1.0, 2.0], [2.0, 1.0]],
        [1.0, 1.0],
        expect_error="InternalError",
    ),
    _system_case(
        "cholesky-not-symmetric",
        "cholesky",
        [[2.0, 1.0], [0.0, 2.0]],
        [1.0, 1.0],
        expect_error="ValidationError",
    ),
    # ------------------------------------------------------------------
    # QR
    # ------------------------------------------------------------------
    _system_case("qr-3x3", "qr", A3_PIVOT, [1.0, 2.0, 3.0]),
    _system_case("qr-hilbert-5", "qr", _hilbert(5), [1.0] * 5, **ILL_CONDITIONED),
    _system_case(
        "qr-not-square",
        "qr",
        RECT_2X3,
        [1.0, 2.0],
        expect_error="ValidationError",
    ),
    # ------------------------------------------------------------------
    # Jacobi (tol 1e-10, max_iter 1000, x0 = 0)
    # ------------------------------------------------------------------
    _system_case("jacobi-diag-dominant", "jacobi", DIAG_DOMINANT, [11.0, 9.0, 11.0]),
    _system_case("jacobi-1x1", "jacobi", [[4.0]], [2.0]),
    _system_case(
        "jacobi-diverges",
        "jacobi",
        [[1.0, 2.0], [3.0, 1.0]],
        [1.0, 1.0],
        expect_error="ExecutionError",
    ),
    _system_case(
        "jacobi-zero-diagonal",
        "jacobi",
        [[0.0, 1.0], [1.0, 0.0]],
        [1.0, 1.0],
        expect_error="ExecutionError",
    ),
    # ------------------------------------------------------------------
    # Gauss-Seidel (tol 1e-10, max_iter 1000, x0 = 0)
    # ------------------------------------------------------------------
    _system_case(
        "gauss-seidel-diag-dominant", "gauss_seidel", DIAG_DOMINANT, [11.0, 9.0, 11.0]
    ),
    # SPD but not diagonally dominant: Gauss-Seidel still converges.
    _system_case(
        "gauss-seidel-spd-not-dominant",
        "gauss_seidel",
        [[4.0, 3.0, 0.0], [3.0, 4.0, -1.0], [0.0, -1.0, 4.0]],
        [24.0, 30.0, -24.0],
    ),
    _system_case(
        "gauss-seidel-diverges",
        "gauss_seidel",
        [[1.0, 2.0], [3.0, 1.0]],
        [1.0, 1.0],
        expect_error="ExecutionError",
    ),
    _system_case(
        "unknown-system-solver",
        "thomas",
        A3,
        [1.0, 0.0, 1.0],
        expect_error="ValidationError",
    ),
    {
        "id": "missing-b",
        "method": "gauss",
        "input": {
            "calculation_type": "ec-system",
            "calculation_mode": "gauss",
            "A": A3,
        },
        "expect_error": "ConstructionError",
    },
]
