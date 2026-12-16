
---

# 📘 **BRUNO — Numerical Analysis Engine (Python 3.12, MIT License)**

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12-blue?logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/Framework-Dash-0099ff?logo=plotly&logoColor=white" />
  <img src="https://img.shields.io/badge/License-MIT-green.svg" />
  <img src="https://img.shields.io/badge/Status-Active-success" />
  <img src="https://img.shields.io/badge/Tests-pytest-blueviolet" />
  <img src="https://img.shields.io/badge/Domain-Numerical%20Analysis-orange" />
  <img src="https://img.shields.io/github/actions/workflow/status/AxelEspinosa94/NA-Engine/tests.yml?branch=main&label=CI%20Tests&color=brightgreen&style=flat" />
</p>

---

<img src = "app/assets/steely-dan.png" width=400 height=500 style="display:block; margin:auto;">

# 🧩 Overview

**BRUNO** is a modular, extensible, and interactive engine for solving **Numerical Methods**, **Numerical Analysis**, and **Differential Equations** problems.  
Built with **Python 3.12** and powered by **Dash**, it provides automated computations, mathematical rendering, plotting, and structured outputs for academic, scientific, and engineering use.

Its architecture is fully layered, separating:

- Construction  
- Validation  
- Execution  
- Rendering  
- UI Contract  
- Dash UI  

This makes the engine highly testable, maintainable, and easy to extend.

---

# 🚀 Features

### 🔧 Core Capabilities
- Interactive Dash web application  
- Hybrid input modes:
  - Editable tables  
  - Function‑generated nodes  
  - File uploads (CSV, TXT, Excel, JSON)

### 📐 Numerical Methods
- **Interpolation**: Newton, Lagrange, Cubic Splines, Hermite  
- **Numerical Integration**: Simpson, Trapezoidal  
- **Non‑linear Systems**: Fixed Point, Bisection, Secant, Newton–Raphson, False Position  
- **Differential Equations — IVP** (`ode_ivp`):
  - Euler, Heun, RK2, RK4  
  - RK4 for systems of ODEs  
  - Adams–Bashforth & Adams–Moulton  
- **Differential Equations — BVP** (`ode_bvp`):
  - Shooting (linear superposition, Newton, secant)  
  - Finite Differences (linear and nonlinear)  
- **Matrix Methods**: LU, Cholesky, Gauss, Inverse, Determinant  
- **Numerical Derivatives**: forward, backward, central, higher‑order  

### 🧱 Architecture
- Modular OOP design  
- Clean separation between UI, callbacks, and computation logic  
- Extensible method catalog (JSON‑based)  
- Typed payload rendering (scalar, vector, matrix, plot, table, markdown)

### 🧪 Hybrid Testing Environment
- **Local unit tests** (pytest) for numerical algorithms  
- **Server‑side integration tests** via GitHub Actions  
- **Local UI interaction tests** using `dash.testing`  

---

# 📁 Repository Structure

```
BRUNO/
│
├── app/
│   ├── app.py
│   ├── layout/
│   ├── callbacks/
│   ├── components/
│   └── assets/
│
├── core/
│   ├── base_method.py
│   ├── contract.py
│   ├── renderer.py
│   ├── registry.py
│   ├── exceptions.py
│   ├── error_normalizer.py
│   ├── method_catalog.json
│   └── modules...
│
├── strategies/
│   ├── validators/
│   └── executors/
│
├── docs/
│   ├── arch/
│   ├── backend/
│   ├── error/
│   ├── modules/
│   ├── theory/
│   └── ui/
│
├── tests/
│   ├── unit/
│   └── integration/
│
├── scripts/
├── examples/
├── run.py
└── README.md
```

---

# ▶️ Running the Application

### 1. Install dependencies (Python 3.12)

```
pip install -r requirements.txt
```

### 2. Start the application

```
python .\run.py
```

Then open:

```
http://127.0.0.1:8050/
```

---

# 🖼️ Screenshots

### 🌞 Light Theme
<p align="center">
  <img src="app/assets/main-light.png" width="800">
</p>

### 🌙 Dark Theme
<p align="center">
  <img src="app/assets/main-dark.png" width="800">
</p>

---

# 🧠 Architecture Overview

BRUNO follows a clean, scalable architecture based on **layered contracts**.

### 🔹 Dash UI Layer
Layouts + callbacks, fully decoupled from numerical logic.

### 🔹 Core Numerical Engine
`NumericalMethod` orchestrates:
- Constructor  
- Validator  
- Executor  

### 🔹 Renderer Layer
Transforms raw results into typed payloads.

### 🔹 UIContract Layer
Builds Dash components based on payload type.

---

# 🧪 Testing Strategy

### 1. Local Unit Tests (pytest)
Validate:
- Correctiveness 
- Numerical Stability
- Precision  
- Deterministic Behaviour
- Stress tests with big DataFrames

### 2. Integration Tests (GitHub Actions)
Validate:
- Complete Pipeline
- Consistency among modules
- Error Management
- Renderer Stability

### 3. UI Interaction Tests (dash.testing)
Validate:
- Dynamic Behaviour
- Callbacks  
- Renderization 
- Uploads and Table Management

---

# 🛣️ Roadmap

- [X] Hermite & Barycentric interpolation  
- [X] Advanced ODE solvers (RK45, Adams–Bashforth)  
- [X] CI/CD pipeline  
- [X] Symbolic support (SymPy)
- [ ] Catalog base refactoring + Improvement Phase
  - [X] Integration
  - [X] ODE
  - [ ] Interpolation
  - [ ] Linear Algebra
  - [ ] Numerical Derivative
  - [ ] Non Linear Equations
- [ ] Method Addition
  - [ ] Integration
    - [X] Clenshaw-Curtis
    - [X] Monte Carlo
    - [ ] Adaptative Gauss
    - [ ] Advanced Romberg
  - [ ] Non Linear Equations
    - [ ] Müller
    - [ ] Ridder
    - [ ] Brent-Dekker
    - [ ] Newton
    - [ ] Broyden
  - [ ] Linear Algebra
    - [ ] Power and Inverse
    - [ ] QR Factorization
    - [ ] Jacobi for Eigenvalues
  - [ ] Interpolation
    - [ ] Barycentric Lagrange
    - [ ] Chebyshev Nodes
    - [ ] Spline Variants
    - [ ] Shape-Preserving Methods
- [ ] New Module Additions
  - [ ] Variational Methods
    - [ ] Rayleigh-Ritz
    - [ ] Galerkin FEM 1D
- [ ] PDE solvers (Heat, Wave, Laplace)  
- [ ] Docker support  
- [ ] Django backend integration  

---

# Release Notes

### BRUNO v0.5.0 — Stage 5 Minor 5: ODE BVP Module in Catalog-based approach + Legacy ODE Removal
**Release date:** TBD

#### Added
- New `ode_bvp` module (constructor, validator, executor, theory and UI) for two-point boundary value problems `y'' = f(x, y, y1)` with Dirichlet conditions.
- Validator warnings channel: validators and executors can report non-blocking warnings; `NumericalMethod` adds them to the outcome (`"warnings"`) and logs them, and `UIContract` shows them above the result or the error. Modules that do not report warnings are unchanged.

#### Removed
- Legacy `ode` module and its registration in `core/method_catalog.json`:
  - `core/ode/ODE.py`
  - `strategies/executors/ode_executors.py`, `strategies/validators/ode_validators.py`
  - `app/layout/ode_layout.py`, `app/callbacks/ode_callbacks.py`, `app/tooltips/ode.py` (and their references in `app.py`, `base_layout.py`, `home_layout.py`, `layout_catalog.json`, `navigation_callbacks.py`, `tooltips/__init__.py`)
  - `tests/stress/test_ode_UI_stress.py` and the legacy parity tests in `test_ode_ivp_STAGE-5.py` / `test_ode_bvp_STAGE-5.py`
  - Legacy docs: `docs/theory/ode/`, `docs/modules/ode.md`, `docs/backend/backend_nm_ODE.md`, `docs/tests/ode_stress_tests.md`

#### Improved
- CI: the test tier is resolved from the pull request target branch, so PRs into `dev`, `qa` and `main` run their own test suites; branches without environment prefix (`feature/**`, `fix/**`, `bug/**`) run lint, format and DEV tests; a single `ci-result` check summarizes the run, and tagging after a merge into `main` runs in its own workflow.

### BRUNO v0.4.0 — Stage 5 Minor 4: ODE IVP Module Refactor into Catalog-based approach

#### Added
- New `ode_ivp` module (constructor, validator, executor, theory docs and ui banners) following the catalog-based architecture, built in parallel to the legacy `ode` module so the latter keeps working during the migration.
- Theory documents for IVP fundamentals and every IVP method (`docs/theory/ode_ivp/`).

### v0.3.0 — Stage 5 Minor 3: Integral N-Dimensional Extension + Monte Carlo addition in Integration Module

#### Added
- Extended Trapezoid, Simpson, Romberg, Gauss-Legendre and Clenshaw-Curtis to the calculation of multivariable functions
  - $x_{i}$ use of variables added when integrating
  - Extended interval attribute to bounds (set of intervals) for calculation
  - $\mathcal{R}^{2}$ and $\mathcal{R}^{3}$ plots renderization
- New Monte Carlo integration method added to the Integration module that follows current architecture.

### v0.2.0 — Stage 5 Minor 2: Integral, Documentation and About Refactoring into Catalog-based approach + Clenshaw-Curtis Quadrature addition in Integration Module
- Catalog-based UI for Integration, Documentation, and About modules
- New Clenshaw–Curtis Quadrature method
- Unified content/layout separation
- Improved renderer compatibility
- Foundation for upcoming ODE/BVP catalog migration

### v0.1.5 — Stage 5 Patch 2: Unified Output Renderer + Matrix LaTeX + Header Upgrade
- Unified output rendering system with multi-block support.
- Tooltip integration for all output blocks (scalar, vector, matrix, plots, tables, markdown).
- LaTeX rendering for:
  - Matrices (L, U, P)
  - Vectors (solution vectors)
  - Matrix groups (LU, QR)
- New `matrix_expression` block type for mathematical outputs. (Will substitute the original `matrix` block type)
- Dynamic version display in the header using Git tags.
- New header design with gradient typography and theme-aware styling.

### v0.1.4 — Stage 5 - Patch 1: UI/UX Foundation + Tooltip System
- Unified styling for all input components (numeric, text, dropdown, radio, buttons)
- Added global tooltip system (icon, input wrapper, dark/light mode)
- Added full tooltip coverage for all numerical modules
- Standardized layout containers and cleaned legacy CSS
- Prepared initial structure for future i18n

### v0.1.3 — About Section
- Added about section

### v0.1.2 — VERSIONING and release automation
- Added VERSIONING and release automation

### v0.1.0 — MVP
- Added dynamic documentation loader
- Added MathJax support
- Added dark/light theme for theory
- Added folder structure docs/theory/<module>/<method>.md
- Completed Stage 4

---

# 📜 License

Licensed under the **MIT License**.

---

# ✨ Author

Developed by **Axel Espinosa, M. Sc.**

---
