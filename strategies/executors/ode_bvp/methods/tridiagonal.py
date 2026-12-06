"""Tridiagonal solver (Thomas algorithm, see theory_finite-differences-bvp.md)."""

import numpy as np

from core.exceptions import ExecutionError

PIVOT_EPS = 1e-14


def solve_tridiagonal(lower, diag, upper, rhs):
    """
    Solves the n×n tridiagonal system with sub-diagonal `lower` (n-1),
    diagonal `diag` (n) and super-diagonal `upper` (n-1) in O(n).

    Thomas does not pivot: it is exact for diagonally dominant matrices. If a
    pivot becomes ~0 (matrix not diagonally dominant, see the validator warning)
    it falls back to dense Gaussian elimination with partial pivoting.
    """
    n = diag.size
    if n == 0:
        return np.empty(0)

    c = np.empty(n - 1)
    g = np.empty(n)
    scale = max(1.0, float(np.max(np.abs(diag))))

    m = diag[0]
    for i in range(n):
        if i > 0:
            m = diag[i] - lower[i - 1] * c[i - 1]
        if abs(m) < PIVOT_EPS * scale:
            return _dense_fallback(lower, diag, upper, rhs)
        if i < n - 1:
            c[i] = upper[i] / m
        g[i] = (rhs[i] - (lower[i - 1] * g[i - 1] if i > 0 else 0.0)) / m

    w = np.empty(n)
    w[-1] = g[-1]
    for i in range(n - 2, -1, -1):
        w[i] = g[i] - c[i] * w[i + 1]
    return w


def _dense_fallback(lower, diag, upper, rhs):
    A = np.diag(diag) + np.diag(lower, -1) + np.diag(upper, 1)
    try:
        return np.linalg.solve(A, rhs)
    except np.linalg.LinAlgError as exc:
        raise ExecutionError(
            "Finite differences: the linear system is singular, so the discrete BVP "
            "has no unique solution. Check the uniqueness warning or change the mesh."
        ) from exc
