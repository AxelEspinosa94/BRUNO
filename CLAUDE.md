# CLAUDE.md — BRUNO

BRUNO (formerly NA-Engine) is a numerical analysis engine with a Dash UI, written in
Python 3.12. Users enter functions as text (`x` for 1D, `x0, x1, ..., xn` for ND),
tables (DataTable) or uploaded files (txt/csv).

Talk to the user in **Spanish**. Code, comments, docstrings, logs and commit messages
go in **English** (the codebase still mixes both; don't add new Spanish in code).

## Architecture

Every calculation flows through the same layers:

```
UI input → Constructor → Validator → Executor → Renderer → UIContract → UI output
```

- **`core/base_method.py` — `NumericalMethod`**: orchestrates the layers. It loads each
  layer's class dynamically from `core/method_catalog.json` (module → constructor,
  validator, executor).
- **Constructor** (`core/<module>/`): turns raw input into numpy structures and rejects
  first-level incoherences: nulls, unknown variables (`free_symbols`), `[b, a]` with
  `b > a`, unsupported `calculation_mode`. Raises `ConstructionError`.
- **Validator** (`strategies/validators/<module>/`): method-level math rules (e.g.
  Simpson 1/3 needs even `n`). Raises `ValidationError`; non-blocking issues go to
  `self.warnings`.
- **Executor** (`strategies/executors/<module>/`): the actual algorithm. Returns a result
  dict (`value`, `vector`, `table`, `x`/`y`, `warnings`, ...). Raises `ExecutionError`.
- **Renderer** (`core/renderer.py`) and **UIContract** (`core/contract.py`): map the
  result dict to Dash/Plotly components. Warnings are shown above the result or error.

### Catalog-based modules (the target pattern)

Done: `integration`, `ode_ivp`, `ode_bvp`. Still legacy (Stage 5.5 migrates them, in this
order): interpolation, linear algebra, numerical derivative, non-linear equations.

Each catalog module has one JSON catalog per layer, for example:

```
core/ode_ivp/ode_ivp_constructor_catalog.json
strategies/validators/ode_ivp/ode_ivp_validation_catalog.json   + rules/
strategies/executors/ode_ivp/ode_ivp_executors_catalog.json      + methods/
app/layout/ode_ivp/ode_ivp_layout_catalog.json                   + components/
```

- `SUPPORTED_METHODS` in each catalog gates releases per layer: a method is usable only
  when every layer lists it. Integration tests check the lists agree.
- Validator rules have the signature `rule(problem, params)`; parameters live in the
  catalog, not in code.
- Adding a method should not require editing existing executors: add it to the catalogs
  and to `methods/`.
- Legacy modules use hyphenated file names (`Non-linear-executors.py`,
  `linear-algebra-executors.py`); refactors move them to snake_case packages.

### Module conventions

- ODE BVP notation: derivatives by order, without quotes — `y1 = y'`, `y2 = y''`.
  Equations are `y'' = f(x, y, y1)`. Dirichlet boundary:
  `{"type": "dirichlet", "alpha": ..., "beta": ...}`.
- `ode_bvp` reuses the RK4 solver from `ode_ivp` (`rk_solve`).
- Theory docs: `docs/theory/<module>/theory_<method>.md`, rendered by the Docs module
  with MathJax. The `value` in the docs method list must match the file name.

## Commands

```bash
source .venv/bin/activate
python run.py                      # Dash app on http://127.0.0.1:8050/

pytest -q tests/unit
pytest -q tests/integration
pytest -q tests/regression
pytest -q tests/performance
pytest -q tests/stress

make format         # black + isort on core strategies app tests
make check-format   # what CI runs
make lint           # flake8 (max line length 88)
```

- Run `make check-format` and `make lint` before proposing a commit.
- Performance tests compare timings: use warm-up + median of several runs and an
  absolute tolerance, never a single sample.
- `@pytest.mark.pending` marks tests for work in progress.

## Git workflow

- Branches: `feature/*`, `fix/*`, `bug/*` → `dev` → `qa` → `main`.
- **Squash** for feature/fix/bug → `dev`. **Merge commit** for `dev → qa`, `qa → main`
  and back-merges (`main → qa → dev`). Squashing a promotion breaks shared history.
- `dev`, `qa`, `main` are protected by rulesets (`.github/rulesets/`): PR required,
  `ci-result` check required, no force push.
- Never push to `dev`, `qa` or `main` directly. Don't commit or push unless the user asks.
- Tags: `release_tag.yaml` creates them when a PR merges into `main`
  (`release:minor` → minor, `release:none` → no tag, no label → patch).
- CI tier depends on the PR target branch (`tests.yml`): dev → DEV tests, qa → QA
  (3 OS), main → full suite (3 OS).

## Editing rules

- Many files use **CRLF** line endings. Preserve each file's existing line endings;
  don't convert them. Shell scripts are LF (`.gitattributes`).
- Keep changes inside the layer they belong to; don't put validation in executors or
  rendering in executors.
- When removing a module, also clean `method_catalog.json`, `layout_catalog.json`,
  tooltips, navigation callbacks, docs and tests (`git grep` for leftovers).
- Update `CHANGELOG.md` (Unreleased entry) with user-visible changes.

## Roadmap

Tickets live in GitHub Issues (milestones per stage). Current: Stage 5.5 (finish the
catalog refactor), then Stage 6 (English code, parsing, export/reports, persistence,
logging, CLI), Stage 7 (new methods), Stage 8 (distribution). Ticket scripts:
`scripts/tickets/`.