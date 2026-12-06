"""UI tests for ode_bvp: layout, form → input_data mapping and full pipeline."""

import json
from pathlib import Path

import pytest
from dash import html

from app.callbacks.ode_bvp.ode_bvp_callbacks import (
    build_input_data,
    offers_initial_slope,
    offers_root_finder_choice,
    run_bvp,
)
from app.layout.ode_bvp.ode_bvp_layout import ode_bvp_section

LINEAR = "-2/x*y1 + 2/x**2*y + sin(log(x))/x**2"
NONLINEAR = "(32 + 2*x**3 - y*y1)/8"


def _ids(component, found=None):
    found = [] if found is None else found
    cid = getattr(component, "id", None)
    if cid is not None:
        found.append(json.dumps(cid, sort_keys=True) if isinstance(cid, dict) else cid)
    children = getattr(component, "children", None)
    if isinstance(children, (list, tuple)):
        for c in children:
            _ids(c, found)
    elif children is not None and hasattr(children, "children"):
        _ids(children, found)
    return found


def _text(component):
    if isinstance(component, str):
        return component
    children = getattr(component, "children", None)
    if isinstance(children, (list, tuple)):
        return " ".join(_text(c) for c in children if c is not None)
    return _text(children) if children is not None else ""


def form(
    method="shooting",
    fn=LINEAR,
    a=1,
    b=2,
    alpha=1,
    beta=2,
    step_by="n",
    n=10,
    h=None,
    iter_method="newton",
    tol=None,
    max_iter=None,
    initial_slope=None,
):
    return build_input_data(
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


# ---------------------------------------------------------------- layout
def test_layout_has_expected_ids_and_no_duplicates():
    ids = _ids(ode_bvp_section)
    for expected in (
        "bvp-container",
        "bvp-method",
        "bvp-input-mode",
        "bvp-mode-function",
        "bvp-fn",
        "bvp-a",
        "bvp-b",
        "bvp-alpha",
        "bvp-beta",
        "bvp-step-by",
        "bvp-n",
        "bvp-h",
        "bvp-iteration-wrap",
        "bvp-iter-method-wrap",
        "bvp-iter-method",
        "bvp-tol",
        "bvp-max-iter",
        "bvp-initial-slope-wrap",
        "bvp-initial-slope",
        "bvp-btn-card",
        "bvp-run-btn",
        "bvp-result-area",
    ):
        assert expected in ids, expected
    assert len(ids) == len(set(ids)), "duplicated component ids"
    assert all(
        not i.startswith(("ivp-", "integr-", "ode-")) for i in ids if isinstance(i, str)
    )


def test_layout_methods_are_released_in_backend():
    layout = json.loads(
        Path("app/layout/ode_bvp/ode_bvp_layout_catalog.json").read_text(
            encoding="utf-8"
        )
    )
    ctor = json.loads(
        Path("core/ode_bvp/ode_bvp_constructor_catalog.json").read_text(
            encoding="utf-8"
        )
    )
    options = {o["value"] for o in layout["method_selector_options"]}
    assert (
        options == set(layout["supported_methods"]) == set(layout["iteration_methods"])
    )
    assert options <= set(ctor["SUPPORTED_METHODS"])
    assert set(layout["initial_slope_methods"]) <= options


def test_iteration_controls_come_from_catalog():
    assert offers_root_finder_choice("shooting") and not offers_root_finder_choice(
        "finite_differences"
    )
    assert offers_initial_slope("shooting") and not offers_initial_slope(
        "finite_differences"
    )


# ---------------------------------------------------------------- form → input_data
def test_form_with_n_and_defaults():
    data = form(n=10.0)
    assert data == {
        "mode": "function",
        "calculation_mode": "shooting",
        "function": LINEAR,
        "bounds": [1, 2],
        "boundary": {"type": "dirichlet", "alpha": 1, "beta": 2},
        "step": {"mode": "fixed", "n": 10},
        "iteration": {"method": "newton"},
    }
    assert isinstance(data["step"]["n"], int)


def test_form_with_h_and_all_iteration_settings():
    data = form(
        step_by="h",
        n=None,
        h=0.1,
        iter_method="secant",
        tol=1e-8,
        max_iter=20.0,
        initial_slope=-14,
    )
    assert data["step"] == {"mode": "fixed", "h": 0.1}
    assert data["iteration"] == {
        "method": "secant",
        "tol": 1e-8,
        "max_iter": 20,
        "initial_slope": -14,
    }


def test_finite_differences_do_not_send_shooting_only_settings():
    data = form("finite_differences", iter_method="secant", initial_slope=3, tol=1e-6)
    assert data["iteration"] == {"tol": 1e-6}


# ---------------------------------------------------------------- full pipeline
@pytest.mark.parametrize("method", ["shooting", "finite_differences"])
def test_pipeline_success(method):
    view = run_bvp(form(method))
    assert isinstance(view, html.Div) and view.className == "result-container"
    assert "y(1) = 1" in _text(view)


@pytest.mark.parametrize("method", ["shooting", "finite_differences"])
def test_pipeline_nonlinear_with_secant_or_newton(method):
    data = form(
        method,
        fn=NONLINEAR,
        a=1,
        b=3,
        alpha=17,
        beta=43 / 3,
        n=20,
        iter_method="secant",
    )
    assert run_bvp(data).className == "result-container"


def test_pipeline_shows_validator_warning():
    view = run_bvp(form("finite_differences", fn="-y", a=0, b=1, alpha=0, beta=1))
    assert view.className == "result-container"
    assert view.children[0].className == "result-warning" and "q(x)" in _text(
        view.children[0]
    )


@pytest.mark.parametrize(
    "overrides, message",
    [
        ({"fn": "y'' + y"}, "without quotes"),
        ({"fn": "y2 + y"}, "left-hand side"),
        ({"fn": "y + z"}, "unknown symbols"),
        ({"fn": None}, "'function' as a string"),
        ({"alpha": None}, "alpha"),
        ({"a": 2, "b": 1}, "Invalid interval"),
        ({"step_by": "h", "n": None, "h": 0.3}, "not an integer"),
        ({"method": "finite_differences", "n": 1}, "at least 2 steps"),
        (
            {"method": "shooting", "fn": "-2/x*y1", "a": 0, "b": 1},
            "not finite at x = 0",
        ),
        (
            {
                "fn": "-y",
                "a": 0,
                "b": 3.141592653589793,
                "alpha": 0,
                "beta": 1,
                "n": 50,
            },
            "no unique solution",
        ),
    ],
)
def test_pipeline_errors_are_shown(overrides, message):
    assert message in _text(run_bvp(form(**overrides)))
