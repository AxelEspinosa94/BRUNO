
---

# Boundary Value Problems — Theory

---

# **Table of Contents**

- [Overview](#overview)
- [Mathematical Foundations](#mathematical-foundations)
  - [Problem Statement](#problem-statement)
  - [Boundary Conditions](#boundary-conditions)
  - [Linear Boundary Value Problems](#linear-boundary-value-problems)
  - [Existence and Uniqueness](#existence-and-uniqueness)
- [Why a BVP Cannot Be Marched](#why-a-bvp-cannot-be-marched)
- [Families of Methods](#families-of-methods)
- [Discretization and Error](#discretization-and-error)
- [Conditioning](#conditioning)
- [Properties](#properties)
- [Example](#example)
- [Why BVP Theory Matters](#why-bvp-theory-matters)
- [Sources](#sources)

---

# Overview

A **boundary value problem** (BVP) asks for a function $y(x)$ that satisfies a differential equation on an interval $[a, b]$ together with conditions imposed at **both ends** of the interval.

In an initial value problem (see `docs/theory/ode_ivp/theory_ivp.md`) all the information is known at one point, so the solution can be built by marching forward. In a BVP the information is split between $x = a$ and $x = b$: the solution at the left end depends on what is required at the right end, and vice versa. The whole interval has to be solved **at once**, either by turning the problem into a sequence of IVPs (shooting) or by discretizing it globally (finite differences).

Typical BVPs appear when a quantity is fixed at two places: the deflection of a beam clamped at both ends, the steady temperature of a rod with both ends at known temperatures, or the electrostatic potential between two plates.

Numerical BVP methods produce approximations

$$
w_i \approx y(x_i), \qquad i = 0, 1, \dots, N
$$

on a mesh $a = x_0 < x_1 < \dots < x_N = b$, with $w_0$ and $w_N$ fixed by the boundary conditions.

---

# Mathematical Foundations

## Problem Statement

This document focuses on the **two-point boundary value problem for a second-order equation**:

$$
y'' = f(x, y, y'), \qquad a \le x \le b, \qquad y(a) = \alpha, \quad y(b) = \beta
$$

where:

- $f(x, y, y')$ gives the second derivative in terms of the position, the value and the slope,
- $\alpha$ and $\beta$ are the **boundary values**,
- the problem needs exactly **two** conditions, one for each order of the equation.

As with IVPs, the equation can be written as a first-order system with $u_1 = y$, $u_2 = y'$:

$$
u_1' = u_2, \qquad u_2' = f(x, u_1, u_2), \qquad u_1(a) = \alpha, \quad u_1(b) = \beta
$$

The difference with an IVP is that the two conditions refer to **the same component** at **different points**, so $u_2(a) = y'(a)$ is unknown.

## Boundary Conditions

| Type | Left condition | Right condition | Meaning |
|---|---|---|---|
| Dirichlet | $y(a) = \alpha$ | $y(b) = \beta$ | value fixed at each end |
| Neumann | $y'(a) = \alpha$ | $y'(b) = \beta$ | slope (flux) fixed at each end |
| Robin (mixed) | $a_0 y(a) + a_1 y'(a) = \alpha$ | $b_0 y(b) + b_1 y'(b) = \beta$ | linear combination of both |

Dirichlet conditions are the standard case and the one used in the rest of BRUNO's BVP documents. Neumann and Robin conditions change the first and last equations of each method but not their structure.

> **Note.** A pure Neumann problem ($y'(a)$ and $y'(b)$ given) of the form $y'' = r(x)$ only determines $y$ up to an additive constant: if $y$ is a solution, so is $y + c$. Well-posed problems need at least one condition on the value of $y$.

## Linear Boundary Value Problems

The BVP is **linear** when $f$ is linear in $y$ and $y'$:

$$
y'' = p(x)\, y' + q(x)\, y + r(x), \qquad y(a) = \alpha, \quad y(b) = \beta
$$

Linearity matters numerically: linear shooting needs no iteration (two IVPs and a superposition) and linear finite differences produce a **linear** tridiagonal system. For nonlinear $f$, both methods require an iterative solver (secant or Newton).

## Existence and Uniqueness

Unlike IVPs, a smooth equation with smooth boundary data does **not** guarantee a unique solution. The classic example:

$$
y'' = -y, \qquad y(0) = 0, \qquad y(\pi) = B
$$

The general solution is $y = c_1 \sin x + c_2 \cos x$. The condition $y(0) = 0$ gives $c_2 = 0$, and then $y(\pi) = c_1 \sin \pi = 0$ for every $c_1$:

- if $B = 0$, there are **infinitely many** solutions $y = c_1 \sin x$;
- if $B \neq 0$, there is **no** solution.

A sufficient condition for uniqueness is given by the following theorem.

**Theorem (existence and uniqueness for two-point BVPs).** Suppose $f$ is continuous on

$$
D = \{(x, y, y') : a \le x \le b,\; -\infty < y < \infty,\; -\infty < y' < \infty\}
$$

and that $\partial f/\partial y$ and $\partial f/\partial y'$ are also continuous on $D$. If

1. $\dfrac{\partial f}{\partial y}(x, y, y') > 0$ for all $(x, y, y') \in D$, and
2. there is a constant $M$ such that $\left|\dfrac{\partial f}{\partial y'}(x, y, y')\right| \le M$ on $D$,

then the BVP $y'' = f(x, y, y')$, $y(a) = \alpha$, $y(b) = \beta$ has a unique solution.

**Corollary (linear case).** If $p$, $q$ and $r$ are continuous on $[a, b]$ and $q(x) > 0$ on $[a, b]$, the linear BVP has a unique solution.

For the linear Dirichlet problem the weaker condition $q(x) \ge 0$ is already enough, by the maximum principle: for example $y'' = r(x)$ ($q \equiv 0$) always has a unique solution. BRUNO's validator therefore only warns when $q(x) < 0$.

In the counterexample above, $f = -y$ gives $\partial f/\partial y = -1 < 0$, so the theorem does not apply, consistent with the lack of uniqueness. The conditions are **sufficient, not necessary**: many BVPs that violate them still have a unique solution and are solved without trouble.

The sign condition has a physical reading: $\partial f/\partial y > 0$ means the equation pushes $y''$ in the direction of $y$, which produces growing and decaying exponentials rather than oscillations. Oscillatory equations ($\partial f / \partial y < 0$) can "fit" an extra half wave in the interval, which is what creates non-uniqueness.

---

# Why a BVP Cannot Be Marched

To march from $x = a$ with an IVP method we would need both $y(a)$ and $y'(a)$. The BVP gives $y(a) = \alpha$, but $y'(a)$ is exactly the quantity that is **determined by** the condition at $x = b$.

There are two ways around this:

1. **Guess the missing initial value** $y'(a) = t$, march with an IVP method and correct $t$ until $y(b; t) = \beta$. This is the **shooting method** (`theory_shooting.md`).
2. **Do not march at all**: write one equation per mesh point and solve all of them simultaneously, so the boundary conditions enter the system directly. This is the **finite difference method** (`theory_finite-differences-bvp.md`).

---

# Families of Methods

| Family | Idea | Linear case | Nonlinear case | In BRUNO |
|---|---|---|---|---|
| Shooting | Reduce the BVP to IVPs and match the right boundary | Two IVPs + superposition, no iteration | Root finding on $t = y'(a)$ (secant or Newton) | `shooting` |
| Finite differences | Replace derivatives by difference quotients on the whole mesh | One tridiagonal linear system | Nonlinear system solved by Newton (tridiagonal Jacobian) | `finite_differences` |
| Collocation / finite elements | Approximate $y$ by piecewise polynomials and impose the equation at selected points or in a weak sense | Linear system | Nonlinear system | — |

Shooting reuses everything built for IVPs; finite differences reuse the linear algebra (tridiagonal systems, LU) and nonlinear equations (Newton) machinery. Collocation and finite elements are mentioned for completeness and are out of BRUNO's current scope.

---

# Discretization and Error

The mesh is the same as for IVPs:

$$
h = \frac{b - a}{N}, \qquad x_i = a + i\,h, \qquad i = 0, 1, \dots, N
$$

with $w_0 = \alpha$ and $w_N = \beta$ imposed exactly. Only the $N - 1$ **interior** values $w_1, \dots, w_{N-1}$ are unknown.

| Method | Source of error | Global error |
|---|---|---|
| Shooting with RK4 | IVP solver + root-finding tolerance | $O(h^4)$ (plus the tolerance) |
| Finite differences (central) | Truncation of the difference quotients | $O(h^2)$ |
| Finite differences + Richardson | Extrapolation of results for $h, h/2, h/4$ | $O(h^4)$, $O(h^6)$, ... |

The order is verified empirically exactly as for IVPs: halving $h$ divides the error by about $2^p$.

---

# Conditioning

A BVP can be perfectly well-posed and still be hard for a **particular method**. Consider

$$
y'' = \lambda^2 y, \qquad y(0) = 1, \qquad y(1) = e^{-\lambda}, \qquad \lambda > 0
$$

with exact solution $y = e^{-\lambda x}$, a decaying exponential. The general solution is $c_1 e^{-\lambda x} + c_2 e^{\lambda x}$: the problem contains a **growing mode** $e^{\lambda x}$ that the boundary condition at $x = 1$ switches off.

Shooting integrates from $x = 0$ to $x = 1$, so it must carry the growing mode across the whole interval. The IVPs it solves reach values of order $e^{\lambda}$, and the correct solution, of order $e^{-\lambda}$, is recovered by **subtracting** two huge, nearly equal numbers. Once $e^{\lambda}$ approaches $1/\varepsilon_{\text{mach}} \approx 10^{16}$, every digit is lost.

Finite differences solve the whole interval at once and never build the growing mode explicitly.

| $\lambda$ | Size of the IVPs, $\approx e^{\lambda}$ | Shooting max error | Finite differences max error |
|---|---|---|---|
| 10 | $1.1 \times 10^{4}$ | $3.8 \times 10^{-12}$ | $3.8 \times 10^{-7}$ |
| 20 | $2.4 \times 10^{8}$ | $1.2 \times 10^{-7}$ | $1.5 \times 10^{-6}$ |
| 30 | $5.3 \times 10^{12}$ | $2.0 \times 10^{-3}$ | $3.5 \times 10^{-6}$ |
| 40 | $1.2 \times 10^{17}$ | $4.8 \times 10^{1}$ | $6.1 \times 10^{-6}$ |

(Both methods with $N = 2000$; shooting uses RK4.) For small $\lambda$ shooting is more accurate, because RK4 is $O(h^4)$ and central differences are $O(h^2)$. As $\lambda$ grows, shooting deteriorates until the result is meaningless, while finite differences remain accurate.

Remedies within shooting are **multiple shooting** (split $[a, b]$ into subintervals and match the pieces) and **reverse shooting** (integrate from the end where the troublesome mode decays). In BRUNO, the practical recommendation is to switch to finite differences when shooting reports very large intermediate values.

---

# Properties

- A second-order two-point BVP needs two conditions, one at each end.
- Smooth data do **not** guarantee existence or uniqueness; $\partial f/\partial y > 0$ and bounded $\partial f/\partial y'$ (or $q > 0$ in the linear case) are sufficient.
- The missing initial slope $y'(a)$ is what prevents marching.
- Linear BVPs are solved without iteration; nonlinear BVPs require root finding (shooting) or Newton's method (finite differences).
- Shooting inherits the order of its IVP solver; central finite differences are $O(h^2)$ and improve with Richardson extrapolation.
- Problems with strongly growing modes are ill-conditioned for simple shooting.

---

# Example

Consider the linear BVP used in `theory_shooting.md` and `theory_finite-differences-bvp.md`:

$$
y'' = -\frac{2}{x}\,y' + \frac{2}{x^2}\,y + \frac{\sin(\ln x)}{x^2}, \qquad 1 \le x \le 2, \qquad y(1) = 1, \quad y(2) = 2
$$

**Linear form.** $p(x) = -2/x$, $q(x) = 2/x^2$, $r(x) = \sin(\ln x)/x^2$.

**Uniqueness check.** $p$, $q$ and $r$ are continuous on $[1, 2]$ and $q(x) = 2/x^2 > 0$, so the corollary guarantees a unique solution.

**Exact solution.**

$$
y(x) = c_1 x + \frac{c_2}{x^2} - \frac{3}{10}\sin(\ln x) - \frac{1}{10}\cos(\ln x)
$$

with

$$
c_2 = \frac{1}{70}\Big[8 - 12\sin(\ln 2) - 4\cos(\ln 2)\Big] \approx -0.03920701, \qquad c_1 = \frac{11}{10} - c_2 \approx 1.13920701
$$

The missing initial slope is $y'(1) = c_1 - 2c_2 - \tfrac{3}{10} \approx 0.91762104$.

**Comparison of methods** with $h = 0.1$ ($N = 10$):

| Method | Max error on the mesh |
|---|---|
| Linear shooting (RK4) | $1.34 \times 10^{-7}$ |
| Finite differences | $4.55 \times 10^{-5}$ |
| Finite differences + Richardson ($h, h/2, h/4$) | $6.26 \times 10^{-11}$ |

Shooting is more accurate for this well-conditioned problem because RK4 is fourth order. Plain finite differences are second order but, combined with Richardson extrapolation, surpass shooting. The detailed tables are in the method documents.

---

# Why BVP Theory Matters

These results translate directly into the layers of the future `ode_bvp` module:

- **Constructor.**
  - Requires $a < b$, the two boundary values and a parseable $f(x, y, y')$. Derivatives are written by order without quotes (`y1` $= y'$, `y2` $= y''$), so $f$ is entered in terms of `x`, `y`, `y1`.
  - Detects whether $f$ is linear in $y$ and $y'$ symbolically (sympy), which decides between the linear and nonlinear variants of each method.
  - For Newton-based variants, builds $\partial f/\partial y$ and $\partial f/\partial y'$ symbolically.
- **Validator.**
  - $N \ge 2$, so that there is at least one interior node.
  - For nonlinear methods: positive tolerance and maximum number of iterations.
  - For linear finite differences: $h < 2/\max|p(x)|$ on the mesh. Under this condition, together with $q \ge 0$, the tridiagonal system has a unique solution.
  - Uniqueness conditions ($q > 0$ or $\partial f/\partial y > 0$) are **sufficient, not necessary**, so they should produce warnings, not errors.
- **Executor.**
  - Shooting reuses the pure `rk_solve` function of `ode_ivp` on a first-order system.
  - Finite differences reuse a tridiagonal solver.
  - Iterative methods should report their iteration history ($t_k$, residuals) for the result table.
- **Tests.** Both example problems have exact solutions, so accuracy and observed order ($\approx 16$ for shooting with RK4, $\approx 4$ for finite differences) can be tested as in `ode_ivp`.

---

# Sources

- Burden, R. L., Faires, J. D., & Burden, A. M. (2016). *Numerical Analysis* (10th ed.). Cengage Learning. Chapter 11: Boundary-Value Problems for Ordinary Differential Equations.
- Ascher, U. M., Mattheij, R. M. M., & Russell, R. D. (1995). *Numerical Solution of Boundary Value Problems for Ordinary Differential Equations*. SIAM.
- Keller, H. B. (1968). *Numerical Methods for Two-Point Boundary-Value Problems*. Blaisdell.
- Stoer, J., & Bulirsch, R. (2002). *Introduction to Numerical Analysis* (3rd ed.). Springer. Chapter 7.
- Chapra, S. C., & Canale, R. P. (2015). *Numerical Methods for Engineers* (7th ed.). McGraw-Hill. Chapter 27: Boundary-Value and Eigenvalue Problems.
