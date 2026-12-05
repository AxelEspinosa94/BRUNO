import os
import sys

# Ensure project root is in path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.base_method import NumericalMethod  # noqa: E402
from core.contract import UIContract  # noqa: E402

contract = UIContract()


def run(module, input_data):
    nm = NumericalMethod(method=module, input_data=input_data)
    nm.validate_input()
    outcome = nm.execute()

    print(f"=== OUTCOME ({module}) ===")
    print(outcome)

    payload_div = contract.resolve(input_data["calculation_mode"], outcome)
    print(f"\n=== PAYLOAD TYPE ({module}) ===")
    print(payload_div.children[0].children if payload_div.children else "empty")
    print()


"""
IVP example:
y' = x + y, y(0) = 1
Solve on [0, 1] with h = 0.1 using RK4
"""
run(
    "ode_ivp",
    {
        "mode": "function",
        "calculation_mode": "rk4",
        "function": "x + y",
        "bounds": [0.0, 1.0],
        "y0": 1.0,
        "step": {"mode": "fixed", "h": 0.1},
    },
)

"""
BVP example:
y'' = 12 x**2, y(0) = 0, y(1) = 1  (exact: y = x**4)
Solve with finite differences, n = 20
"""
run(
    "ode_bvp",
    {
        "mode": "function",
        "calculation_mode": "finite_differences",
        "function": "12*x**2",
        "bounds": [0.0, 1.0],
        "boundary": {"type": "dirichlet", "alpha": 0.0, "beta": 1.0},
        "step": {"mode": "fixed", "n": 20},
    },
)
