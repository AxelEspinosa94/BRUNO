"""Golden regression test for the legacy interpolation module (ticket #81).

The golden file freezes what the legacy module returned; see
tests/regression/README.md. When a refactor changes the input or output format,
edit only ``adapt_input`` / ``extract_output`` below.
"""

import pandas as pd
import pytest

from tests.regression._golden import assert_golden_in_sync, check_case, load_golden
from tests.regression.cases import interpolation as cases

MODULE = "interpolation"


def adapt_input(case_input: dict) -> dict:
    """Golden input -> input for NumericalMethod(MODULE, ...)."""
    input_data = dict(case_input)
    if input_data.get("mode") == "table":
        input_data["data"] = pd.DataFrame(input_data["data"])
    return input_data


def extract_output(result: dict) -> dict:
    """Numeric fields of the result that the golden file stores."""
    return {"value": result["value"], "table": result["table"]}


GOLDEN = load_golden(MODULE)


@pytest.mark.parametrize("case", GOLDEN["cases"], ids=lambda case: case["id"])
def test_matches_golden(case):
    check_case(MODULE, case, adapt_input, extract_output, phase=GOLDEN["phase"])


def test_golden_in_sync_with_cases():
    assert_golden_in_sync(GOLDEN, cases.CASES)
