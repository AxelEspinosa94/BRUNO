import numpy as np

from core.exceptions import ExecutionError

# Shooting: max|v| / |v(b)| above this means v(b) ≈ 0 (no unique solution)
SINGULARITY_RATIO = 1e6
# Shooting: intermediate IVP values this large lose about log10(growth) digits
ILL_CONDITIONING_GROWTH = 1e10


def initial_guess(instance):
    """Straight line between the boundary values on the whole mesh."""
    slope = (instance.beta - instance.alpha) / (instance.b - instance.a)
    return instance.alpha + slope * (instance.x - instance.a), slope


def derivative_on_mesh(w, x):
    """y' at every node: central inside, second-order one-sided at the ends."""
    return np.gradient(w, x, edge_order=2)


def require_finite(values, method, what):
    if not np.all(np.isfinite(values)):
        raise ExecutionError(
            f"{method}: {what} is not finite. The problem may be singular on the "
            "interval or the iteration diverged; try another initial slope, a finer "
            "mesh or the other method."
        )


def not_converged(method, max_iter, residual, hint):
    return ExecutionError(
        f"{method}: did not converge after {max_iter} iterations "
        f"(last residual {residual:.3e}). {hint}"
    )
