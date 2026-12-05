# tests/stress/test_ode_bvp_UI_stress.py
"""
Stress tests for ode_bvp through the same path as the UI
(build_input_data → NumericalMethod → UIContract).

They check that extreme, ill-conditioned or malformed inputs end in a result
(possibly with warnings) or in a controlled error view, never in an uncaught
exception or an endless iteration.
"""

import numpy as np
import pytest
from dash import html

from app.callbacks.ode_bvp.ode_bvp_callbacks import build_input_data, run_bvp
from core.base_method import NumericalMethod
from core.contract import UIContract

contract = UIContract()

METHODS = ["shooting", "finite_differences"]


def make_outcome(method, function, bounds, alpha, beta, iteration=None, **step):
    """Como el callback: errores de construcción y validación también son outcome."""
    data = {
        "mode": "function",
        "calculation_mode": method,
        "function": function,
        "bounds": list(bounds),
        "boundary": {"type": "dirichlet", "alpha": alpha, "beta": beta},
        "step": {"mode": "fixed", **step},
    }
    if iteration:
        data["iteration"] = iteration
    try:
        nm = NumericalMethod("ode_bvp", data)
        nm.validate_input()
    except Exception as e:
        return {
            "status": "error",
            "error_type": type(e).__name__,
            "message": str(e),
            "context": data,
        }
    with np.errstate(all="ignore"):
        return nm.execute()


def assert_view(method, outcome):
    view = contract.resolve(method, outcome)
    assert isinstance(view, html.Div)
    return view


# ═══════════════════════════════════════════════════════════════
# 1. INTERVALOS Y MALLAS EXTREMOS
# ═══════════════════════════════════════════════════════════════


@pytest.mark.parametrize("method", METHODS)
def test_intervalo_grande(method):
    """[0, 200] con un problema de difusión-reacción suave."""
    outcome = make_outcome(method, "0.01*y + sin(x/20)", (0, 200), 0.0, 1.0, n=4_000)
    assert outcome["status"] == "success"
    assert_view(method, outcome)


@pytest.mark.parametrize("method", METHODS)
def test_intervalo_negativo_y_pequeno(method):
    outcome = make_outcome(method, "y", (-1e-3, 0), 1.0, 2.0, n=10)
    assert outcome["status"] == "success"
    assert outcome["result"]["x"][0] == -1e-3 and outcome["result"]["x"][-1] == 0.0


@pytest.mark.parametrize("method", METHODS)
def test_muchos_pasos(method):
    n = 20_000 if method == "finite_differences" else 5_000
    outcome = make_outcome(
        method, "-2/x*y1 + 2/x**2*y + sin(log(x))/x**2", (1, 2), 1.0, 2.0, n=n
    )
    assert outcome["status"] == "success" and len(outcome["result"]["table"]) == n + 1


def test_malla_minima_diferencias_finitas():
    """N = 2: un solo nodo interior."""
    outcome = make_outcome("finite_differences", "12*x**2", (0, 1), 0.0, 1.0, n=2)
    assert outcome["status"] == "success" and len(outcome["result"]["y"]) == 3


@pytest.mark.parametrize("method", METHODS)
def test_valores_de_frontera_extremos(method):
    outcome = make_outcome(method, "0", (0, 1), -1e12, 1e12, n=10)
    assert outcome["status"] == "success"
    # relative accuracy: 1e12 values carry ~1e-4 absolute rounding error
    assert np.allclose(
        outcome["result"]["y"], np.linspace(-1e12, 1e12, 11), rtol=0, atol=1e-2
    )


# ═══════════════════════════════════════════════════════════════
# 2. PROBLEMAS MAL CONDICIONADOS O SIN SOLUCIÓN ÚNICA
# ═══════════════════════════════════════════════════════════════


@pytest.mark.parametrize("lam", [20, 30, 40])
def test_modo_creciente(lam):
    """y'' = λ²y: shooting pierde dígitos (warning), diferencias finitas no."""
    beta = float(np.exp(-lam))
    shooting = make_outcome("shooting", f"{lam**2}*y", (0, 1), 1.0, beta, n=2_000)
    fd = make_outcome("finite_differences", f"{lam**2}*y", (0, 1), 1.0, beta, n=2_000)
    assert shooting["status"] == fd["status"] == "success"
    if lam >= 30:
        assert any("digits are lost" in w for w in shooting.get("warnings", []))
    x = np.array(fd["result"]["x"])
    assert np.max(np.abs(np.array(fd["result"]["y"]) - np.exp(-lam * x))) < 1e-4
    assert_view("shooting", shooting)


def test_problema_sin_solucion_unica():
    """y'' = -y en [0, π] con y(π) = 1 no tiene solución."""
    shooting = make_outcome("shooting", "-y", (0, np.pi), 0.0, 1.0, n=50)
    assert shooting["status"] == "error" and shooting["error_type"] == "ExecutionError"
    fd = make_outcome("finite_differences", "-y", (0, np.pi), 0.0, 1.0, n=50)
    assert any("q(x)" in w for w in fd.get("warnings", []))  # FD calcula, pero avisa
    for method, outcome in (("shooting", shooting), ("finite_differences", fd)):
        assert_view(method, outcome)


@pytest.mark.parametrize("method", METHODS)
def test_coeficiente_singular_dentro_del_intervalo(method):
    outcome = make_outcome(method, "y/(x - 0.5)", (0, 1), 0.0, 1.0, n=10)
    assert outcome["status"] == "error" and outcome["error_type"] == "ValidationError"
    assert_view(method, outcome)


def test_conveccion_dominante_oscila_pero_avisa():
    outcome = make_outcome("finite_differences", "-200*y1", (0, 1), 0.0, 1.0, n=10)
    assert outcome["status"] == "success"
    assert any("Use n ≥ 101" in w for w in outcome["warnings"])


# ═══════════════════════════════════════════════════════════════
# 3. ITERACIONES NO LINEALES: NUNCA SIN FIN
# ═══════════════════════════════════════════════════════════════


@pytest.mark.parametrize("method", METHODS)
@pytest.mark.parametrize("max_iter", [1, 2])
def test_limite_de_iteraciones(method, max_iter):
    outcome = make_outcome(
        method,
        "(32 + 2*x**3 - y*y1)/8",
        (1, 3),
        17.0,
        43 / 3,
        iteration={"max_iter": max_iter},
        n=20,
    )
    assert outcome["status"] == "error" and "did not converge" in outcome["message"]


@pytest.mark.parametrize("tol", [1e-30, 1e-300])
@pytest.mark.parametrize("method", METHODS)
def test_tolerancia_muy_pequena_siempre_termina(method, tol):
    """Siempre termina: converge si el residuo llega a 0.0, o se corta en max_iter."""
    outcome = make_outcome(
        method,
        "(32 + 2*x**3 - y*y1)/8",
        (1, 3),
        17.0,
        43 / 3,
        iteration={"tol": tol, "max_iter": 30},
        n=20,
    )
    if outcome["status"] == "error":
        assert "did not converge after 30" in outcome["message"]
    else:
        assert len(outcome["result"]["iterations"]) <= 31


@pytest.mark.parametrize("root_finder", ["newton", "secant"])
def test_pendiente_inicial_que_diverge(root_finder):
    outcome = make_outcome(
        "shooting",
        "y**2",
        (0, 2),
        1.0,
        1.0,
        iteration={"method": root_finder, "initial_slope": 50},
        n=200,
    )
    assert outcome["status"] == "error" and outcome["error_type"] == "ExecutionError"
    assert_view("shooting", outcome)


@pytest.mark.parametrize("method", METHODS)
def test_no_lineal_fuerte(method):
    """Bratu: y'' = -exp(y), y(0) = y(1) = 0 (dos soluciones; converge a la menor)."""
    outcome = make_outcome(method, "-exp(y)", (0, 1), 0.0, 0.0, n=100)
    assert outcome["status"] == "success"
    assert 0 < max(outcome["result"]["y"]) < 0.2


# ═══════════════════════════════════════════════════════════════
# 4. FUNCIONES DIFÍCILES
# ═══════════════════════════════════════════════════════════════


@pytest.mark.parametrize(
    "function",
    [
        "Piecewise((1, x < 0.5), (-1, True))",  # discontinua
        "Abs(x - 0.5)",  # no derivable
        "sin(50*x)",  # muy oscilatoria
        "exp(-x**2)*y",  # coeficiente sin primitiva elemental
        "y/(1 + y**2)",  # no lineal acotada
        "0",  # recta
    ],
)
@pytest.mark.parametrize("method", METHODS)
def test_funciones_dificiles(method, function):
    outcome = make_outcome(method, function, (0, 1), 0.0, 1.0, n=400)
    assert outcome["status"] == "success"
    assert np.all(np.isfinite(outcome["result"]["y"]))


# ═══════════════════════════════════════════════════════════════
# 5. ENTRADAS MALFORMADAS DESDE LA UI → SIEMPRE UNA VISTA
# ═══════════════════════════════════════════════════════════════


@pytest.mark.parametrize(
    "fn, a, b, alpha, beta, step_by, n, h, tol, max_iter, slope",
    [
        (None, None, None, None, None, "n", None, None, None, None, None),  # vacío
        ("", 1, 2, 1, 2, "n", 10, None, None, None, None),  # f vacía
        ("y1 +* y", 1, 2, 1, 2, "n", 10, None, None, None, None),  # sintaxis
        ("__import__('os')", 1, 2, 1, 2, "n", 10, None, None, None, None),  # inyección
        ("y'' + y", 1, 2, 1, 2, "n", 10, None, None, None, None),  # comillas
        ("y2", 1, 2, 1, 2, "n", 10, None, None, None, None),  # lado izquierdo
        ("1 if x < 1 else 0", 1, 2, 1, 2, "n", 10, None, None, None, None),  # ternario
        ("y", 2, 2, 1, 2, "n", 10, None, None, None, None),  # intervalo nulo
        ("y", 1, 2, None, 2, "n", 10, None, None, None, None),  # sin alpha
        ("y", 1, 2, 1, float("nan"), "n", 10, None, None, None, None),  # beta NaN
        ("y", 1, 2, 1, 2, "n", 0, None, None, None, None),  # n = 0
        ("y", 1, 2, 1, 2, "h", None, 0.3, None, None, None),  # h no divide
        ("y", 1, 2, 1, 2, "h", None, None, None, None, None),  # h vacío
        ("y*y1", 1, 2, 1, 2, "n", 10, None, -1, None, None),  # tol negativa
        ("y*y1", 1, 2, 1, 2, "n", 10, None, None, 0, None),  # max_iter = 0
        ("y*y1", 1, 2, 1, 2, "n", 10, None, None, 2.5, None),  # max_iter no entero
        ("y*y1", 1, 2, 1, 2, "n", 10, None, None, None, float("inf")),  # pendiente inf
    ],
)
@pytest.mark.parametrize("method", METHODS)
def test_entradas_malformadas_devuelven_vista(
    method, fn, a, b, alpha, beta, step_by, n, h, tol, max_iter, slope
):
    data = build_input_data(
        method, fn, a, b, alpha, beta, step_by, n, h, "newton", tol, max_iter, slope
    )
    view = run_bvp(data)
    assert isinstance(view, html.Div)
    if method == "finite_differences" and slope is not None:
        return  # FD no envía la pendiente inicial: el cálculo puede ser válido
    assert view.className == "result-error"


# ═══════════════════════════════════════════════════════════════
# 6. DETERMINISMO
# ═══════════════════════════════════════════════════════════════


@pytest.mark.parametrize("method", METHODS)
def test_determinismo(method):
    args = (method, "(32 + 2*x**3 - y*y1)/8", (1, 3), 17.0, 43 / 3)
    r1, r2 = make_outcome(*args, n=200)["result"], make_outcome(*args, n=200)["result"]
    assert np.array_equal(r1["y"], r2["y"])


def test_ejecuciones_repetidas_no_acumulan_estado():
    """Ni las advertencias ni los resultados se arrastran entre clics."""
    warned = make_outcome("finite_differences", "-y", (0, 1), 0.0, 1.0, n=20)
    clean = [
        make_outcome("finite_differences", "y", (0, 1), 0.0, 1.0, n=20)
        for _ in range(20)
    ]
    assert warned.get("warnings")
    assert all("warnings" not in c for c in clean)
    assert len({c["result"]["y"][5] for c in clean}) == 1
