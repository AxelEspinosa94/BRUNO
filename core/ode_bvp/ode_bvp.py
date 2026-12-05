import os

import numpy as np

from app.utils.bounds_validator import validate_bounds
from app.utils.catalog_loader import load_catalog
from core.exceptions import ConstructionError
from core.ode_bvp.utils.bvp import (
    BVP_ORDER,
    _validate_boundary,
    _validate_bvp_step,
    _validate_iteration,
    analyze_linearity,
    equation_latex,
    lambdify_vectorized,
    parse_bvp_function,
)


class BVP:
    """
    Constructor for two-point boundary value problems

        y'' = f(x, y, y1),   a <= x <= b,   y(a) = alpha,   y(b) = beta

    where y1 = y' (derivatives are written by order: y1 = y', y2 = y'', ...).
    Performs structural validation, symbolic analysis of f and stores parsed fields.
    Method-level validation (e.g. N >= 2 for finite differences) is done in the
    validator layer.

    Input:
        function  : str, f(x, y, y1).
        bounds    : [a, b] with a < b.
        boundary  : {"type": "dirichlet", "alpha": y(a), "beta": y(b)}.
        step      : {"mode": "fixed", "n": int} or {"mode": "fixed", "h": float}.
        iteration : optional, for nonlinear problems:
                    {"method": "newton" | "secant", "tol", "max_iter", "initial_slope"}.

    Output attributes:
        f, f_y, f_y1   : vectorized callables of (x, y, y1).
        is_linear      : True if f = p(x)·y1 + q(x)·y + r(x).
        p, q, r        : vectorized callables of x (None when nonlinear).
        a, b, alpha, beta, N, h, x (mesh of N + 1 points), iteration (dict).
        expr, symbols, equation (LaTeX of y'' = f).
    """

    def __init__(self, input_data):
        base = os.path.dirname(__file__)
        path = os.path.join(base, "ode_bvp_constructor_catalog.json")
        self.catalog = load_catalog(path)

        self.input_data = input_data
        self.mode = self.input_data.get("mode")
        # BVP calculation modes: shooting, finite_differences.
        # Linear / nonlinear variants are chosen from self.is_linear.
        self.calculation_mode = self.input_data.get("calculation_mode")

        supported = self.catalog.get("SUPPORTED_METHODS", [])
        if self.calculation_mode not in supported:
            raise ConstructionError(
                f"Not supported method for BVP: {self.calculation_mode}. "
                f"Must be one of: {', '.join(supported)}."
            )

        if self.mode != "function":
            raise ConstructionError("ODE BVP only supports mode='function'.")

        # ------------------------------------------------------------
        # 1. Function y'' = f(x, y, y1) and its symbolic analysis
        # ------------------------------------------------------------
        self.order = BVP_ORDER
        self.func_str = self.input_data.get("function")
        if not isinstance(self.func_str, str):
            raise ConstructionError("BVP requires 'function' as a string f(x, y, y1).")

        self.expr, syms = parse_bvp_function(self.func_str, self.order)
        self.symbols = [str(s) for s in syms]
        self.equation = equation_latex(self.expr, syms, self.order)

        x, y, y1 = syms
        self.f = lambdify_vectorized(self.expr, syms)
        self.f_y = lambdify_vectorized(self.expr.diff(y), syms)
        self.f_y1 = lambdify_vectorized(self.expr.diff(y1), syms)

        linear = analyze_linearity(self.expr, syms)
        self.is_linear = linear["is_linear"]
        self.p_expr, self.q_expr, self.r_expr = linear["p"], linear["q"], linear["r"]
        if self.is_linear:
            self.p = lambdify_vectorized(self.p_expr, [x])
            self.q = lambdify_vectorized(self.q_expr, [x])
            self.r = lambdify_vectorized(self.r_expr, [x])
        else:
            self.p = self.q = self.r = None

        # ------------------------------------------------------------
        # 2. Interval (always 1D)
        # ------------------------------------------------------------
        self.bounds = validate_bounds(self.input_data.get("bounds"))
        if len(self.bounds) != 1:
            raise ConstructionError("BVP requires a single interval [a, b].")
        self.a, self.b = (float(v) for v in self.bounds[0])

        # ------------------------------------------------------------
        # 3. Boundary conditions
        # ------------------------------------------------------------
        self.boundary_type, self.alpha, self.beta = _validate_boundary(
            self.input_data.get("boundary")
        )

        # ------------------------------------------------------------
        # 4. Step: fixed mesh, normalized from n or h
        # ------------------------------------------------------------
        self.step = self.input_data.get("step")
        self.N, self.h = _validate_bvp_step(self.a, self.b, self.step)
        self.x = np.linspace(self.a, self.b, self.N + 1)

        # ------------------------------------------------------------
        # 5. Iteration settings (used only by nonlinear variants)
        # ------------------------------------------------------------
        self.iteration = _validate_iteration(self.input_data.get("iteration"))
