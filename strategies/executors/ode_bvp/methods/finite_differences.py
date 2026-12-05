"""
Finite difference method (docs/theory/ode_bvp/theory_finite-differences-bvp.md).

Linear BVPs: one tridiagonal system. Nonlinear BVPs: Newton's method with a
tridiagonal Jacobian, starting from the straight line between the boundary values.
"""

import numpy as np

from .common import derivative_on_mesh, initial_guess, not_converged, require_finite
from .tridiagonal import solve_tridiagonal


def run_finite_differences(instance, params):
    """Executor entry point. params: {} (reserved)."""
    if instance.is_linear:
        return _linear(instance)
    return _nonlinear(instance)


def _with_boundary(instance, interior):
    return np.concatenate([[instance.alpha], interior, [instance.beta]])


def _linear(instance):
    h, xi = instance.h, instance.x[1:-1]
    p, q, r = instance.p(xi), instance.q(xi), instance.r(xi)

    lower = -(1 + h / 2 * p[1:])
    diag = 2 + h**2 * q
    upper = -(1 - h / 2 * p[:-1])
    rhs = -(h**2) * r
    rhs[0] += (1 + h / 2 * p[0]) * instance.alpha
    rhs[-1] += (1 - h / 2 * p[-1]) * instance.beta

    w = _with_boundary(instance, solve_tridiagonal(lower, diag, upper, rhs))
    require_finite(w, "finite_differences", "the solution")
    return {
        "Y": np.column_stack([w, derivative_on_mesh(w, instance.x)]),
        "slope": None,
        "variant": "linear",
        "extras": {},
        "iterations": None,
        "warnings": [],
    }


def _residual_and_jacobian(instance, w):
    h, xi = instance.h, instance.x[1:-1]
    W = _with_boundary(instance, w)
    yp = (W[2:] - W[:-2]) / (2 * h)
    F = -W[:-2] + 2 * W[1:-1] - W[2:] + h**2 * instance.f(xi, W[1:-1], yp)
    fy, fy1 = instance.f_y(xi, W[1:-1], yp), instance.f_y1(xi, W[1:-1], yp)
    lower = -1 - h / 2 * fy1[1:]
    diag = 2 + h**2 * fy
    upper = -1 + h / 2 * fy1[:-1]
    return F, lower, diag, upper


def _nonlinear(instance):
    tol, max_iter = instance.iteration["tol"], instance.iteration["max_iter"]
    w = initial_guess(instance)[0][1:-1].copy()
    history = []

    for k in range(1, max_iter + 1):
        with np.errstate(all="ignore"):
            F, lower, diag, upper = _residual_and_jacobian(instance, w)
        require_finite(
            np.concatenate([F, diag]), "finite_differences", "the Newton system"
        )
        v = solve_tridiagonal(lower, diag, upper, -F)
        w = w + v
        correction = float(np.max(np.abs(v))) if v.size else 0.0
        history.append({"k": k, "max|correction|": correction})
        require_finite(w, "finite_differences", "the Newton iterate")
        if correction < tol:
            W = _with_boundary(instance, w)
            return {
                "Y": np.column_stack([W, derivative_on_mesh(W, instance.x)]),
                "slope": None,
                "variant": "nonlinear",
                "iteration_method": "newton",
                "extras": {},
                "iterations": history,
                "warnings": [],
            }

    raise not_converged(
        "Finite differences (Newton)",
        max_iter,
        correction,
        "Try a finer mesh or the shooting method.",
    )
