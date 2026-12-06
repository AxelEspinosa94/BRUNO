"""
Structural helpers for the ode_bvp constructor.

Notation: derivatives are written without quotes, by order:
    y  = y,   y1 = y',   y2 = y'',   y3 = y''' ...
A BVP of order k is entered as y^(k) = f(x, y, y1, ..., y{k-1}); for the
second-order problems handled by BRUNO this is y'' = f(x, y, y1).
"""

from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np
import sympy as sp

from app.utils.build_function import build_function
from core.exceptions import ConstructionError
from core.ode_ivp.utils.ivp import _is_real, _normalize_fixed_step, _validate_ivp_step

BVP_ORDER = 2
SUPPORTED_BOUNDARY_TYPES = ("dirichlet",)

ITERATION_DEFAULTS = {
    "method": "newton",
    "tol": 1e-10,
    "max_iter": 50,
    "initial_slope": None,
}
ITERATION_METHODS = ("newton", "secant")


# ============================================================
# Symbols and function
# ============================================================
def bvp_symbols(order: int = BVP_ORDER) -> List[str]:
    """['x', 'y', 'y1', ..., 'y{order-1}']: the arguments of f for an order-k BVP."""
    if order < 1:
        raise ConstructionError("The BVP order must be at least 1.")
    return ["x", "y"] + [f"y{k}" for k in range(1, order)]


def display_name(symbol: str) -> str:
    """'y1' → "y'", 'y2' → "y''" (for messages and LaTeX)."""
    if symbol.startswith("y") and symbol[1:].isdigit():
        return "y" + "'" * int(symbol[1:])
    return symbol


def parse_bvp_function(
    func_str: Any, order: int = BVP_ORDER
) -> Tuple[sp.Expr, List[sp.Symbol]]:
    """
    Parses f(x, y, y1, ...) and returns (sympy expression, symbols in order).
    Reuses build_function, so parsing errors and unknown symbols are reported
    with the same messages as in the other modules.
    """
    names = bvp_symbols(order)
    if isinstance(func_str, str) and "'" in func_str:
        raise ConstructionError(
            f"Could not parse function '{func_str}'. Write derivatives without quotes: "
            "y1 = y', y2 = y'' (e.g. y'' = -y' + y is entered as '-y1 + y')."
        )
    try:
        build_function(func_str, names)
    except ConstructionError as exc:
        lhs = f"y{order}"
        if isinstance(func_str, str) and lhs in str(exc):
            raise ConstructionError(
                f"{exc} '{lhs}' ({display_name(lhs)}) is the left-hand side: "
                "write only "
                f"f in {display_name(lhs)} = f({', '.join(names)}), with y1 = y'."
            ) from exc
        raise
    syms = sp.symbols(names)
    return sp.sympify(func_str, locals=dict(zip(names, syms))), list(syms)


def lambdify_vectorized(expr: sp.Expr, syms: List[sp.Symbol]) -> Callable[..., Any]:
    """lambdify that also broadcasts constant expressions to the arguments' shape."""
    raw = sp.lambdify(syms, expr, "numpy")

    def fn(*args):
        out = np.asarray(raw(*args), dtype=float)
        shape = np.broadcast(*[np.asarray(a, dtype=float) for a in args]).shape
        return np.broadcast_to(out, shape).copy() if out.shape != shape else out

    return fn


def analyze_linearity(
    expr: sp.Expr, syms: List[sp.Symbol]
) -> Dict[str, Optional[sp.Expr]]:
    """
    Writes f = p(x)·y1 + q(x)·y + r(x) when possible (second-order BVPs).
    Returns {"is_linear", "p", "q", "r"}; p, q, r are None for nonlinear f.
    """
    x, y, y1 = syms[:3]
    p = sp.diff(expr, y1)
    q = sp.diff(expr, y)
    r = sp.simplify(sp.expand(expr - p * y1 - q * y))
    is_linear = all(term.free_symbols <= {x} for term in (p, q, r))
    if not is_linear:
        return {"is_linear": False, "p": None, "q": None, "r": None}
    return {"is_linear": True, "p": sp.simplify(p), "q": sp.simplify(q), "r": r}


def equation_latex(expr: sp.Expr, syms: List[sp.Symbol], order: int = BVP_ORDER) -> str:
    """LaTeX of y^(k) = f(...) with primes instead of y1, y2, ... (for the Renderer)."""
    names = {s: display_name(str(s)) for s in syms}
    return f"{display_name(f'y{order}')} = {sp.latex(expr, symbol_names=names)}"


# ============================================================
# Boundary conditions, step and iteration settings
# ============================================================
def _validate_boundary(boundary: Any) -> Tuple[str, float, float]:
    """{"type": "dirichlet", "alpha": y(a), "beta": y(b)} → (type, alpha, beta)."""
    if not isinstance(boundary, dict):
        raise ConstructionError(
            "BVP requires 'boundary' as "
            "{'type': 'dirichlet', 'alpha': y(a), 'beta': y(b)}."
        )
    bc_type = boundary.get("type", "dirichlet")
    if bc_type not in SUPPORTED_BOUNDARY_TYPES:
        raise ConstructionError(
            f"Boundary condition type '{bc_type}' is not supported yet. "
            f"Supported: {', '.join(SUPPORTED_BOUNDARY_TYPES)}."
        )
    missing = [k for k in ("alpha", "beta") if boundary.get(k) is None]
    if missing:
        raise ConstructionError(f"Missing {missing} in 'boundary'.")
    for k in ("alpha", "beta"):
        if not _is_real(boundary[k]):
            raise ConstructionError(f"Boundary value '{k}' must be a finite number.")
    return bc_type, float(boundary["alpha"]), float(boundary["beta"])


def _validate_bvp_step(a: float, b: float, step: Any) -> Tuple[int, float]:
    """BVP methods work on a fixed mesh: {"mode": "fixed", "n" | "h"} → (N, h)."""
    _validate_ivp_step(step)
    if step["mode"] != "fixed":
        raise ConstructionError("BVP methods require a fixed step (mode='fixed').")
    return _normalize_fixed_step(a, b, step)


def _validate_iteration(iteration: Any) -> Dict[str, Any]:
    """Optional settings for nonlinear problems, filled with defaults."""
    if iteration is None:
        iteration = {}
    if not isinstance(iteration, dict):
        raise ConstructionError("'iteration' must be a dictionary.")

    unknown = set(iteration) - set(ITERATION_DEFAULTS)
    if unknown:
        raise ConstructionError(
            f"Unknown keys in 'iteration': {sorted(unknown)}. "
            f"Allowed: {sorted(ITERATION_DEFAULTS)}."
        )

    settings = {
        **ITERATION_DEFAULTS,
        **{k: v for k, v in iteration.items() if v is not None},
    }

    if settings["method"] not in ITERATION_METHODS:
        raise ConstructionError(
            f"Invalid iteration method '{settings['method']}'. "
            f"Must be one of: {', '.join(ITERATION_METHODS)}."
        )
    if not _is_real(settings["tol"]) or settings["tol"] <= 0:
        raise ConstructionError("Iteration 'tol' must be a positive number.")
    max_iter = settings["max_iter"]
    if (
        isinstance(max_iter, bool)
        or not isinstance(max_iter, (int, np.integer))
        or max_iter < 1
    ):
        raise ConstructionError("Iteration 'max_iter' must be a positive integer.")
    if settings["initial_slope"] is not None and not _is_real(
        settings["initial_slope"]
    ):
        raise ConstructionError("Iteration 'initial_slope' must be a finite number.")

    settings["tol"] = float(settings["tol"])
    settings["max_iter"] = int(max_iter)
    return settings
