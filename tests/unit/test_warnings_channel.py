"""Validator warnings travel NumericalMethod → outcome["warnings"] → UIContract."""

from dash import html

from core.base_method import NumericalMethod
from core.contract import UIContract

IVP_INPUT = {
    "mode": "function",
    "calculation_mode": "rk4",
    "function": "y - x**2 + 1",
    "bounds": [0, 2],
    "y0": 0.5,
    "step": {"mode": "fixed", "n": 10},
}


def _texts(component):
    if isinstance(component, str):
        return [component]
    children = getattr(component, "children", None)
    if isinstance(children, (list, tuple)):
        return [t for c in children if c is not None for t in _texts(c)]
    return _texts(children) if children is not None else []


def _with_warnings(monkeypatch, nm, messages):
    original = nm.validator.validate

    def validate(data):
        result = original(data)
        nm.validator.warnings = list(messages)
        return result

    monkeypatch.setattr(nm.validator, "validate", validate)


def test_validators_without_warnings_keep_the_outcome_unchanged():
    nm = NumericalMethod("ode_ivp", IVP_INPUT)
    nm.validate_input()
    outcome = nm.execute()
    assert nm.warnings == [] and "warnings" not in outcome


def test_warnings_reach_the_outcome(monkeypatch):
    nm = NumericalMethod("ode_ivp", IVP_INPUT)
    _with_warnings(monkeypatch, nm, ["check this"])
    nm.validate_input()
    outcome = nm.execute()
    assert outcome["status"] == "success" and outcome["warnings"] == ["check this"]


def test_warnings_reach_error_outcomes(monkeypatch):
    nm = NumericalMethod(
        "ode_ivp",
        {
            **IVP_INPUT,
            "function": "-1000*y",
            "bounds": [0, 50],
            "step": {"mode": "fixed", "h": 0.1},
        },
    )
    _with_warnings(monkeypatch, nm, ["h is outside the stability region"])
    nm.validate_input()
    outcome = nm.execute()
    assert outcome["status"] == "error" and outcome["warnings"]


def test_contract_shows_warnings_first_on_success():
    contract = UIContract()
    nm = NumericalMethod("ode_ivp", IVP_INPUT)
    nm.validate_input()
    outcome = {**nm.execute(), "warnings": ["first", "second"]}
    view = contract.resolve("rk4", outcome)
    assert view.className == "result-container"
    warning = view.children[0]
    assert warning.className == "result-warning"
    assert _texts(warning) == ["Advertencias", "first", "second"]
    assert len(view.children) == 4  # warning + value + plot + expression


def test_contract_shows_warnings_with_errors():
    outcome = {
        "status": "error",
        "error_type": "ExecutionError",
        "message": "Singular matrix",
        "context": {},
        "warnings": ["q(x) < 0"],
    }
    view = UIContract().resolve("finite_differences", outcome)
    assert isinstance(view, html.Div)
    assert view.children[0].className == "result-warning"
    assert view.children[1].className == "result-error"


def test_contract_without_warnings_is_unchanged():
    outcome = {
        "status": "error",
        "error_type": "ValidationError",
        "message": "x",
        "context": {},
    }
    assert UIContract().resolve("rk4", outcome).className == "result-error"
