"""
Unit tests for the ode_bvp validator.

Errors: conditions that would make the computation fail.
Warnings: sufficient-but-not-necessary conditions (uniqueness, diagonal dominance).
"""

import numpy as np
import pytest

from app.utils.rule_loader import load_rule
from core.exceptions import CatalogLoadError, ValidationError
from strategies.validators.ode_bvp.ode_bvp_validators import BVPValidator

LINEAR = "-2/x*y1 + 2/x**2*y + sin(log(x))/x**2"
NONLINEAR = "(32 + 2*x**3 - y*y1)/8"


def make(method="finite_differences", **overrides):
    data = {
        "mode": "function",
        "calculation_mode": method,
        "function": LINEAR,
        "bounds": [1, 2],
        "boundary": {"type": "dirichlet", "alpha": 1, "beta": 2},
        "step": {"mode": "fixed", "n": 10},
    }
    data.update(overrides)
    return data


@pytest.fixture
def validator():
    return BVPValidator()


def warnings_for(validator, method="finite_differences", **overrides):
    assert validator.validate(make(method, **overrides)) is True
    return validator.warnings


# ---------------------------------------------------------------- theory problems
@pytest.mark.parametrize("method", ["shooting", "finite_differences"])
def test_theory_problems_pass_without_warnings(validator, method):
    assert warnings_for(validator, method) == []
    nonlinear = dict(
        function=NONLINEAR,
        bounds=[1, 3],
        boundary={"alpha": 17, "beta": 43 / 3},
        step={"mode": "fixed", "n": 20},
    )
    assert warnings_for(validator, method, **nonlinear) == []


def test_warnings_are_reset_between_calls(validator):
    assert warnings_for(validator, function="-y", bounds=[0, 1])
    assert warnings_for(validator) == []


# ---------------------------------------------------------------- errors
@pytest.mark.parametrize(
    "overrides, match",
    [
        ({"mode": "table"}, "mode='function'"),
        ({"calculation_mode": "rk4"}, "Not supported method"),
        ({"calculation_mode": None}, "Not supported method"),
    ],
)
def test_mode_and_method(validator, overrides, match):
    with pytest.raises(ValidationError, match=match):
        validator.validate({**make(), **overrides})


def test_finite_differences_need_an_interior_node(validator):
    with pytest.raises(ValidationError, match="at least 2 steps; got N = 1"):
        validator.validate(make(step={"mode": "fixed", "n": 1}))
    assert warnings_for(validator, step={"mode": "fixed", "n": 2}) == []


def test_shooting_accepts_a_single_step(validator):
    assert validator.validate(make("shooting", step={"mode": "fixed", "n": 1})) is True


def test_singularity_at_boundary_depends_on_the_method(validator):
    """p = -2/x on [0, 1]: FD only uses interior nodes, RK4 evaluates x = 0."""
    data = dict(function="-2/x*y1", bounds=[0, 1])
    validator.validate(make("finite_differences", **data))  # no error
    with pytest.raises(ValidationError, match=r"p\(x\).*not finite at x = 0"):
        validator.validate(make("shooting", **data))


@pytest.mark.parametrize("method", ["shooting", "finite_differences"])
def test_interior_singularity_is_an_error(validator, method):
    with pytest.raises(ValidationError, match=r"r\(x\).*not finite"):
        validator.validate(make(method, function="log(x)", bounds=[-1, 1]))
    with pytest.raises(ValidationError, match=r"q\(x\).*not finite at x = 0.5"):
        validator.validate(make(method, function="y/(x - 0.5)", bounds=[0, 1]))


# ---------------------------------------------------------------- warnings: uniqueness
@pytest.mark.parametrize("method", ["shooting", "finite_differences"])
def test_negative_q_warns(validator, method):
    (w,) = warnings_for(
        validator,
        method,
        function="-y",
        bounds=[0, np.pi],
        step={"mode": "fixed", "n": 50},
    )
    assert "q(x) = ∂f/∂y < 0" in w and "sufficient, not necessary" in w


@pytest.mark.parametrize("function", ["x**2", "-50*y1", "0", "y", "exp(x)*y"])
def test_nonnegative_q_does_not_warn_about_uniqueness(validator, function):
    msgs = warnings_for(validator, "shooting", function=function, bounds=[0, 1])
    assert not any("uniqueness" in m for m in msgs)


def test_nonlinear_uniqueness_checked_on_initial_guess(validator):
    (w,) = warnings_for(
        validator,
        "shooting",
        function="-y**3",
        bounds=[0, 1],
        boundary={"alpha": 1, "beta": 2},
    )
    assert "∂f/∂y < 0" in w and "along the initial guess" in w


def test_nonlinear_non_finite_on_initial_guess_is_a_warning(validator):
    msgs = warnings_for(
        validator,
        "shooting",
        function="y1 + 1/y",
        bounds=[0, 1],
        boundary={"alpha": -1, "beta": 1},
    )
    assert any("f is not finite at x = 0.5 along the initial guess" in m for m in msgs)


# ---------------------------------------------------------- warnings: step size (FD)
def test_step_size_warning_with_suggested_n(validator):
    data = dict(function="-50*y1", bounds=[0, 1], boundary={"alpha": 0, "beta": 1})
    (w,) = warnings_for(validator, **data)
    assert "h < 2/L = 0.04" in w and "Use n ≥ 26." in w
    assert warnings_for(validator, **{**data, "step": {"mode": "fixed", "n": 26}}) == []
    assert warnings_for(validator, "shooting", **data) == []  # FD-only rule


def test_step_size_warning_when_refining_does_not_help(validator):
    (w,) = warnings_for(validator, function="-2/x*y1", bounds=[0, 1])
    assert "Refining the mesh does not fix it" in w and "Use n" not in w


def test_step_size_nonlinear_uses_initial_guess(validator):
    """f_y1 = -y: along the guess y goes from 100 to 100 → L = 100 → n ≥ 51."""
    (w,) = warnings_for(
        validator, function="-y*y1", bounds=[0, 1], boundary={"alpha": 100, "beta": 100}
    )
    assert "initial guess" in w and "Use n ≥ 51." in w


# ---------------------------------------------------------------- catalog
def test_catalog_entry_for_every_supported_method(validator):
    for method in validator.catalog["SUPPORTED_METHODS"]:
        entry = validator.catalog[method]
        assert isinstance(entry, dict) and "min_steps" in entry["params"]


def test_every_rule_path_resolves(validator):
    paths = list(validator.catalog["common_rules"])
    for method in validator.catalog["SUPPORTED_METHODS"]:
        paths += validator.catalog[method].get("rules", [])
    for path in paths:
        assert callable(load_rule(path)), path


def test_missing_catalog_entry_is_a_catalog_error(validator, monkeypatch):
    monkeypatch.setitem(
        validator.catalog,
        "SUPPORTED_METHODS",
        validator.catalog["SUPPORTED_METHODS"] + ["collocation"],
    )
    with pytest.raises(CatalogLoadError, match="collocation"):
        validator.validate(make("finite_differences", calculation_mode="collocation"))
