"""
Rules shared by every BVP method. Signature: rule(problem, params) -> list[str].

problem is the BVP constructor instance. Rules raise ValidationError when the
computation would fail and return warning messages for conditions that are
sufficient but not necessary (see docs/theory/ode_bvp/theory_bvp.md).
"""

import numpy as np

from core.exceptions import ValidationError


# ============================================================
# Helpers
# ============================================================
def evaluation_points(problem, params):
    """
    Points where the method evaluates the equation:
      "interior": x_1, ..., x_{N-1}             (finite differences)
      "rk4":      all mesh points + midpoints    (shooting with RK4)
      "all":      x_0, ..., x_N
    """
    x = problem.x
    nodes = params.get("nodes", "all")
    if nodes == "interior":
        return x[1:-1]
    if nodes == "rk4":
        return np.sort(np.concatenate([x, x[:-1] + problem.h / 2]))
    return x


def initial_guess(problem, xs):
    """Straight line between the boundary values: (y, y1) used by nonlinear checks."""
    slope = (problem.beta - problem.alpha) / (problem.b - problem.a)
    y = problem.alpha + slope * (xs - problem.a)
    return y, np.full_like(xs, slope)


def _evaluate(fn, *args):
    with np.errstate(all="ignore"):
        return np.asarray(fn(*args), dtype=float)


def _first(xs, mask):
    return f"{xs[mask][0]:.6g}"


# ============================================================
# Rules
# ============================================================
def validate_min_steps(problem, params):
    """N >= min_steps (finite differences need at least one interior node)."""
    k = params.get("min_steps", 1)
    if problem.N < k:
        raise ValidationError(
            f"Method '{problem.calculation_mode}' needs at least {k} steps; "
            f"got N = {problem.N}. Use a larger n or a smaller h."
        )
    return []


def validate_finite_coefficients(problem, params):
    """
    Linear: p, q, r must be finite where the method evaluates them (error).
    Nonlinear: f, f_y, f_y1 are checked along the initial guess (warning),
    since the true solution may avoid the problematic values.
    """
    xs = evaluation_points(problem, params)
    if xs.size == 0:
        return []

    if problem.is_linear:
        names = {"p": "coefficient of y'", "q": "coefficient of y", "r": "free term"}
        for name, fn in (("p", problem.p), ("q", problem.q), ("r", problem.r)):
            bad = ~np.isfinite(_evaluate(fn, xs))
            if bad.any():
                raise ValidationError(
                    f"{name}(x) ({names[name]}) is not finite "
                    f"at x = {_first(xs, bad)}: "
                    "the equation is singular where the method evaluates it. "
                    "Choose an interval that excludes the singularity."
                )
        return []

    y, y1 = initial_guess(problem, xs)
    for name, fn in (
        ("f", problem.f),
        ("∂f/∂y", problem.f_y),
        ("∂f/∂y'", problem.f_y1),
    ):
        bad = ~np.isfinite(_evaluate(fn, xs, y, y1))
        if bad.any():
            return [
                f"{name} is not finite at x = {_first(xs, bad)} "
                "along the initial guess "
                "(straight line between the boundary values); the iteration may fail."
            ]
    return []


def validate_uniqueness(problem, params):
    """
    Sufficient condition for a unique solution: q(x) >= 0 (linear, maximum
    principle) or ∂f/∂y >= 0 (nonlinear, checked along the initial guess).
    Only q < 0 / ∂f/∂y < 0 is reported, and only as a warning: problems such as
    y'' = -y on [0, 1] violate it and are still uniquely solvable.
    """
    xs = evaluation_points(problem, params)
    if xs.size == 0:
        return []

    if problem.is_linear:
        values, label, where = _evaluate(problem.q, xs), "q(x) = ∂f/∂y", ""
    else:
        y, y1 = initial_guess(problem, xs)
        values, label = _evaluate(problem.f_y, xs, y, y1), "∂f/∂y"
        where = " along the initial guess"

    bad = np.isfinite(values) & (values < 0)
    if bad.any():
        return [
            f"{label} < 0 at x = {_first(xs, bad)}{where}: the uniqueness condition "
            "∂f/∂y ≥ 0 does not hold. It is sufficient, not necessary; if this BVP has "
            "no unique solution (e.g. y'' = -y on [0, π]) the result will be "
            "unreliable."
        ]
    return []
