# Regression tests

Two kinds of regression tests live here:

- `test_regression_integration.py`: integration methods against known exact values.
- `test_regression_<module>.py` for `interpolation`, `linear_algebra`,
  `numerical_derivative` and `nonlinear`: a **golden baseline** that freezes what the
  legacy modules return today (ticket #81), so each Stage 5.5 refactor to the catalog
  pattern can prove it produces the same results.

## Golden baseline layout

```
scripts/regression/generate_golden.py     writes the golden files
tests/regression/cases/<module>.py        the cases (input + intent)
tests/regression/golden/<module>.json     the frozen legacy results
tests/regression/test_regression_<module>.py
                                          adapter + test: runs each golden case
                                          through NumericalMethod and compares
tests/regression/_golden.py               shared runner, serialization, checks
tests/regression/_compare.py              tolerance-aware comparison
```

Every case runs through `NumericalMethod("<module>", adapt_input(input))`, then
`validate_input()`, then `execute()`, and `extract_output(result)` keeps the numeric
fields: `value`, vectors/solutions, matrices, iteration counts and tables (stored as
`{column: [values]}`). Plot samples (`x`/`y` curves) and text (`expression`) are left
out on purpose: a refactor may change them without changing any result.

### Golden file format

```json
{
  "module": "linear_algebra",
  "phase": "legacy",
  "generated_by": "scripts/regression/generate_golden.py",
  "commit": "<commit>",
  "cases": [ ... ]
}
```

`phase` is `"legacy"` or `"refactored"` (see the policy below). The generator always
writes `"legacy"`; only the module's refactor PR changes it, by hand.

### Golden case format

| Key | Meaning |
| --- | --- |
| `id` | Unique, descriptive case name (used as the pytest id). |
| `method` | `calculation_mode` of the case. |
| `input` | JSON input in the legacy format (tables as `{column: [values]}`). |
| `output` | Frozen numeric output, **or** |
| `error` | `{"stage": "construction" \| "validation" \| "execution", "type": ...}` when the legacy rejects the input. Only `type` is compared; `stage` is informative. |
| `rtol`, `atol` | Tolerances for `numpy.isclose`: `\|actual - expected\| <= atol + rtol * \|expected\|`. |
| `commit` | Commit the case was generated from (`+dirty` if `core/` or `strategies/` had uncommitted changes). |
| `legacy_bug`, `corrected_output`, `ignore` | See the policy below. |

Non-finite numbers are stored as the strings `"nan"`, `"inf"` and `"-inf"`; NaN
compares equal to NaN.

## Policy: a difference is a regression

A difference between the current code and the golden output is a **regression**
unless the case documents it as a **legacy bug**:

```python
legacy_bug="Bisection does not detect a root at an endpoint ...",  # description or issue
corrected_output={"value": 2.0},                # correct values of the affected fields
ignore=["iterations", "vector", "table"],       # fields that may legitimately differ
```

`corrected_output` and `ignore` are only allowed together with `legacy_bug`.

### The corrected expectation

Once the bug is fixed, the output must match the **corrected expectation**, built
field by field from the legacy output:

- a field listed in `corrected_output` must have its corrected value;
- a field listed in `ignore` is not compared;
- **every other field must keep its legacy value.** Nothing is skipped implicitly:
  if fixing the bug changes a field that is neither corrected nor ignored, the test
  fails.

Use `ignore` only for fields whose correct value cannot be stated in advance, such as
the iterates of a fixed bisection. A field cannot be both corrected and ignored. In
the current baseline the LU and Hermite bugs need no `ignore` (`L`, `U`, `P` and the
node table do not depend on the bug); the bisection endpoint bug ignores
`iterations`, `vector` and `table`.

### Phases

What a `legacy_bug` case accepts depends on the golden file's `phase`:

| `phase` | A `legacy_bug` case passes if the output matches |
| --- | --- |
| `"legacy"` | the legacy output (bug still present) **or** the corrected expectation (bug fixed) |
| `"refactored"` | the corrected expectation **only** |

Cases without `legacy_bug` must match the legacy output in both phases.

The module's refactor PR sets `"phase": "refactored"` in its golden file, so every
documented legacy bug of that module must be fixed before the refactor merges. It
also adds the fixed bugs to **"Fixed relative to legacy"** in the Unreleased section
of `CHANGELOG.md`. A bug can also be fixed earlier, in the legacy code: phase
`"legacy"` already accepts the corrected expectation.

Rules:

- Never regenerate a golden file to make a failing test pass. Fix the code, or, if
  the legacy result is wrong, document it with `legacy_bug` + `corrected_output`.
- A deliberate behaviour change that is not a bug fix (for example, a check moved
  from the executor to the constructor, which changes the error type) needs the
  golden case updated in the same PR, with the reason in the PR description.
- Regenerate only from legacy code (before the module's refactor) to add or change
  cases. A golden file in phase `"refactored"` is frozen: the generator refuses to
  overwrite it.
- The golden file must match the case list: `test_golden_in_sync_with_cases` fails
  if cases were added, removed or edited (including `legacy_bug`,
  `corrected_output` and `ignore`) without regenerating.

## Workflow

Add or change cases in `tests/regression/cases/<module>.py`, then:

```bash
python scripts/regression/generate_golden.py <module>     # or: all
pytest -q tests/regression
```

A case that the legacy should reject declares `expect_error="<ExceptionType>"`; the
generator stops if the legacy rejects a case without it, or raises a different type,
so a typo in a case cannot be frozen as an "expected error".

When a refactor changes the input or output format of a module, edit only
`adapt_input` / `extract_output` in its `test_regression_<module>.py`; the golden
inputs and outputs stay as they are.

## Tolerances

Defaults are `rtol=1e-9`, `atol=1e-12`. Ill-conditioned cases (Hilbert matrices, the
Runge function) use looser tolerances, because LAPACK builds and libm differ across
platforms in the last digits and the condition number amplifies that. Cases with a
tiny step `h` use polynomials, which only involve IEEE arithmetic and give the same
result everywhere.
