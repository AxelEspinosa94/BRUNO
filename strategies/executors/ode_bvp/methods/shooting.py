"""
Shooting method (docs/theory/ode_bvp/theory_shooting.md).

Linear BVPs: two IVPs + superposition. Nonlinear BVPs: root finding on the
initial slope t = y'(a) with Newton (variational equation) or secant.
The IVPs are solved with the pure rk_solve of ode_ivp.
"""

import numpy as np

from core.exceptions import ExecutionError
from strategies.executors.ode_ivp.methods.explicit_rk import rk_solve
from strategies.executors.ode_ivp.methods.tableaus import get_tableau

from .common import (
    ILL_CONDITIONING_GROWTH,
    SINGULARITY_RATIO,
    not_converged,
    require_finite,
)


def run_shooting(instance, params):
    """Executor entry point. params: {"tableau": "rk4"}."""
    tableau = get_tableau(params.get("tableau", "rk4"))
    if instance.is_linear:
        return _linear(instance, tableau)
    if instance.iteration["method"] == "secant":
        return _nonlinear_secant(instance, tableau)
    return _nonlinear_newton(instance, tableau)


# ============================================================
# Linear shooting
# ============================================================
def _linear(instance, tableau):
    x, p, q, r = instance.x, instance.p, instance.q, instance.r
    name = "shooting"

    def F_u(xi, u):
        return np.array([u[1], p(xi) * u[1] + q(xi) * u[0] + r(xi)])

    def F_v(xi, v):
        return np.array([v[1], p(xi) * v[1] + q(xi) * v[0]])

    U, _ = rk_solve(F_u, x, np.array([instance.alpha, 0.0]), tableau, name)
    V, _ = rk_solve(F_v, x, np.array([0.0, 1.0]), tableau, name)

    v_b, v_max = V[-1, 0], float(np.max(np.abs(V[:, 0])))
    if v_max == 0.0 or abs(v_b) * SINGULARITY_RATIO < v_max:
        raise ExecutionError(
            f"Shooting: v(b) = {v_b:.3e} ≈ 0, so this BVP has no unique solution "
            "(it has none or infinitely many for these boundary values)."
        )

    t = (instance.beta - U[-1, 0]) / v_b
    Y = U + t * V
    require_finite(Y, name, "the solution")

    warnings = []
    growth = max(np.max(np.abs(U)), np.max(np.abs(V))) / max(
        1.0, abs(instance.alpha), abs(instance.beta)
    )
    if growth > ILL_CONDITIONING_GROWTH:
        warnings.append(
            f"Shooting: the auxiliary IVPs grow to ~1e{int(np.log10(growth))}, so "
            f"about {int(np.log10(growth))} digits are lost by cancellation. The "
            "problem has a rapidly growing mode; finite differences are recommended."
        )

    return {
        "Y": Y,
        "slope": float(t),
        "variant": "linear",
        "extras": {"u": U[:, 0], "v": V[:, 0]},
        "iterations": None,
        "warnings": warnings,
    }


# ============================================================
# Nonlinear shooting
# ============================================================
def _shoot(instance, tableau, t, newton):
    """Solves the IVP for slope t (plus the variational equation for Newton)."""
    f, f_y, f_y1 = instance.f, instance.f_y, instance.f_y1

    if newton:

        def F(xi, u):
            return np.array(
                [
                    u[1],
                    f(xi, u[0], u[1]),
                    u[3],
                    f_y(xi, u[0], u[1]) * u[2] + f_y1(xi, u[0], u[1]) * u[3],
                ]
            )

        u0 = np.array([instance.alpha, t, 0.0, 1.0])
    else:

        def F(xi, u):
            return np.array([u[1], f(xi, u[0], u[1])])

        u0 = np.array([instance.alpha, t])

    try:
        U, _ = rk_solve(F, instance.x, u0, tableau, "shooting")
    except ExecutionError as exc:
        raise ExecutionError(
            f"Shooting: the IVP for initial slope t = {t:.6g} diverged before x = b. "
            "Try another 'initial_slope' or the finite difference method."
        ) from exc
    return U


def _start_slope(instance):
    t0 = instance.iteration["initial_slope"]
    if t0 is None:
        t0 = (instance.beta - instance.alpha) / (instance.b - instance.a)
    return float(t0)


def _result(instance, U, t, history, method):
    return {
        "Y": U[:, :2],
        "slope": float(t),
        "variant": "nonlinear",
        "iteration_method": method,
        "extras": {},
        "iterations": history,
        "warnings": [],
    }


def _nonlinear_newton(instance, tableau):
    tol, max_iter = instance.iteration["tol"], instance.iteration["max_iter"]
    t, history = _start_slope(instance), []

    for k in range(max_iter + 1):
        U = _shoot(instance, tableau, t, newton=True)
        phi, dphi = U[-1, 0] - instance.beta, U[-1, 2]
        history.append({"k": k, "t": t, "y(b)": U[-1, 0], "phi": phi, "dphi": dphi})
        if abs(phi) < tol:
            return _result(instance, U, t, history, "newton")
        if k == max_iter:
            break
        if dphi == 0.0 or not np.isfinite(dphi):
            raise ExecutionError(
                f"Shooting (Newton): φ'(t) = {dphi} at t = {t:.6g}; Newton cannot "
                "continue. Try the secant method or another 'initial_slope'."
            )
        t = t - phi / dphi

    raise not_converged(
        "Shooting (Newton)",
        max_iter,
        abs(phi),
        "Try another 'initial_slope', the secant method or finite differences.",
    )


def _nonlinear_secant(instance, tableau):
    tol, max_iter = instance.iteration["tol"], instance.iteration["max_iter"]
    length = instance.b - instance.a

    t0 = _start_slope(instance)
    U0 = _shoot(instance, tableau, t0, newton=False)
    phi0 = U0[-1, 0] - instance.beta
    history = [{"k": 0, "t": t0, "y(b)": U0[-1, 0], "phi": phi0}]
    if abs(phi0) < tol:
        return _result(instance, U0, t0, history, "secant")

    t1 = t0 - phi0 / length  # t1 = t0 + (beta - y(b; t0)) / (b - a)
    for k in range(1, max_iter + 1):
        U1 = _shoot(instance, tableau, t1, newton=False)
        phi1 = U1[-1, 0] - instance.beta
        history.append({"k": k, "t": t1, "y(b)": U1[-1, 0], "phi": phi1})
        if abs(phi1) < tol:
            return _result(instance, U1, t1, history, "secant")
        if phi1 == phi0:
            raise ExecutionError(
                f"Shooting (secant): φ(t) took the same value at t = {t0:.6g} and "
                f"t = {t1:.6g}; the secant step is undefined. Try another "
                "'initial_slope' or Newton."
            )
        t0, phi0, t1 = t1, phi1, t1 - phi1 * (t1 - t0) / (phi1 - phi0)

    raise not_converged(
        "Shooting (secant)",
        max_iter,
        abs(phi1),
        "Try another 'initial_slope', Newton or finite differences.",
    )
