import statistics
import time

import pytest

from app.utils.build_function import build_function
from core.base_method import NumericalMethod

LINEAR = {
    "function": "-2/x*y1 + 2/x**2*y + sin(log(x))/x**2",
    "bounds": [1, 2],
    "boundary": {"alpha": 1, "beta": 2},
}
NONLINEAR = {
    "function": "(32 + 2*x**3 - y*y1)/8",
    "bounds": [1, 3],
    "boundary": {"alpha": 17, "beta": 43 / 3},
}

# (method, problem, iteration settings): every variant the executor can take
VARIANTS = {
    "shooting_linear": ("shooting", LINEAR, None),
    "shooting_newton": ("shooting", NONLINEAR, {"method": "newton"}),
    "shooting_secant": ("shooting", NONLINEAR, {"method": "secant"}),
    "fd_linear": ("finite_differences", LINEAR, None),
    "fd_newton": ("finite_differences", NONLINEAR, None),
}

# Steps per variant: shooting integrates IVPs step by step (2 or 4 equations per
# iteration); finite differences solve one O(N) tridiagonal system per iteration.
N_PERF = {
    "shooting_linear": 4_000,
    "shooting_newton": 4_000,
    "shooting_secant": 4_000,
    "fd_linear": 20_000,
    "fd_newton": 20_000,
}

# Limits (s). Measured on a VM: ~0.35, 1.35, 1.0, 0.03 and 0.13 s respectively;
# the margin absorbs system and CI noise.
LIMITS = {
    "shooting_linear": 2.0,
    "shooting_newton": 6.0,
    "shooting_secant": 5.0,
    "fd_linear": 0.5,
    "fd_newton": 1.5,
}

# Mesh sizes for the scaling test (FD needs larger N to be measurable)
N_SCALING = {
    "shooting_linear": (500, 2_000),
    "shooting_newton": (500, 2_000),
    "shooting_secant": (500, 2_000),
    "fd_linear": (5_000, 20_000),
    "fd_newton": (5_000, 20_000),
}


def make_outcome(variant, n, function=None):
    method, problem, iteration = VARIANTS[variant]
    data = {
        "mode": "function",
        "calculation_mode": method,
        **problem,
        "step": {"mode": "fixed", "n": n},
    }
    if function is not None:
        data["function"] = function
    if iteration:
        data["iteration"] = iteration
    nm = NumericalMethod(method="ode_bvp", input_data=data)
    nm.validate_input()
    t0 = time.perf_counter()
    outcome = nm.execute()
    elapsed = time.perf_counter() - t0
    return outcome, elapsed


def median_time(variant, n, runs=3, **kwargs):
    return statistics.median(make_outcome(variant, n, **kwargs)[1] for _ in range(runs))


@pytest.fixture(scope="session", autouse=True)
def warmup_sympy():
    build_function("sin(x) + exp(y) + y1", ["x", "y", "y1"])


# ────────────────────────────────────────────────────────────────
# PERFORMANCE: tiempo de ejecución
# ────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("variant", list(VARIANTS))
def test_performance(variant):
    outcome, elapsed = make_outcome(variant, N_PERF[variant])
    assert outcome["status"] == "success"
    assert (
        elapsed < LIMITS[variant]
    ), f"{variant} tardó {elapsed:.4f}s (límite {LIMITS[variant]}s)"


# ────────────────────────────────────────────────────────────────
# PERFORMANCE: complejidad lineal en N
# ────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("variant", list(VARIANTS))
def test_performance_escala_lineal(variant):
    """
    Cuadruplicar N debe costar ~4x (lineal), lejos de ~16x (cuadrático).
    Detecta, por ejemplo, un solver denso O(N³) en lugar del tridiagonal O(N).
    """
    small, large = N_SCALING[variant]
    ratio = median_time(variant, large) / median_time(variant, small)
    assert ratio < 8.0, f"{variant}: N x4 costó {ratio:.1f}x"


# ────────────────────────────────────────────────────────────────
# PERFORMANCE: determinismo temporal
# ────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("variant", list(VARIANTS))
def test_performance_determinismo(variant):
    """Dos mediciones consecutivas no deben diferir por órdenes de magnitud."""
    n = N_SCALING[variant][0]
    t1, t2 = median_time(variant, n), median_time(variant, n)
    ratio = max(t1, t2) / min(t1, t2)
    assert ratio < 3.0, f"Variación temporal excesiva: {ratio:.2f}x"


# ────────────────────────────────────────────────────────────────
# PERFORMANCE: la función no afecta el orden de magnitud
# ────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("variant", ["shooting_newton", "fd_newton"])
def test_performance_funcion_costosa(variant):
    """
    Agrega a f un término de muchas funciones elementales que vale ~0
    (sin² + cos² − 1), así el problema y su convergencia no cambian.
    """
    costly = (
        "(32 + 2*x**3 - y*y1)/8 + (sin(x)**2 + cos(x)**2 - 1)*exp(-y**2)*log(1 + y1**2)"
    )
    outcome, elapsed = make_outcome(variant, N_PERF[variant], function=costly)
    assert outcome["status"] == "success"
    assert (
        elapsed < 2 * LIMITS[variant]
    ), f"{variant} tardó {elapsed:.4f}s con f costosa"
