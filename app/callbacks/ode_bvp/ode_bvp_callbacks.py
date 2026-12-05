import os

from dash import Input, Output, State, no_update

from app.utils.catalog_loader import load_catalog
from core.base_method import NumericalMethod
from core.contract import UIContract

_CATALOG = load_catalog(
    os.path.join(
        os.path.dirname(__file__),
        "..",
        "..",
        "layout",
        "ode_bvp",
        "ode_bvp_layout_catalog.json",
    )
)
ITERATION_METHODS = _CATALOG.get("iteration_methods", {})
INITIAL_SLOPE_METHODS = set(_CATALOG.get("initial_slope_methods", []))

contract = UIContract()


# ============================================================
# Helpers (module level so they can be unit tested)
# ============================================================
def offers_root_finder_choice(method) -> bool:
    return len(ITERATION_METHODS.get(method, [])) > 1


def offers_initial_slope(method) -> bool:
    return method in INITIAL_SLOPE_METHODS


def _int_if_whole(value):
    return int(value) if isinstance(value, float) and value.is_integer() else value


def build_input_data(
    method,
    fn,
    a,
    b,
    alpha,
    beta,
    step_by,
    n,
    h,
    iter_method=None,
    tol=None,
    max_iter=None,
    initial_slope=None,
):
    """
    Maps the form to the ode_bvp input_data contract. Iteration settings are
    only sent when the user filled them, so the constructor defaults apply.
    """
    step = {"mode": "fixed"}
    if step_by == "h":
        step["h"] = h
    else:
        step["n"] = _int_if_whole(n)

    iteration = {}
    if offers_root_finder_choice(method) and iter_method:
        iteration["method"] = iter_method
    if tol is not None:
        iteration["tol"] = tol
    if max_iter is not None:
        iteration["max_iter"] = _int_if_whole(max_iter)
    if offers_initial_slope(method) and initial_slope is not None:
        iteration["initial_slope"] = initial_slope

    data = {
        "mode": "function",
        "calculation_mode": method,
        "function": fn,
        "bounds": [a, b],
        "boundary": {"type": "dirichlet", "alpha": alpha, "beta": beta},
        "step": step,
    }
    if iteration:
        data["iteration"] = iteration
    return data


def run_bvp(input_data):
    """Construct → validate → execute, always returning a UIContract view."""
    method = input_data.get("calculation_mode")
    try:
        nm = NumericalMethod("ode_bvp", input_data)
        nm.validate_input()
    except Exception as e:
        return contract.resolve(
            method,
            {
                "status": "error",
                "error_type": type(e).__name__,
                "message": str(e),
                "context": input_data,
            },
        )
    return contract.resolve(method, nm.execute())


# ============================================================
# Callbacks
# ============================================================
def register_ode_bvp_callbacks(app):

    # ------------------------------------------------------------
    # Callback 1: muestra el formulario y el botón al elegir método
    # ------------------------------------------------------------
    @app.callback(
        Output("bvp-mode-function", "hidden"),
        Output("bvp-btn-card", "hidden"),
        Input("bvp-method", "value"),
        Input("bvp-input-mode", "value"),
        prevent_initial_call=True,
    )
    def build_input_area(method, mode):
        if not method:
            return True, True
        return mode != "function", False

    # ------------------------------------------------------------
    # Callback 2: controles de iteración disponibles por método
    # ------------------------------------------------------------
    @app.callback(
        Output("bvp-iter-method-wrap", "hidden"),
        Output("bvp-initial-slope-wrap", "hidden"),
        Input("bvp-method", "value"),
        prevent_initial_call=True,
    )
    def toggle_iteration_controls(method):
        return not offers_root_finder_choice(method), not offers_initial_slope(method)

    # ------------------------------------------------------------
    # Callback 3: paso definido por n o por h
    # ------------------------------------------------------------
    @app.callback(
        Output("bvp-n-wrap", "hidden"),
        Output("bvp-h-wrap", "hidden"),
        Input("bvp-step-by", "value"),
        prevent_initial_call=True,
    )
    def toggle_step_input(step_by):
        return step_by == "h", step_by != "h"

    # ------------------------------------------------------------
    # Callback 4: ejecuta el cálculo
    # ------------------------------------------------------------
    @app.callback(
        Output("bvp-result-area", "children"),
        Input("bvp-run-btn", "n_clicks"),
        State("bvp-method", "value"),
        State("bvp-fn", "value"),
        State("bvp-a", "value"),
        State("bvp-b", "value"),
        State("bvp-alpha", "value"),
        State("bvp-beta", "value"),
        State("bvp-step-by", "value"),
        State("bvp-n", "value"),
        State("bvp-h", "value"),
        State("bvp-iter-method", "value"),
        State("bvp-tol", "value"),
        State("bvp-max-iter", "value"),
        State("bvp-initial-slope", "value"),
        prevent_initial_call=True,
    )
    def run_ode_bvp(
        n_clicks,
        method,
        fn,
        a,
        b,
        alpha,
        beta,
        step_by,
        n,
        h,
        iter_method,
        tol,
        max_iter,
        initial_slope,
    ):
        if not method:
            return no_update
        input_data = build_input_data(
            method,
            fn,
            a,
            b,
            alpha,
            beta,
            step_by,
            n,
            h,
            iter_method,
            tol,
            max_iter,
            initial_slope,
        )
        return run_bvp(input_data)
