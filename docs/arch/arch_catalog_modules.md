# Catalog-based Modules — Architecture & Migration Guide

- [1. Purpose](#1-purpose)
- [2. The pattern in one picture](#2-the-pattern-in-one-picture)
- [3. Folder structure](#3-folder-structure)
- [4. Layer by layer](#4-layer-by-layer)
  - [4.1 Registration — `core/method_catalog.json`](#41-registration--coremethod_catalogjson)
  - [4.2 Constructor](#42-constructor)
  - [4.3 Validator](#43-validator)
  - [4.4 Executor](#44-executor)
  - [4.5 Payload (result dict)](#45-payload-result-dict)
  - [4.6 UI — LayoutEngine](#46-ui--layoutengine)
- [5. `SUPPORTED_METHODS` as release gating](#5-supported_methods-as-release-gating)
- [6. Dynamic loading helpers](#6-dynamic-loading-helpers)
- [7. Warnings channel](#7-warnings-channel)
- [8. Naming conventions](#8-naming-conventions)
- [9. Adding a method to an existing catalog module](#9-adding-a-method-to-an-existing-catalog-module)
- [10. Migration checklist (legacy → catalog)](#10-migration-checklist-legacy--catalog)
- [11. Reference implementations](#11-reference-implementations)

---

## 1. Purpose

Integration, ODE IVP and ODE BVP follow a catalog-based architecture: what each layer
supports, which rules apply and which function runs a method are declared in JSON, not
hardcoded in `if/elif` dispatchers.

This document is the single description of that pattern. It is the template for the
Stage 5.5 refactors (Interpolation, Linear Algebra, Numerical Derivative, Non-Linear
Equations) and for every new module.

Goals of the pattern:

- **Isolation** — a broken method or rule cannot break other methods or modules.
- **Release per layer** — a method can exist in code but stay hidden until every layer
  supports it.
- **Open for extension** — adding a method means adding catalog entries and a function,
  not editing dispatchers.

---

## 2. The pattern in one picture

```
                 core/method_catalog.json
                 (module → 3 class paths)
                           │
                           ▼
UI ─► NumericalMethod ─► Constructor ─► Validator ─► Executor ─► Renderer ─► UIContract ─► UI
            │                │              │             │
            │          <module>_         <module>_     <module>_
            │          constructor_      validation_   executors_
            │          catalog.json      catalog.json  catalog.json
            │                                │             │
            │                         rules/*.py      methods/*.py
            │
     outcome = {"status", "result", "warnings"?}
```

Each layer reads **its own** catalog. Layers never read each other's catalogs.

---

## 3. Folder structure

Example for a module named `<module>` (taken from `ode_ivp`):

```
core/<module>/
    __init__.py
    <module>.py                         # Constructor class
    <module>_constructor_catalog.json   # SUPPORTED_METHODS (+ constructor data if needed)
    utils/                              # parsing / normalization helpers

strategies/validators/<module>/
    __init__.py
    <module>_validators.py              # Validator class (generic loop)
    <module>_validation_catalog.json    # SUPPORTED_METHODS, common_rules, per-method params/rules
    rules/
        __init__.py
        common_rules.py                 # rules applied to every method
        <family>.py                     # rules for a family of methods

strategies/executors/<module>/
    __init__.py
    <module>_executors.py               # Executor class (generic dispatcher)
    <module>_executors_catalog.json     # SUPPORTED_METHODS, per-method executor/params/expression
    payload.py                          # builds the unified result dict
    methods/
        __init__.py
        <family>.py                     # one function per family, parameterized by params

app/layout/<module>/
    __init__.py
    <module>_layout.py                  # LayoutEngine(base, module).build()
    <module>_layout_catalog.json        # supported_methods, component_map, options, structure
    components/                         # Dash components referenced by component_map

app/callbacks/<module>/
    __init__.py
    <module>_callbacks.py               # register_<module>_callbacks(app)

app/tooltips/<module>.py                # TOOLTIPS dict, merged in app/tooltips/__init__.py
docs/theory/<module>/theory_<method>.md # one file per method + a general page
```

---

## 4. Layer by layer

### 4.1 Registration — `core/method_catalog.json`

`NumericalMethod` loads the three classes of a module by dotted path:

```json
"ode_ivp": {
  "classConstructor": "core.ode_ivp.ode_ivp.IVP",
  "classInputValidator": "strategies.validators.ode_ivp.ode_ivp_validators.IVPValidator",
  "classExecutor": "strategies.executors.ode_ivp.ode_ivp_executors.IVPExecutor"
}
```

The module is also registered in the UI:

| File | Entry |
|---|---|
| `app/layout/layout_catalog.json` | `"<module>": "app.layout.<module>.<module>_layout.<module>_section"` |
| `app/app.py` | `register_<module>_callbacks(app)` |
| `app/tooltips/__init__.py` | `from .<module> import TOOLTIPS as ...` |
| `app/layout/base_layout.py`, `home_layout.py`, `navigation_callbacks.py` | tab, home card, section and navigation index |
| `app/callbacks/docs/components/methods.py`, `app/layout/docs/docs_layout_catalog.json` | Docs module entries |

### 4.2 Constructor

Responsibility: **structure**, not math. Parse the input, convert it to numpy, normalize
equivalent forms, reject first-level incoherences. Raises `ConstructionError`.

```python
class IVP:
    def __init__(self, input_data):
        base = os.path.dirname(__file__)
        self.catalog = load_catalog(os.path.join(base, "ode_ivp_constructor_catalog.json"))

        self.calculation_mode = input_data.get("calculation_mode")
        supported = self.catalog.get("SUPPORTED_METHODS", [])
        if self.calculation_mode not in supported:
            raise ConstructionError(f"Not supported method for IVP: ...")
        # parse function(s), bounds, initial condition, step ...
```

Typical checks: required keys present, no nulls, variables used by the function are the
declared ones (`free_symbols`), `bounds` as `[a, b]` with `a < b`, step given as `n` or
`h` and normalized to both (`self.N`, `self.h`, `self.x`).

**Normalize early.** The constructor stores one canonical form (e.g. `step` →
`N`, `h`, mesh `x`) so the validator and executor never handle variants.

### 4.3 Validator

Responsibility: **method-level math rules**. The class is a generic loop; the rules and
their data live in the catalog.

```json
{
  "SUPPORTED_METHODS": ["euler", "...", "adams_moulton_2"],
  "common_rules": [
    "strategies.validators.ode_ivp.rules.common_rules.validate_step_mode",
    "strategies.validators.ode_ivp.rules.common_rules.validate_system_support"
  ],
  "adams_bashforth_3": {
    "params": { "step_modes": ["fixed"], "systems": false, "min_steps": 3 },
    "rules": ["strategies.validators.ode_ivp.rules.multistep.validate_min_steps"]
  }
}
```

Validator loop (same shape in every module):

```python
entry = self.catalog.get(calculation_mode)          # CatalogLoadError if missing
params = entry.get("params", {})
rules = common_rules + entry.get("rules", [])
for rule_path in rules:
    messages = load_rule(rule_path)(problem, params)  # raise or return warnings
    if messages:
        self.warnings.extend(messages)
```

Rule contract:

- Signature `rule(subject, params)`. `subject` is the input dict (`ode_ivp`) or the
  constructor instance (`ode_bvp`, preferred: it reuses the constructor's parsing).
  **New modules use the constructor instance.**
- Raise `ValidationError` when the computation would fail or be meaningless.
- Return a list of strings for non-blocking warnings (see §7); return `None` or `[]`
  otherwise.
- Data that differs per method (`min_steps`, allowed step modes, nodes to check) goes in
  `params`, never as constants inside the rule. Releasing a feature becomes a catalog
  change (e.g. `"systems": true`).

### 4.4 Executor

Responsibility: **the algorithm**. The class only dispatches through the catalog.

```json
"rk4": {
  "executor": "strategies.executors.ode_ivp.methods.explicit_rk.run_explicit_rk",
  "params": { "tableau": "rk4" },
  "expression": "$w_{i+1} = w_i + \\frac{h}{6}(k_1 + 2k_2 + 2k_3 + k_4)$"
}
```

```python
execute = load_rule(entry["executor"])
result = execute(instance, entry.get("params", {}))
return build_payload(instance, result, entry.get("expression"))
```

- One function serves a whole **family** of methods, parameterized by `params`
  (all explicit Runge–Kutta methods share `run_explicit_rk` with different tableaus).
- Method functions return raw numbers (`{"W": ndarray, "extras": {...}}`); the
  presentation shape is built once in `payload.py`.
- Numerical failures (no convergence, singular system, divergence) raise
  `ExecutionError` with a clear message. `NumericalMethod.execute` normalizes them.

### 4.5 Payload (result dict)

`payload.py` builds the dict the Renderer/UIContract understands. Keys used today:

| Key | Meaning |
|---|---|
| `calculation_mode` | method id |
| `value` | scalar result (rendered with `\boxed{}`) |
| `solution` / `vector` | vector result |
| `expression`, `expression_format` | formula shown above the result (`latex`) |
| `table` | `pandas.DataFrame` (iterations, mesh values) |
| `x`, `y`, `components`, `plot_type` | data for the plot (`curve`, `multi_curve`) |
| `warnings` | optional list of strings (see §7) |

Keep keys consistent across modules; new keys must be supported by the Renderer
(ticket "Renderer & UIContract Generalization").

### 4.6 UI — LayoutEngine

`<module>_layout.py` is three lines:

```python
lE = LayoutEngine(base=os.path.dirname(__file__), module="ode_ivp")
ode_ivp_section = lE.build()
```

`LayoutEngine` reads `<module>_layout_catalog.json`:

| Key | Role |
|---|---|
| `custom_module` | prefix for component ids (`ivp-result-area`, `ivp-container`) |
| `supported_methods` | release gating for the UI (see §5) |
| `component_map` | section → dotted path of the component factory (`load_component`) |
| `component_params` | section → kwargs, resolved from other catalog keys |
| `method_selector_options` | dropdown options (`label`, `value` = method id) |
| `header_contents` | `h2` and `p` of the module header |
| `layout_structure` | order of sections; `result_area` is created by the engine |

Callbacks stay in `app/callbacks/<module>/`; they build `input_data`, run
`NumericalMethod` (constructor → `validate_input()` → `execute()`) and pass the outcome
to `UIContract.resolve()`.

---

## 5. `SUPPORTED_METHODS` as release gating

Every layer catalog declares the methods it releases: `SUPPORTED_METHODS` in the
constructor, validator and executor catalogs, `supported_methods` in the layout catalog.

- A method is usable only when **all** layers list it. A method can be developed layer
  by layer (and merged) while staying hidden.
- Each layer rejects unsupported methods with its own error type
  (`ConstructionError`, `ValidationError`, `ExecutionError`).
- A method listed in `SUPPORTED_METHODS` but without its entry in the same catalog is a
  configuration bug: raise `CatalogLoadError`.
- When a module is complete, the integration test
  `test_catalogos_liberan_mismos_metodos` asserts that all layers release the same set.

---

## 6. Dynamic loading helpers

| Helper | File | Used for |
|---|---|---|
| `load_catalog(path)` | `app/utils/catalog_loader.py` | read a JSON catalog (UTF-8) |
| `load_rule(path)` | `app/utils/rule_loader.py` | import a function by dotted path (validator rules **and** executor functions) |
| `load_component(path)` | `app/utils/layout_catalog_loader.py` | import a Dash component factory by dotted path |
| `NumericalMethod._load_class` | `core/base_method.py` | import the three layer classes from `method_catalog.json` |

All of them resolve `"package.module.attr"` with `importlib`. Therefore **every path in a
catalog must be importable**: snake_case packages with `__init__.py` (see §8).

---

## 7. Warnings channel

Warnings report conditions that do not block the computation but the user should know
(sufficient-but-not-necessary conditions, possible loss of accuracy).

1. **Validator**: rules return lists of strings; the validator collects them in
   `self.warnings` (reset at the start of `validate`).
2. **Executor**: may add `result["warnings"]` (e.g. shooting losing digits to a growing
   mode).
3. **`NumericalMethod`** merges both (no duplicates), logs each one with
   `logger.warning("[module] message")` and adds `outcome["warnings"]` — also when the
   execution failed, so the user sees why.
4. **`UIContract`** renders them in a `.result-warning` block above the result or error.

Modules that report no warnings behave exactly as before.

Rule of thumb: **error** if the computation would fail or the result would be
meaningless; **warning** if the result is still computed but may be inaccurate or not
unique.

---

## 8. Naming conventions

| Item | Convention | Example |
|---|---|---|
| Module id (catalog key, folders) | snake_case | `ode_ivp`, `linear_algebra`, `numerical_derivative` |
| Python packages and files | snake_case, importable | `linear_algebra_executors.py` (not `linear-algebra-executors.py`) |
| Catalog files | `<module>_<layer>_catalog.json` | `ode_bvp_validation_catalog.json` |
| Method id (`calculation_mode`) | snake_case | `adams_bashforth_2`, `finite_differences` |
| Layer classes | short PascalCase + layer suffix | `IVP`, `IVPValidator`, `IVPExecutor` |
| Rule functions | `validate_<condition>` | `validate_min_steps` |
| Executor functions | `run_<family>` | `run_explicit_rk`, `run_adams_bashforth` |
| UI prefix (`custom_module`) | short, kebab-friendly | `ivp`, `bvp` |
| Callback registration | `register_<module>_callbacks` | `register_ode_ivp_callbacks` |
| Theory files | `theory_<docs value>.md`, the docs selector `value` must match the file name | `theory_rk4.md` |

Legacy files to rename during the Stage 5.5 refactors:

| Today | Target |
|---|---|
| `core/linearAlgebra/linear-algebra.py` | `core/linear_algebra/linear_algebra.py` |
| `core/nonlinear/Non-linear-base.py` | `core/nonlinear/nonlinear.py` |
| `strategies/executors/linear-algebra-executors.py` | `strategies/executors/linear_algebra/linear_algebra_executors.py` |
| `strategies/executors/Non-linear-executors.py` | `strategies/executors/nonlinear/nonlinear_executors.py` |
| `strategies/validators/linear-algebra-validators.py` | `strategies/validators/linear_algebra/linear_algebra_validators.py` |
| `strategies/validators/Non-linear-validators.py` | `strategies/validators/nonlinear/nonlinear_validators.py` |
| `strategies/executors/interpolation_executors.py` and siblings | `strategies/<layer>/interpolation/...` |

---

## 9. Adding a method to an existing catalog module

1. Theory page `docs/theory/<module>/theory_<method>.md` and its entry in the Docs
   module.
2. Implement or reuse the family function in `methods/`; add the executor entry
   (`executor`, `params`, `expression`).
3. Add rules (or reuse existing ones with new `params`) in the validation catalog.
4. Add constructor support if the input differs.
5. Add the UI option and tooltips.
6. Tests: unit (rules and function), integration (accuracy, observed order, error per
   layer), performance and stress if relevant.
7. List the method in `SUPPORTED_METHODS` of **every** layer only when 1–6 pass.
8. CHANGELOG entry.

---

## 10. Migration checklist (legacy → catalog)

Copy this block into each Stage 5.5 refactor ticket and tick it in the PR.

```markdown
#### Migration checklist

**0. Before touching code**
- [ ] Golden regression baseline of the legacy module exists (`tests/regression/`)
- [ ] Inventory: legacy methods, inputs, outputs and known legacy bugs

**1. Theory**
- [ ] `docs/theory/<module>/` reviewed: one page per method + general page
- [ ] Docs module values match the theory file names

**2. Constructor** (`core/<module>/`)
- [ ] `<module>_constructor_catalog.json` with `SUPPORTED_METHODS`
- [ ] Input parsing per mode (table / function / upload), normalized canonical form
- [ ] `ConstructionError` for structural problems

**3. Validator** (`strategies/validators/<module>/`)
- [ ] Generic validator loop + `<module>_validation_catalog.json`
- [ ] `common_rules` and per-method `params` / `rules`; rules take `(problem, params)`
- [ ] Warnings vs errors decided per rule

**4. Executor** (`strategies/executors/<module>/`)
- [ ] Generic dispatcher + `<module>_executors_catalog.json`
- [ ] One function per method family in `methods/`, parameterized by `params`
- [ ] `payload.py` with the standard result keys
- [ ] `ExecutionError` for numerical failures

**5. Registration and UI**
- [ ] `core/method_catalog.json` points to the new classes
- [ ] `app/layout/<module>/` with `LayoutEngine` + layout catalog + components
- [ ] `app/callbacks/<module>/`, tooltips, navigation, home card, Docs module

**6. Tests**
- [ ] Unit: constructor, rules, method functions
- [ ] Integration (`test_<module>_STAGE-5.5.py`): catalogs agree, accuracy, errors per layer, renderer/contract
- [ ] Performance (warm-up + median, absolute tolerance)
- [ ] Stress (UI callbacks)
- [ ] Regression against the golden baseline (differences only for documented legacy bugs)

**7. Docs and release**
- [ ] `docs/arch/` tables updated (constructor, validation, execution layers)
- [ ] README method list and CHANGELOG entry (incl. "Fixed relative to legacy")

**8. Legacy removal**
- [ ] Legacy constructor / validator / executor / layout / callbacks / tooltips / tests deleted
- [ ] `git grep` finds no references to the legacy module
- [ ] App boots with no duplicate ids; full test suite passes
- [ ] `make check-format` and `make lint` pass
```

---

## 11. Reference implementations

| Topic | Look at |
|---|---|
| Constructor with normalization (`step` → `N`, `h`, mesh) | `core/ode_ivp/ode_ivp.py`, `core/ode_ivp/utils/ivp.py` |
| Validator with warnings and constructor instance as subject | `strategies/validators/ode_bvp/ode_bvp_validators.py` |
| Rules parameterized by catalog | `strategies/validators/ode_ivp/rules/multistep.py` |
| One function for a method family | `strategies/executors/ode_ivp/methods/explicit_rk.py` + `tableaus.py` |
| Executor reusing another module | `strategies/executors/ode_bvp/methods/shooting.py` (uses `ode_ivp`'s `rk_solve`) |
| Payload | `strategies/executors/ode_ivp/payload.py` |
| Layout catalog | `app/layout/ode_ivp/ode_ivp_layout_catalog.json` |
| Catalog consistency test | `tests/integration/test_ode_ivp_STAGE-5.py` |
