"""Finite difference rules (docs/theory/ode_bvp/theory_finite-differences-bvp.md)."""

import math

import numpy as np

from strategies.validators.ode_bvp.rules.common_rules import (
    _evaluate,
    evaluation_points,
    initial_guess,
)

MAX_SUGGESTED_N = 100_000


def _lipschitz_bound(problem, params, xs):
    """L = max|p(x)| (linear) or max|∂f/∂y'| along the initial guess (nonlinear)."""
    if problem.is_linear:
        values = _evaluate(problem.p, xs)
    else:
        y, y1 = initial_guess(problem, xs)
        values = _evaluate(problem.f_y1, xs, y, y1)
    values = np.abs(values[np.isfinite(values)])
    return float(values.max()) if values.size else 0.0


def _interior(problem, n):
    return np.linspace(problem.a, problem.b, n + 1)[1:-1]


def suggest_n(problem, params, L):
    """
    Smallest n (found iteratively) whose own mesh satisfies h·L/2 < 1.
    L is re-evaluated on each candidate mesh because it can grow when the mesh
    approaches a singularity at the boundary (e.g. p = -2/x on [0, 1]).
    Returns None when no reasonable n exists.
    """
    length = problem.b - problem.a
    n = problem.N
    for _ in range(30):
        n = max(n + 1, math.floor(L * length / 2) + 1)
        if n > MAX_SUGGESTED_N:
            return None
        L = _lipschitz_bound(problem, params, _interior(problem, n))
        if (length / n) * L / 2 < 1:
            return n
    return None


def validate_step_size(problem, params):
    """
    h < 2/L, L = max|p(x)| (linear) or max|∂f/∂y'| along the initial guess
    (nonlinear), keeps the tridiagonal matrix diagonally dominant. Violating it
    does not stop the computation but may produce spurious oscillations: warning.
    """
    xs = evaluation_points(problem, params)
    if xs.size == 0:
        return []

    label = "max|p(x)|" if problem.is_linear else "max|∂f/∂y'| (initial guess)"
    L = _lipschitz_bound(problem, params, xs)
    if L == 0.0 or problem.h * L / 2 < 1:
        return []

    message = (
        f"h = {problem.h:.4g} does not satisfy h < 2/L = {2 / L:.4g} "
        f"(L = {label} = {L:.4g}): the finite difference matrix is not diagonally "
        "dominant and the solution may oscillate."
    )
    n_ok = suggest_n(problem, params, L)
    if n_ok is not None:
        return [f"{message} Use n ≥ {n_ok}."]
    return [
        f"{message} Refining the mesh does not fix it because the coefficient "
        "grows near the boundary; choose an interval away from the singularity."
    ]
