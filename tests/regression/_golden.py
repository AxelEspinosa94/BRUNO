"""Shared machinery for the golden regression baseline of the legacy modules.

Used by ``scripts/regression/generate_golden.py`` (to write the golden files)
and by ``tests/regression/test_regression_<module>.py`` (to check the current
code against them), so both run every case in exactly the same way:

    adapt_input(case["input"]) -> NumericalMethod(module, ...)
        -> validate_input() -> execute() -> extract_output(result)

See ``tests/regression/README.md`` for the file format and the legacy-bug policy.
"""

from __future__ import annotations

import copy
import json
import logging
import math
import warnings
from pathlib import Path
from typing import Any, Callable

import numpy as np
import pandas as pd

from core.base_method import NumericalMethod
from tests.regression._compare import assert_close

GOLDEN_DIR = Path(__file__).resolve().parent / "golden"

# Golden file phases. "legacy": the module still runs the legacy code, so a
# documented legacy bug may still be present. "refactored": set by the module's
# refactor PR; every legacy bug must be fixed.
PHASE_LEGACY = "legacy"
PHASE_REFACTORED = "refactored"
PHASES = (PHASE_LEGACY, PHASE_REFACTORED)

InputAdapter = Callable[[dict], dict]
OutputExtractor = Callable[[dict], dict]


# ----------------------------------------------------------------------
# Serialization
# ----------------------------------------------------------------------


def to_jsonable(value: Any) -> Any:
    """Convert numpy/pandas values into plain JSON types.

    DataFrames become ``{column: [values]}``; arrays become nested lists;
    non-finite floats become "nan"/"inf"/"-inf" strings.
    """
    if isinstance(value, pd.DataFrame):
        return {str(col): to_jsonable(value[col].tolist()) for col in value.columns}
    if isinstance(value, (pd.Series, np.ndarray)):
        return to_jsonable(value.tolist())
    if isinstance(value, dict):
        return {str(key): to_jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_jsonable(item) for item in value]
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    if isinstance(value, (int, np.integer)):
        return int(value)
    if isinstance(value, (float, np.floating)):
        number = float(value)
        if math.isnan(number):
            return "nan"
        if math.isinf(number):
            return "inf" if number > 0 else "-inf"
        return number
    return value


# ----------------------------------------------------------------------
# Running a case
# ----------------------------------------------------------------------


def run_case(
    module: str,
    case_input: dict,
    adapt_input: InputAdapter,
    extract_output: OutputExtractor,
) -> dict:
    """Run one case and return ``{"output": ...}`` or ``{"error": {...}}``.

    Errors record the layer that rejected the input (``stage``) and the
    exception class name (``type``). Execution errors come back normalized by
    ``NumericalMethod.execute``, so their type is the normalized ``error_type``.
    """
    input_data = adapt_input(copy.deepcopy(case_input))

    # The legacy modules log every step and emit numpy RuntimeWarnings on
    # purpose (e.g. log of a negative number); keep the test output readable.
    previous_disable = logging.root.manager.disable
    logging.disable(logging.CRITICAL)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            return _run(module, input_data, extract_output)
    finally:
        logging.disable(previous_disable)


def _run(module, input_data, extract_output):
    try:
        method = NumericalMethod(module, input_data)
    except Exception as exc:
        return _error("construction", type(exc).__name__)

    try:
        method.validate_input()
    except Exception as exc:
        return _error("validation", type(exc).__name__)

    outcome = method.execute()
    if outcome.get("status") != "success":
        return _error("execution", outcome.get("error_type", "UnknownError"))

    return {"output": to_jsonable(extract_output(outcome["result"]))}


def _error(stage: str, error_type: str) -> dict:
    return {"error": {"stage": stage, "type": error_type}}


# ----------------------------------------------------------------------
# Golden files
# ----------------------------------------------------------------------


def golden_path(module: str) -> Path:
    return GOLDEN_DIR / f"{module}.json"


def load_golden(module: str) -> dict:
    """Load a golden file.

    A missing file yields no cases (so the generator can import the test module
    that defines the adapters); ``assert_golden_in_sync`` then fails loudly.
    """
    path = golden_path(module)
    if not path.exists():
        return {
            "module": module,
            "phase": PHASE_LEGACY,
            "cases": [],
            "missing": True,
        }
    with path.open(encoding="utf-8") as handle:
        golden = json.load(handle)
    if golden.get("phase") not in PHASES:
        raise ValueError(
            f"{path}: 'phase' must be one of {PHASES}, got {golden.get('phase')!r}"
        )
    return golden


def corrected_expectation(case: dict) -> dict:
    """Expected output once the legacy bug is fixed.

    Every field of the legacy output is compared: fields listed in
    ``corrected_output`` take their corrected value, fields listed in ``ignore``
    are skipped, and all the others must keep their legacy value.
    """
    ignore = set(case.get("ignore", []))
    corrected = case["corrected_output"]
    return {
        key: corrected.get(key, value)
        for key, value in case["output"].items()
        if key not in ignore
    }


def check_case(
    module: str,
    case: dict,
    adapt_input: InputAdapter,
    extract_output: OutputExtractor,
    phase: str,
) -> None:
    """Assert that the current code reproduces one golden case.

    ``phase`` is the golden file's phase; it decides what a ``legacy_bug`` case
    accepts (see tests/regression/README.md).
    """
    if phase not in PHASES:
        raise ValueError(f"phase must be one of {PHASES}, got {phase!r}")
    case_id = case["id"]
    actual = run_case(module, case["input"], adapt_input, extract_output)

    if "error" in case:
        expected = case["error"]
        if "error" not in actual:
            raise AssertionError(
                f"[{case_id}] legacy raised {expected['type']} at "
                f"{expected['stage']}, the current code returned a result"
            )
        assert actual["error"]["type"] == expected["type"], (
            f"[{case_id}] expected {expected['type']} (legacy, at "
            f"{expected['stage']}), got {actual['error']['type']} at "
            f"{actual['error']['stage']}"
        )
        return

    if "error" in actual:
        raise AssertionError(
            f"[{case_id}] legacy returned a result, the current code raised "
            f"{actual['error']['type']} at {actual['error']['stage']}"
        )

    rtol, atol = case["rtol"], case["atol"]
    output = actual["output"]

    if "legacy_bug" not in case:
        assert_close(output, case["output"], rtol, atol, path=f"[{case_id}] output")
        return

    # Documented legacy bug. The output must match the corrected expectation;
    # while the module is still legacy, the unchanged legacy output is accepted
    # too. Anything else is a regression.
    ignore = set(case.get("ignore", []))
    fixed = {key: value for key, value in output.items() if key not in ignore}
    expected_fixed = corrected_expectation(case)
    bug = f"legacy bug: {case['legacy_bug']}"

    if phase == PHASE_REFACTORED:
        try:
            assert_close(fixed, expected_fixed, rtol, atol, path="output")
        except AssertionError as fixed_diff:
            raise AssertionError(
                f"[{case_id}] phase 'refactored' requires the corrected output "
                f"({bug})\n{fixed_diff}"
            ) from None
        return

    try:
        assert_close(output, case["output"], rtol, atol, path="output")
        return
    except AssertionError as legacy_diff:
        try:
            assert_close(fixed, expected_fixed, rtol, atol, path="output")
        except AssertionError as fixed_diff:
            raise AssertionError(
                f"[{case_id}] matches neither the legacy output nor the "
                f"corrected output ({bug})\n"
                f"vs legacy: {legacy_diff}\nvs corrected: {fixed_diff}"
            ) from None


def assert_golden_in_sync(golden: dict, cases: list[dict]) -> None:
    """The golden file must have been generated from the current case list."""
    assert not golden.get("missing"), (
        f"golden file {golden_path(golden['module'])} not found; run "
        f"scripts/regression/generate_golden.py {golden['module']}"
    )
    golden_cases = {case["id"]: case for case in golden["cases"]}
    case_ids = [case["id"] for case in cases]

    assert len(case_ids) == len(set(case_ids)), "duplicate case ids in case list"
    missing = [cid for cid in case_ids if cid not in golden_cases]
    stale = [cid for cid in golden_cases if cid not in case_ids]
    assert not missing and not stale, (
        f"golden file out of date (not generated: {missing}, removed cases: "
        f"{stale}); run scripts/regression/generate_golden.py "
        f"{golden['module']}"
    )

    for case in cases:
        stored = golden_cases[case["id"]]
        for key in ("method", "input", "legacy_bug", "corrected_output", "ignore"):
            assert to_jsonable(case.get(key)) == stored.get(key), (
                f"[{case['id']}] '{key}' differs between the case list and the "
                f"golden file; regenerate it"
            )
