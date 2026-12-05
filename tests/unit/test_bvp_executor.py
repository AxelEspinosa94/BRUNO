"""
Executor tests for ode_bvp. Reference values come from the worked examples in
docs/theory/ode_bvp/ (Burden & Faires, ch. 11).
"""

import numpy as np
import pandas as pd
import pytest

from core.base_method import NumericalMethod
from core.contract import UIContract
from core.exceptions import ExecutionError
from core.ode_bvp.ode_bvp import BVP
from strategies.executors.ode_bvp.methods.tridiagonal import solve_tridiagonal
from strategies.executors.ode_bvp.ode_bvp_executors import BVPExecutor

LINEAR = {
    "mode": "function",
    "function": "-2/x*y1 + 2/x**2*y + sin(log(x))/x**2",
    "bounds": [1, 2],
    "boundary": {"alpha": 1, "beta": 2},
    "step": {"mode": "fixed", "n": 10},
}
NONLINEAR = {
    "mode": "function",
    "function": "(32 + 2*x**3 - y*y1)/8",
    "bounds": [1, 3],
    "boundary": {"alpha": 17, "beta": 43 / 3},
    "step": {"mode": "fixed", "n": 20},
}
C2 = (8 - 12 * np.sin(np.log(2)) - 4 * np.cos(np.log(2))) / 70
C1 = 11 / 10 - C2


def exact_linear(x):
    return C1 * x + C2 / x**2 - 0.3 * np.sin(np.log(x)) - 0.1 * np.cos(np.log(x))


def exact_nonlinear(x):
    return x**2 + 16 / x


def run(method, problem, **overrides):
    return BVPExecutor().run(BVP({**problem, "calculation_mode": method, **overrides}))


# ---------------------------------------------------------------- linear shooting
def test_linear_shooting_matches_theory_table():
    out = run("shooting", LINEAR)
    assert out["variant"] == "linear" and out["iterations"] is None
    assert out["slope_at_a"] == pytest.approx(0.91762140, abs=5e-9)
    table = out["table"]
    assert table["u"].iloc[10] == pytest.approx(1.46472815, abs=5e-9)
    assert table["v"].iloc[10] == pytest.approx(0.58332538, abs=5e-9)
    assert out["y"][1] == pytest.approx(1.09262916, abs=5e-9)
    assert (
        np.max(np.abs(np.array(out["y"]) - exact_linear(np.array(out["x"])))) < 1.5e-7
    )


# ---------------------------------------------------------------- linear FD
def test_linear_finite_differences_matches_theory_table():
    out = run("finite_differences", LINEAR)
    assert out["variant"] == "linear"
    expected = [
        1.0,
        1.09260052,
        1.18704313,
        1.28333687,
        1.38140205,
        1.48112026,
        1.58235990,
        1.68498902,
        1.78888175,
        1.89392110,
        2.0,
    ]
    assert np.allclose(out["y"], expected, atol=5e-9)


# ---------------------------------------------------------------- nonlinear shooting
def test_newton_shooting_matches_theory_iterations():
    out = run("shooting", NONLINEAR)
    it = out["iterations"]
    assert out["iteration_method"] == "newton" and list(it["k"]) == [0, 1, 2, 3, 4, 5]
    assert it["t"].iloc[1] == pytest.approx(-16.3175826768, abs=1e-9)
    assert it["dphi"].iloc[0] == pytest.approx(0.410155, abs=1e-6)
    assert out["slope_at_a"] == pytest.approx(-14.0001919171, abs=1e-9)
    assert out["y"][4] == pytest.approx(13.38863181, abs=5e-8)


def test_secant_shooting_matches_theory_iterations():
    out = run("shooting", NONLINEAR, iteration={"method": "secant"})
    it = out["iterations"]
    assert out["iteration_method"] == "secant" and len(it) == 8
    assert it["t"].iloc[1] == pytest.approx(-4.4062678963, abs=1e-9)
    assert out["slope_at_a"] == pytest.approx(-14.0001919171, abs=1e-9)


def test_initial_slope_is_used():
    out = run("shooting", NONLINEAR, iteration={"initial_slope": -14})
    assert out["iterations"]["t"].iloc[0] == -14 and len(out["iterations"]) < 6


# ---------------------------------------------------------------- nonlinear FD
def test_nonlinear_finite_differences_matches_theory():
    out = run("finite_differences", NONLINEAR)
    it = out["iterations"]
    assert out["iteration_method"] == "newton" and len(it) == 5
    assert it["max|correction|"].iloc[0] == pytest.approx(3.66, abs=0.01)
    assert out["y"][4] == pytest.approx(13.38629656, abs=5e-8)


# ---------------------------------------------------------------- order of accuracy
@pytest.mark.parametrize(
    "method, problem, exact, order, ns",
    [
        ("shooting", LINEAR, exact_linear, 4, (10, 20)),
        ("finite_differences", LINEAR, exact_linear, 2, (20, 40)),
        ("shooting", NONLINEAR, exact_nonlinear, 4, (20, 40)),
        ("finite_differences", NONLINEAR, exact_nonlinear, 2, (20, 40)),
    ],
)
def test_observed_order(method, problem, exact, order, ns):
    errors = []
    for n in ns:
        out = run(method, problem, step={"mode": "fixed", "n": n})
        errors.append(np.max(np.abs(np.array(out["y"]) - exact(np.array(out["x"])))))
    assert np.log2(errors[0] / errors[1]) == pytest.approx(order, abs=0.2)


# ---------------------------------------------------------------- payload
@pytest.mark.parametrize("method", ["shooting", "finite_differences"])
def test_payload_shape(method):
    out = run(method, LINEAR)
    for key in (
        "calculation_mode",
        "variant",
        "expression",
        "expression_format",
        "table",
        "x",
        "y",
        "slope_at_a",
        "a",
        "b",
        "alpha",
        "beta",
        "N",
        "h",
        "warnings",
    ):
        assert key in out, key
    assert isinstance(out["table"], pd.DataFrame)
    assert list(out["table"].columns[:4]) == ["i", "x", "y", "y1"]
    assert out["y"][0] == 1.0 and out["y"][-1] == 2.0
    assert out["expression"].startswith("y'' = ") and "y(1) = 1" in out["expression"]
    assert out["expression_format"] == "latex" and out["method_expression"]


def test_table_y1_approximates_the_derivative():
    out = run("shooting", NONLINEAR)
    x = np.array(out["x"])
    assert np.max(np.abs(out["table"]["y1"] - (2 * x - 16 / x**2))) < 1e-3


# ---------------------------------------------------------------- errors and warnings
def test_shooting_detects_problem_without_unique_solution():
    with pytest.raises(ExecutionError, match=r"v\(b\).*no unique solution"):
        run(
            "shooting",
            {
                **LINEAR,
                "function": "-y",
                "bounds": [0, np.pi],
                "boundary": {"alpha": 0, "beta": 1},
                "step": {"mode": "fixed", "n": 50},
            },
        )


def test_shooting_warns_about_ill_conditioning():
    problem = {
        **LINEAR,
        "function": "1600*y",
        "bounds": [0, 1],
        "boundary": {"alpha": 1, "beta": np.exp(-40)},
        "step": {"mode": "fixed", "n": 2000},
    }
    shooting = run("shooting", problem)
    assert any("digits are lost" in w for w in shooting["warnings"])
    fd = run("finite_differences", problem)
    assert fd["warnings"] == []
    exact = np.exp(-40 * np.array(fd["x"]))
    assert np.max(np.abs(np.array(fd["y"]) - exact)) < 1e-4


@pytest.mark.parametrize("method", ["shooting", "finite_differences"])
def test_non_convergence_is_reported(method):
    with pytest.raises(ExecutionError, match="did not converge after 1 iterations"):
        run(method, NONLINEAR, iteration={"max_iter": 1})


def test_divergent_initial_slope_is_reported():
    with np.errstate(all="ignore"), pytest.raises(ExecutionError, match="diverged"):
        run(
            "shooting",
            {
                **NONLINEAR,
                "function": "y**2",
                "bounds": [0, 2],
                "boundary": {"alpha": 1, "beta": 1},
            },
            iteration={"initial_slope": 50},
        )


# ---------------------------------------------------------------- tridiagonal solver
def test_thomas_matches_dense_solver():
    rng = np.random.default_rng(0)
    n = 30
    lower, upper = rng.uniform(-1, 0, n - 1), rng.uniform(-1, 0, n - 1)
    diag = 2.5 + rng.uniform(0, 1, n)
    rhs = rng.normal(size=n)
    A = np.diag(diag) + np.diag(lower, -1) + np.diag(upper, 1)
    assert np.allclose(
        solve_tridiagonal(lower, diag, upper, rhs), np.linalg.solve(A, rhs)
    )


def test_thomas_falls_back_when_a_pivot_vanishes():
    lower, diag, upper, rhs = (
        np.array([1.0]),
        np.array([0.0, 1.0]),
        np.array([1.0]),
        np.array([2.0, 3.0]),
    )
    assert np.allclose(solve_tridiagonal(lower, diag, upper, rhs), [1.0, 2.0])


def test_thomas_singular_system_is_an_execution_error():
    with pytest.raises(ExecutionError, match="singular"):
        solve_tridiagonal(
            np.array([1.0]), np.array([1.0, 1.0]), np.array([1.0]), np.ones(2)
        )


# ---------------------------------------------------------------- full pipeline
@pytest.mark.parametrize("method", ["shooting", "finite_differences"])
def test_full_pipeline(method):
    nm = NumericalMethod("ode_bvp", {**LINEAR, "calculation_mode": method})
    assert nm.validate_input() is True
    outcome = nm.execute()
    assert outcome["status"] == "success" and "warnings" not in outcome
    view = UIContract().resolve(method, outcome)
    assert view.className == "result-container"


def test_pipeline_forwards_validator_warning_and_executor_error():
    data = {
        **LINEAR,
        "calculation_mode": "shooting",
        "function": "-y",
        "bounds": [0, np.pi],
        "boundary": {"alpha": 0, "beta": 1},
        "step": {"mode": "fixed", "n": 50},
    }
    nm = NumericalMethod("ode_bvp", data)
    nm.validate_input()
    outcome = nm.execute()
    assert outcome["status"] == "error" and outcome["error_type"] == "ExecutionError"
    assert any("q(x)" in w for w in outcome["warnings"])
    view = UIContract().resolve("shooting", outcome)
    assert [c.className for c in view.children] == ["result-warning", "result-error"]


def test_pipeline_forwards_executor_warning():
    data = {
        **LINEAR,
        "calculation_mode": "shooting",
        "function": "1600*y",
        "bounds": [0, 1],
        "boundary": {"alpha": 1, "beta": float(np.exp(-40))},
        "step": {"mode": "fixed", "n": 2000},
    }
    nm = NumericalMethod("ode_bvp", data)
    nm.validate_input()
    outcome = nm.execute()
    assert outcome["status"] == "success"
    assert any("digits are lost" in w for w in outcome["warnings"])
