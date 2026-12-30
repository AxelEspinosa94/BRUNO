"""Generate the golden regression baseline of a legacy module (ticket #81).

Usage:
    python scripts/regression/generate_golden.py <module> [<module> ...]
    python scripts/regression/generate_golden.py all

Runs every case of tests/regression/cases/<module>.py through
NumericalMethod("<module>", input) (constructor -> validate_input -> execute),
using the adapter and output extractor of tests/regression/test_regression_<module>.py,
and writes tests/regression/golden/<module>.json.

The golden file freezes the CURRENT behaviour. Regenerate it only to add or
change cases, never to make a failing regression test pass: see
tests/regression/README.md.
"""

from __future__ import annotations

import argparse
import importlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tests.regression._golden import (  # noqa: E402
    PHASE_LEGACY,
    golden_path,
    load_golden,
    run_case,
    to_jsonable,
)

MODULES = ("interpolation", "linear_algebra", "numerical_derivative", "nonlinear")

# Paths whose changes affect what the legacy modules return.
CODE_PATHS = ("core", "strategies")


def git_commit() -> str:
    """HEAD commit, with a "+dirty" suffix if core/ or strategies/ have changes."""
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    status = subprocess.run(
        ["git", "status", "--porcelain", "--", *CODE_PATHS],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    return f"{commit}+dirty" if status else commit


def build_case(module, spec, rtol, atol, commit, adapt_input, extract_output):
    """Run one case spec and return its golden entry. Raises on a wrong intent."""
    result = run_case(module, spec["input"], adapt_input, extract_output)
    case_id = spec["id"]
    expected_error = spec.get("expect_error")

    if "error" in result:
        actual_type = result["error"]["type"]
        if expected_error is None:
            raise SystemExit(
                f"[{module}/{case_id}] legacy raised {actual_type} at "
                f"{result['error']['stage']}; add expect_error if that is intended"
            )
        if actual_type != expected_error:
            raise SystemExit(
                f"[{module}/{case_id}] expected {expected_error}, legacy raised "
                f"{actual_type} at {result['error']['stage']}"
            )
    elif expected_error is not None:
        raise SystemExit(
            f"[{module}/{case_id}] expected {expected_error}, legacy returned a result"
        )

    entry = {
        "id": case_id,
        "method": spec["method"],
        "input": to_jsonable(spec["input"]),
        **result,
        "rtol": spec.get("rtol", rtol),
        "atol": spec.get("atol", atol),
        "commit": commit,
    }

    if "legacy_bug" in spec:
        corrected = spec.get("corrected_output")
        if "output" not in result or not corrected:
            raise SystemExit(
                f"[{module}/{case_id}] legacy_bug needs a successful legacy output "
                f"and a non-empty corrected_output"
            )
        unknown = sorted(set(corrected) - set(result["output"]))
        if unknown:
            raise SystemExit(
                f"[{module}/{case_id}] corrected_output fields not in the output: "
                f"{unknown}"
            )
        ignore = spec.get("ignore", [])
        unknown = sorted(set(ignore) - set(result["output"]))
        if unknown:
            raise SystemExit(
                f"[{module}/{case_id}] ignore fields not in the output: {unknown}"
            )
        overlap = sorted(set(ignore) & set(corrected))
        if overlap:
            raise SystemExit(
                f"[{module}/{case_id}] fields both corrected and ignored: {overlap}"
            )
        entry["legacy_bug"] = spec["legacy_bug"]
        entry["corrected_output"] = to_jsonable(corrected)
        if ignore:
            entry["ignore"] = list(ignore)
    elif "corrected_output" in spec or "ignore" in spec:
        raise SystemExit(
            f"[{module}/{case_id}] corrected_output and ignore are only allowed "
            f"together with legacy_bug"
        )

    return entry


def generate(module: str, commit: str) -> Path:
    cases = importlib.import_module(f"tests.regression.cases.{module}")
    test_module = importlib.import_module(f"tests.regression.test_regression_{module}")

    ids = [spec["id"] for spec in cases.CASES]
    duplicates = sorted({cid for cid in ids if ids.count(cid) > 1})
    if duplicates:
        raise SystemExit(f"[{module}] duplicate case ids: {duplicates}")

    existing = load_golden(module)
    if existing["phase"] != PHASE_LEGACY:
        raise SystemExit(
            f"[{module}] golden file is in phase '{existing['phase']}': it is "
            f"frozen and cannot be regenerated from the refactored code"
        )

    golden = {
        "module": module,
        "phase": PHASE_LEGACY,
        "generated_by": "scripts/regression/generate_golden.py",
        "commit": commit,
        "cases": [
            build_case(
                module,
                spec,
                cases.DEFAULT_RTOL,
                cases.DEFAULT_ATOL,
                commit,
                test_module.adapt_input,
                test_module.extract_output,
            )
            for spec in cases.CASES
        ],
    }

    path = golden_path(module)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(golden, handle, indent=2, ensure_ascii=False, allow_nan=False)
        handle.write("\n")
    return path


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "modules",
        nargs="+",
        choices=(*MODULES, "all"),
        help="legacy module(s) to generate, or 'all'",
    )
    args = parser.parse_args(argv)
    modules = MODULES if "all" in args.modules else args.modules

    commit = git_commit()
    if commit.endswith("+dirty"):
        print(
            "warning: core/ or strategies/ have uncommitted changes; the golden "
            "file will not match any commit",
            file=sys.stderr,
        )

    for module in modules:
        path = generate(module, commit)
        golden = json.loads(path.read_text(encoding="utf-8"))
        errors = sum("error" in case for case in golden["cases"])
        bugs = sum("legacy_bug" in case for case in golden["cases"])
        print(
            f"{module}: {len(golden['cases'])} cases ({errors} expected errors, "
            f"{bugs} legacy bugs) -> {path.relative_to(ROOT)}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
