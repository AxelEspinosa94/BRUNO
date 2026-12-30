"""Tolerance-aware comparison of golden regression outputs.

Outputs are JSON-like structures (dicts of scalars, vectors, matrices and tables
stored as ``{column: [values]}``). ``assert_close`` walks both structures and
raises ``AssertionError`` with the path of the first mismatch and the worst
offending entries, so a failing regression test says exactly what changed.

Non-finite floats are stored in golden files as the strings ``"nan"``, ``"inf"``
and ``"-inf"``; ``decode_special`` turns them back into floats before comparing.
NaN compares equal to NaN.
"""

from __future__ import annotations

import math
from numbers import Number
from typing import Any

import numpy as np

SPECIAL_FLOATS = {"nan": math.nan, "inf": math.inf, "-inf": -math.inf}

# How many mismatching entries to list in a failure message.
MAX_REPORTED = 5


def decode_special(value: Any) -> Any:
    """Recursively replace "nan"/"inf"/"-inf" strings with floats."""
    if isinstance(value, str) and value in SPECIAL_FLOATS:
        return SPECIAL_FLOATS[value]
    if isinstance(value, dict):
        return {key: decode_special(item) for key, item in value.items()}
    if isinstance(value, list):
        return [decode_special(item) for item in value]
    return value


def assert_close(
    actual: Any, expected: Any, rtol: float, atol: float, path: str = "output"
) -> None:
    """Assert that ``actual`` matches ``expected`` within ``rtol``/``atol``.

    Numbers use ``numpy.isclose`` semantics: ``|a - e| <= atol + rtol * |e|``.
    """
    actual = decode_special(actual)
    expected = decode_special(expected)

    if isinstance(expected, dict):
        _compare_dicts(actual, expected, rtol, atol, path)
    elif isinstance(expected, list):
        _compare_arrays(actual, expected, rtol, atol, path)
    elif expected is None:
        if actual is not None:
            raise AssertionError(f"{path}: expected None, got {actual!r}")
    elif isinstance(expected, bool) or not isinstance(expected, Number):
        if actual != expected:
            raise AssertionError(f"{path}: expected {expected!r}, got {actual!r}")
    else:
        _compare_scalars(actual, expected, rtol, atol, path)


def _compare_dicts(actual, expected, rtol, atol, path):
    if not isinstance(actual, dict):
        raise AssertionError(f"{path}: expected a mapping, got {type(actual).__name__}")
    missing = sorted(set(expected) - set(actual))
    extra = sorted(set(actual) - set(expected))
    if missing or extra:
        raise AssertionError(
            f"{path}: keys differ (missing: {missing or 'none'}, "
            f"unexpected: {extra or 'none'})"
        )
    for key in expected:
        assert_close(actual[key], expected[key], rtol, atol, f"{path}.{key}")


def _compare_scalars(actual, expected, rtol, atol, path):
    if isinstance(actual, bool) or not isinstance(actual, Number):
        raise AssertionError(f"{path}: expected a number, got {actual!r}")
    if not np.isclose(actual, expected, rtol=rtol, atol=atol, equal_nan=True):
        diff = abs(actual - expected)
        raise AssertionError(
            f"{path}: expected {expected!r}, got {actual!r} "
            f"(abs diff {diff:.3e}, rtol={rtol:g}, atol={atol:g})"
        )


def _compare_arrays(actual, expected, rtol, atol, path):
    if not isinstance(actual, list):
        raise AssertionError(
            f"{path}: expected a vector/matrix, got {type(actual).__name__}"
        )
    try:
        act = np.asarray(actual, dtype=float)
        exp = np.asarray(expected, dtype=float)
    except (TypeError, ValueError) as exc:
        raise AssertionError(f"{path}: values are not numeric arrays ({exc})")

    if act.shape != exp.shape:
        raise AssertionError(
            f"{path}: shape differs, expected {exp.shape}, got {act.shape}"
        )

    close = np.isclose(act, exp, rtol=rtol, atol=atol, equal_nan=True)
    if close.all():
        return

    bad = np.argwhere(~close)
    with np.errstate(invalid="ignore", divide="ignore"):
        abs_diff = np.abs(act - exp)
        rel_diff = abs_diff / np.abs(exp)
    lines = [
        f"{path}: {len(bad)} of {exp.size} entries differ "
        f"(rtol={rtol:g}, atol={atol:g}); "
        f"max abs diff {np.nanmax(np.where(close, 0, abs_diff)):.3e}, "
        f"max rel diff {np.nanmax(np.where(close, 0, rel_diff)):.3e}"
    ]
    for index in bad[:MAX_REPORTED]:
        idx = tuple(int(i) for i in index)
        lines.append(
            f"  [{', '.join(map(str, idx))}] expected {exp[idx]!r}, got {act[idx]!r}"
        )
    if len(bad) > MAX_REPORTED:
        lines.append(f"  ... and {len(bad) - MAX_REPORTED} more")
    raise AssertionError("\n".join(lines))
