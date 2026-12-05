import pandas as pd


def _bc_latex(instance):
    a, b = f"{instance.a:g}", f"{instance.b:g}"
    alpha, beta = f"{instance.alpha:g}", f"{instance.beta:g}"
    return rf"y({a}) = {alpha},\quad y({b}) = {beta}"


def build_payload(instance, result, method_expression=None):
    """
    Unifies the output of every BVP method (same role as ode_ivp/payload.py).

    result: {"Y": ndarray (N + 1, 2) with columns (y, y'), "slope", "variant",
             "extras": {column: values}, "iterations": list[dict] | None,
             "warnings": list[str]}
    """
    Y = result["Y"]
    x = instance.x

    data = {"i": list(range(len(x))), "x": x, "y": Y[:, 0], "y1": Y[:, 1]}
    data.update(result.get("extras", {}))
    iterations = result.get("iterations")

    return {
        "calculation_mode": instance.calculation_mode,
        "variant": result["variant"],
        "iteration_method": result.get("iteration_method"),
        # The interpreted problem: lets the user confirm how y, y1 were read
        "expression": rf"{instance.equation},\qquad {_bc_latex(instance)}",
        "expression_format": "latex",
        "method_expression": method_expression,
        "table": pd.DataFrame(data),
        "iterations": pd.DataFrame(iterations) if iterations else None,
        "x": x.tolist(),
        "y": Y[:, 0].tolist(),
        "components": ["y"],
        "plot_type": "curve",
        "slope_at_a": (
            result.get("slope") if result.get("slope") is not None else float(Y[0, 1])
        ),
        "a": instance.a,
        "b": instance.b,
        "alpha": instance.alpha,
        "beta": instance.beta,
        "N": instance.N,
        "h": instance.h,
        "warnings": list(result.get("warnings", [])),
    }
