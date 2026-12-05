"""
Integration tests for the ode_bvp module (Stage 5).

Cover the full pipeline across layers:
UI form → input_data → NumericalMethod (constructor → validator → executor)
→ Renderer → UIContract, plus consistency between the per-layer catalogs.
"""

import json
from pathlib import Path

import numpy as np
import pytest
from dash import html

from app.callbacks.ode_bvp.ode_bvp_callbacks import build_input_data, run_bvp
from core.base_method import NumericalMethod
from core.contract import UIContract
from core.renderer import Renderer

contract = UIContract()

METHODS = ["shooting", "finite_differences"]
ORDER = {"shooting": 4, "finite_differences": 2}

CATALOGS = {
    "layout": "app/layout/ode_bvp/ode_bvp_layout_catalog.json",
    "constructor": "core/ode_bvp/ode_bvp_constructor_catalog.json",
    "validator": "strategies/validators/ode_bvp/ode_bvp_validation_catalog.json",
    "executor": "strategies/executors/ode_bvp/ode_bvp_executors_catalog.json",
}

# (function, [a, b], alpha, beta, exact solution, linear?)
PROBLEMS = {
    "burden_linear": (
        "-2/x*y1 + 2/x**2*y + sin(log(x))/x**2",
        (1, 2),
        1.0,
        2.0,
        lambda x: (
            1.1 - (c2 := (8 - 12 * np.sin(np.log(2)) - 4 * np.cos(np.log(2))) / 70)
        )
        * x
        + c2 / x**2
        - 0.3 * np.sin(np.log(x))
        - 0.1 * np.cos(np.log(x)),
        True,
    ),
    "growth": ("y", (0, 1), 0.0, np.sinh(1), np.sinh, True),
    "oscillatory_unique": (
        "-y",
        (0, 1),
        0.0,
        1.0,
        lambda x: np.sin(x) / np.sin(1),
        True,
    ),
    "pure_source": ("12*x**2", (0, 1), 0.0, 1.0, lambda x: x**4, True),
    "convection": (
        "-y1 - exp(-x)",
        (0, 1),
        0.0,
        np.exp(-1),
        lambda x: x * np.exp(-x),
        True,
    ),
    "burden_nonlinear": (
        "(32 + 2*x**3 - y*y1)/8",
        (1, 3),
        17.0,
        43 / 3,
        lambda x: x**2 + 16 / x,
        False,
    ),
    "cubic": ("2*y**3", (0, 1), 1.0, 0.5, lambda x: 1 / (1 + x), False),
    "log": ("-y1**2 - y + log(x)", (1, 2), 0.0, np.log(2), np.log, False),
}


def make_input(method, problem="burden_linear", n=20, **extra):
    fn, (a, b), alpha, beta, _, _ = PROBLEMS[problem]
    return {
        "mode": "function",
        "calculation_mode": method,
        "function": fn,
        "bounds": [a, b],
        "boundary": {"type": "dirichlet", "alpha": alpha, "beta": beta},
        "step": {"mode": "fixed", "n": n},
        **extra,
    }


def make_outcome(method, problem="burden_linear", n=20, **extra):
    nm = NumericalMethod("ode_bvp", make_input(method, problem, n, **extra))
    nm.validate_input()
    return nm.execute()


def max_error(outcome, problem):
    exact = PROBLEMS[problem][4]
    x, y = np.array(outcome["result"]["x"]), np.array(outcome["result"]["y"])
    return float(np.max(np.abs(y - exact(x))))


# ────────────────────────────────────────────────────────────────
# Catálogos: todas las capas liberan los mismos métodos
# ────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("layer", list(CATALOGS))
def test_catalogos_liberan_mismos_metodos(layer):
    data = json.loads(Path(CATALOGS[layer]).read_text(encoding="utf-8"))
    released = data.get("SUPPORTED_METHODS") or data.get("supported_methods")
    assert set(released) == set(METHODS)


def test_registro_en_method_catalog():
    entry = json.loads(Path("core/method_catalog.json").read_text(encoding="utf-8"))[
        "ode_bvp"
    ]
    assert entry["classConstructor"] == "core.ode_bvp.ode_bvp.BVP"
    assert entry["classInputValidator"].endswith("BVPValidator")
    assert entry["classExecutor"].endswith("BVPExecutor")


# ────────────────────────────────────────────────────────────────
# Exactitud contra soluciones analíticas
# ────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("problem", list(PROBLEMS))
@pytest.mark.parametrize("method", METHODS)
def test_exactitud_soluciones_analiticas(method, problem):
    outcome = make_outcome(method, problem, n=40)
    assert outcome["status"] == "success", outcome.get("message")
    result = outcome["result"]
    assert result["variant"] == ("linear" if PROBLEMS[problem][5] else "nonlinear")
    tol = 1e-5 if method == "shooting" else 5e-3
    assert max_error(outcome, problem) < tol


@pytest.mark.parametrize(
    "method, problem",
    [
        (m, p)
        for m in METHODS
        for p in ("burden_linear", "growth", "burden_nonlinear", "cubic")
    ],
)
def test_orden_observado(method, problem):
    errs = [max_error(make_outcome(method, problem, n=n), problem) for n in (20, 40)]
    assert np.log2(errs[0] / errs[1]) == pytest.approx(ORDER[method], abs=0.25)


@pytest.mark.parametrize("problem", ["burden_linear", "burden_nonlinear", "log"])
def test_metodos_coinciden_entre_si(problem):
    shooting = np.array(make_outcome("shooting", problem, n=200)["result"]["y"])
    fd = np.array(make_outcome("finite_differences", problem, n=200)["result"]["y"])
    assert np.max(np.abs(shooting - fd)) < 1e-3


@pytest.mark.parametrize("problem", ["burden_nonlinear", "cubic", "log"])
def test_newton_y_secante_dan_la_misma_solucion(problem):
    newton = make_outcome("shooting", problem, iteration={"method": "newton"})["result"]
    secant = make_outcome("shooting", problem, iteration={"method": "secant"})["result"]
    assert np.allclose(newton["y"], secant["y"], atol=1e-9)
    assert len(newton["iterations"]) <= len(secant["iterations"])


# ────────────────────────────────────────────────────────────────
# Equivalencias de entrada
# ────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("method", METHODS)
def test_n_y_h_equivalentes(method):
    by_n = make_outcome(method, n=20)["result"]
    data = make_input(method)
    data["step"] = {"mode": "fixed", "h": 0.05}
    nm = NumericalMethod("ode_bvp", data)
    nm.validate_input()
    by_h = nm.execute()["result"]
    assert np.array_equal(by_n["x"], by_h["x"]) and np.allclose(by_n["y"], by_h["y"])


def test_pendiente_inicial_exacta_converge_inmediatamente():
    outcome = make_outcome(
        "shooting", "burden_nonlinear", iteration={"initial_slope": -14.0001919171}
    )
    assert len(outcome["result"]["iterations"]) <= 2


# ────────────────────────────────────────────────────────────────
# Errores y advertencias por capa
# ────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "overrides, error_type",
    [
        ({"function": "y'' + y"}, "ConstructionError"),
        ({"calculation_mode": "rk4"}, "ConstructionError"),
        ({"boundary": {"type": "neumann", "alpha": 0, "beta": 0}}, "ConstructionError"),
        ({"step": {"mode": "fixed", "n": 1}}, "ValidationError"),
        ({"function": "y/(x - 1.5)"}, "ValidationError"),
    ],
)
def test_errores_por_capa(overrides, error_type):
    data = {**make_input("finite_differences"), **overrides}
    with pytest.raises(Exception) as exc:
        nm = NumericalMethod("ode_bvp", data)
        nm.validate_input()
    assert type(exc.value).__name__ == error_type


def test_error_de_ejecucion_con_advertencia_del_validador():
    data = make_input("shooting", "oscillatory_unique", n=50)
    data["bounds"], data["boundary"]["beta"] = [0, np.pi], 1.0
    nm = NumericalMethod("ode_bvp", data)
    nm.validate_input()
    outcome = nm.execute()
    assert outcome["status"] == "error" and outcome["error_type"] == "ExecutionError"
    assert any("q(x)" in w for w in outcome["warnings"])
    view = contract.resolve("shooting", outcome)
    assert [c.className for c in view.children] == ["result-warning", "result-error"]


def test_advertencia_del_executor_llega_al_contract():
    data = make_input("shooting", "growth", n=2000)
    data["function"], data["boundary"] = "1600*y", {
        "alpha": 1.0,
        "beta": float(np.exp(-40)),
    }
    nm = NumericalMethod("ode_bvp", data)
    nm.validate_input()
    outcome = nm.execute()
    assert any("digits are lost" in w for w in outcome["warnings"])
    assert (
        contract.resolve("shooting", outcome).children[0].className == "result-warning"
    )


# ────────────────────────────────────────────────────────────────
# Renderer + UIContract
# ────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("method", METHODS)
def test_renderer_bloques(method):
    payload = Renderer().render(method, make_outcome(method)["result"])
    blocks = payload["blocks"]
    assert [b["type"] for b in blocks] == ["plot", "markdown"]
    assert blocks[1]["format"] == "latex" and blocks[1]["content"].startswith("y'' = ")


@pytest.mark.parametrize("method", METHODS)
def test_contract_devuelve_div(method):
    view = contract.resolve(method, make_outcome(method))
    assert isinstance(view, html.Div) and view.className == "result-container"


# ────────────────────────────────────────────────────────────────
# UI → backend: el formulario produce el mismo resultado que la API
# ────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("method", METHODS)
def test_formulario_ui_igual_a_api(method):
    fn, (a, b), alpha, beta, _, _ = PROBLEMS["burden_linear"]
    data = build_input_data(
        method,
        fn,
        a,
        b,
        alpha,
        beta,
        "n",
        20,
        None,
        "newton" if method == "shooting" else None,
    )
    expected = make_input(method)
    if method == "shooting":
        expected["iteration"] = {"method": "newton"}
    assert data == expected
    assert run_bvp(data).className == "result-container"
