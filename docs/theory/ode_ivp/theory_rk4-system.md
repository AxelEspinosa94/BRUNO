---

# RK4 for Systems of ODEs — Theory

---

# **Table of Contents**

- [Overview](#overview)
- [Mathematical Foundations](#mathematical-foundations)
  - [First-Order Systems](#first-order-systems)
  - [Reduction of Higher-Order Equations](#reduction-of-higher-order-equations)
  - [Existence and Uniqueness for Systems](#existence-and-uniqueness-for-systems)
- [RK4 for Systems](#rk4-for-systems)
  - [Vector Form](#vector-form)
  - [Component Form](#component-form)
  - [Algorithm](#algorithm)
  - [Common Implementation Pitfalls](#common-implementation-pitfalls)
- [Error Analysis](#error-analysis)
- [Stability](#stability)
- [Properties](#properties)
- [Example](#example)
- [Why RK4 for Systems Matters](#why-rk4-for-systems-matters)
- [Sources](#sources)

---

# Overview

Most models in science and engineering involve **several** coupled unknowns (positions and velocities, concentrations of several species, populations of predators and prey) or derivatives of order higher than one. Both situations are written as a **system of first-order ODEs**.

Every one-step method extends to systems by replacing scalars with vectors. This document describes that extension for the classical RK4 method (`theory_rk4.md`), which is what BRUNO's `rk4_system` implements.

---

# Mathematical Foundations

## First-Order Systems

An $m$-dimensional first-order IVP is

$$
\begin{aligned}
u_1' &= f_1(x,\, u_1, u_2, \dots, u_m), & u_1(a) &= \alpha_1 \\
u_2' &= f_2(x,\, u_1, u_2, \dots, u_m), & u_2(a) &= \alpha_2 \\
&\;\;\vdots \\
u_m' &= f_m(x,\, u_1, u_2, \dots, u_m), & u_m(a) &= \alpha_m
\end{aligned}
$$

for $a \le x \le b$. In vector notation:

$$
\mathbf{u}' = \mathbf{f}(x, \mathbf{u}), \qquad \mathbf{u}(a) = \boldsymbol{\alpha}, \qquad \mathbf{u}, \mathbf{f}, \boldsymbol{\alpha} \in \mathbb{R}^m
$$

The system is **coupled** when $f_j$ depends on components other than $u_j$. Coupled equations cannot be solved one at a time: all components must advance together.

## Reduction of Higher-Order Equations

An $m$-th order IVP

$$
y^{(m)} = f\big(x, y, y', \dots, y^{(m-1)}\big), \qquad y(a) = \alpha_1,\; y'(a) = \alpha_2,\; \dots,\; y^{(m-1)}(a) = \alpha_m
$$

becomes a first-order system with the substitution $u_1 = y$, $u_2 = y'$, ..., $u_m = y^{(m-1)}$:

$$
u_1' = u_2, \quad u_2' = u_3, \quad \dots, \quad u_{m-1}' = u_m, \quad u_m' = f(x, u_1, \dots, u_m)
$$

**Example.** The damped oscillator $y'' + 2\zeta\omega y' + \omega^2 y = 0$, $y(0) = y_0$, $y'(0) = v_0$, becomes

$$
u_1' = u_2, \qquad u_2' = -\omega^2 u_1 - 2\zeta\omega\, u_2, \qquad u_1(0) = y_0,\; u_2(0) = v_0
$$

An $m$-th order equation needs **exactly $m$ initial conditions, all at the same point** $x = a$. Conditions at different points make it a boundary value problem.

## Existence and Uniqueness for Systems

The scalar theory carries over with norms. $\mathbf{f}$ is **Lipschitz** in $\mathbf{u}$ on $D = [a,b] \times \mathbb{R}^m$ if

$$
\|\mathbf{f}(x, \mathbf{u}) - \mathbf{f}(x, \mathbf{v})\| \le L\,\|\mathbf{u} - \mathbf{v}\|
$$

A sufficient condition is that all partial derivatives $\partial f_j / \partial u_l$ are continuous and bounded on $D$; then

$$
L = \sup_{D} \|J(x, \mathbf{u})\|, \qquad J_{jl} = \frac{\partial f_j}{\partial u_l}
$$

where $J$ is the **Jacobian matrix** of $\mathbf{f}$. If $\mathbf{f}$ is continuous and Lipschitz, the system has a unique solution and is well-posed.

---

# RK4 for Systems

## Vector Form

$$
\boxed{
\begin{aligned}
\mathbf{w}_0 &= \boldsymbol{\alpha} \\
\mathbf{k}_1 &= \mathbf{f}(x_i,\; \mathbf{w}_i) \\
\mathbf{k}_2 &= \mathbf{f}\!\left(x_i + \tfrac{h}{2},\; \mathbf{w}_i + \tfrac{h}{2}\,\mathbf{k}_1\right) \\
\mathbf{k}_3 &= \mathbf{f}\!\left(x_i + \tfrac{h}{2},\; \mathbf{w}_i + \tfrac{h}{2}\,\mathbf{k}_2\right) \\
\mathbf{k}_4 &= \mathbf{f}\!\left(x_i + h,\; \mathbf{w}_i + h\,\mathbf{k}_3\right) \\
\mathbf{w}_{i+1} &= \mathbf{w}_i + \frac{h}{6}\,\big(\mathbf{k}_1 + 2\mathbf{k}_2 + 2\mathbf{k}_3 + \mathbf{k}_4\big)
\end{aligned}
}
$$

The formula is identical to the scalar RK4; each $\mathbf{k}_s \in \mathbb{R}^m$.

## Component Form

Writing $w_{l,i} \approx u_l(x_i)$ and $k_{s,j}$ for the $j$-th component of stage $s$:

$$
\begin{aligned}
k_{1,j} &= f_j\big(x_i,\; w_{1,i}, \dots, w_{m,i}\big) \\
k_{2,j} &= f_j\big(x_i + \tfrac{h}{2},\; w_{1,i} + \tfrac{h}{2} k_{1,1}, \dots, w_{m,i} + \tfrac{h}{2} k_{1,m}\big) \\
k_{3,j} &= f_j\big(x_i + \tfrac{h}{2},\; w_{1,i} + \tfrac{h}{2} k_{2,1}, \dots, w_{m,i} + \tfrac{h}{2} k_{2,m}\big) \\
k_{4,j} &= f_j\big(x_i + h,\; w_{1,i} + h\, k_{3,1}, \dots, w_{m,i} + h\, k_{3,m}\big) \\
w_{j,i+1} &= w_{j,i} + \tfrac{h}{6}\big(k_{1,j} + 2k_{2,j} + 2k_{3,j} + k_{4,j}\big)
\end{aligned}
$$

for $j = 1, \dots, m$. Each stage $k_{s,j}$ depends on **all** components of the previous stage.

## Algorithm

**Input:** $\mathbf{f} = (f_1, \dots, f_m)$, endpoints $a, b$, initial vector $\boldsymbol{\alpha}$, number of steps $N$.
**Output:** matrix $W$ of size $(N+1) \times m$ with $W_{i,j} \approx u_j(x_i)$.

```
h ← (b − a) / N
W[0, :] ← α
for i = 0, 1, ..., N−1:
    x  ← a + i · h
    w  ← W[i, :]
    k1 ← F(x,       w)                  # full vector, length m
    k2 ← F(x + h/2, w + (h/2) · k1)
    k3 ← F(x + h/2, w + (h/2) · k2)
    k4 ← F(x + h,   w + h · k3)
    W[i+1, :] ← w + (h/6) · (k1 + 2·k2 + 2·k3 + k4)
return (x, W)
```

`F(x, w)` evaluates **all** $m$ right-hand sides at the same state and returns a vector. With NumPy arrays the stage combinations become single vector operations.

**Cost:** $4m$ scalar function evaluations per step (four calls of `F`).

## Common Implementation Pitfalls

1. **Component-by-component updating.** Computing $w_{1,i+1}$ and then using it to evaluate stages for $w_{2,i+1}$ mixes old and new states. The result is a different, generally inconsistent, scheme. Every stage must be computed for all components before moving on.
2. **Interleaving stages across components.** Computing $k_{1,1}, k_{2,1}, k_{3,1}, k_{4,1}$ for component 1 and then the stages for component 2 is wrong, because $k_{2,1}$ needs $k_{1,2}$.
3. **Mismatched dimensions.** The number of equations, of unknown variables and of initial values must all equal $m$.
4. **Order of variables.** The mapping between the user's variable names and the vector index must be fixed and documented (e.g. `y0, y1, ...` in the order the equations are entered).

---

# Error Analysis

The order conditions of RK4 hold verbatim for systems (Butcher's theory is formulated for vector-valued $\mathbf{f}$), so

$$
\|\mathbf{u}(x_i) - \mathbf{w}_i\| = O(h^4)
$$

in any norm, provided $\mathbf{u} \in C^5[a,b]$.

Different components may have very different magnitudes. Error measures should then be **relative** or **component-wise**, otherwise the largest component dominates the norm and errors in small components go unnoticed.

---

# Stability

For a linear system $\mathbf{u}' = A\mathbf{u} + \mathbf{g}(x)$, RK4 is absolutely stable when

$$
h\,\lambda_j \in \mathcal{S}_{\text{RK4}} \qquad \text{for every eigenvalue } \lambda_j \text{ of } A
$$

where $\mathcal{S}_{\text{RK4}}$ is the region $|R(z)| \le 1$ with $R(z) = 1 + z + z^2/2 + z^3/6 + z^4/24$. For nonlinear systems, $A$ is replaced locally by the Jacobian $J(x, \mathbf{u})$.

The step size is limited by the eigenvalue of **largest magnitude**, even if its component decays quickly and is irrelevant to the solution. A large spread between eigenvalues (**stiffness ratio** $\max|\operatorname{Re}\lambda_j| / \min|\operatorname{Re}\lambda_j|$) is the signature of a stiff system; see `theory_ivp.md`.

---

# Properties

- Explicit, one-step, self-starting.
- Four evaluations of the vector field $\mathbf{f}$ per step.
- Global error $O(h^4)$ in any norm — **order 4**.
- Identical formulas to scalar RK4 with vector stages.
- All components must advance together, stage by stage.
- Stability governed by the eigenvalues of the Jacobian: $h\lambda_j \in \mathcal{S}_{\text{RK4}}$ for all $j$.
- Handles any higher-order IVP after reduction to a first-order system.

---

# Example

Consider the linear system (an electrical network model):

$$
\begin{aligned}
u_1' &= -4u_1 + 3u_2 + 6, & u_1(0) &= 0 \\
u_2' &= -2.4u_1 + 1.6u_2 + 3.6, & u_2(0) &= 0
\end{aligned}
$$

on $0 \le x \le 0.5$ with $h = 0.1$. The exact solution is

$$
\begin{aligned}
u_1(x) &= -3.375\,e^{-2x} + 1.875\,e^{-0.4x} + 1.5 \\
u_2(x) &= -2.25\,e^{-2x} + 2.25\,e^{-0.4x}
\end{aligned}
$$

**Stability check.** The Jacobian is constant,

$$
A = \begin{pmatrix} -4 & 3 \\ -2.4 & 1.6 \end{pmatrix}, \qquad \lambda_1 = -2, \quad \lambda_2 = -0.4
$$

so stability requires $h \le 2.785/2 \approx 1.39$. With $h = 0.1$ the step is limited by accuracy, not stability.

**First step.**

$$
\begin{aligned}
\mathbf{k}_1 &= \mathbf{f}\big(0,\, (0, 0)\big) = (6,\; 3.6) \\
\mathbf{k}_2 &= \mathbf{f}\big(0.05,\, (0.3, 0.18)\big) = (5.34,\; 3.168) \\
\mathbf{k}_3 &= \mathbf{f}\big(0.05,\, (0.267, 0.1584)\big) = (5.4072,\; 3.21264) \\
\mathbf{k}_4 &= \mathbf{f}\big(0.1,\, (0.54072, 0.321264)\big) = (4.800912,\; 2.8162944)
\end{aligned}
$$

$$
\mathbf{w}_1 = \frac{0.1}{6}\big(\mathbf{k}_1 + 2\mathbf{k}_2 + 2\mathbf{k}_3 + \mathbf{k}_4\big) = (0.53825520,\; 0.31962624)
$$

Note that $\mathbf{k}_2$ uses **both** components of $\mathbf{k}_1$: $u_1$ at the midpoint is $0 + 0.05 \cdot 6 = 0.3$ and $u_2$ is $0 + 0.05 \cdot 3.6 = 0.18$.

**Full table.**

| $i$ | $x_i$ | $w_{1,i}$ | $u_1(x_i)$ | $\lvert e_1 \rvert$ | $w_{2,i}$ | $u_2(x_i)$ | $\lvert e_2 \rvert$ |
|---|---|---|---|---|---|---|---|
| 0 | 0.0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 1 | 0.1 | 0.53825520 | 0.53826391 | $8.71 \times 10^{-6}$ | 0.31962624 | 0.31963204 | $5.80 \times 10^{-6}$ |
| 2 | 0.2 | 0.96849874 | 0.96851299 | $1.43 \times 10^{-5}$ | 0.56878217 | 0.56879168 | $9.50 \times 10^{-6}$ |
| 3 | 0.3 | 1.31071904 | 1.31073655 | $1.75 \times 10^{-5}$ | 0.76073313 | 0.76074480 | $1.17 \times 10^{-5}$ |
| 4 | 0.4 | 1.58126524 | 1.58128435 | $1.91 \times 10^{-5}$ | 0.90632062 | 0.90633336 | $1.27 \times 10^{-5}$ |
| 5 | 0.5 | 1.79350749 | 1.79352705 | $1.96 \times 10^{-5}$ | 1.01440242 | 1.01441545 | $1.30 \times 10^{-5}$ |

---

# Why RK4 for Systems Matters

- Systems are the **general case**: every scalar IVP is a system with $m = 1$, and every higher-order IVP becomes a system. A vectorized RK4 therefore covers all the others.
- In BRUNO, this suggests that the `ode_ivp` executors work internally with **NumPy vectors** for every method; the scalar case is a vector of length 1. That removes the need for separate `rk4` and `rk4_system` code paths: they can differ only in the Constructor (how the input is parsed) and the Renderer (table and plot layout).
- The Validator gains system-specific rules: equal number of equations, variables and initial values, and a fixed variable-index convention.
- For 2D systems the Renderer can show the **phase plane** ($u_1$ vs $u_2$) in addition to the solution curves.

---

# Sources

- Burden, R. L., Faires, J. D., & Burden, A. M. (2016). *Numerical Analysis* (10th ed.). Cengage Learning. Section 5.9: Higher-Order Equations and Systems of Differential Equations.
- Chapra, S. C., & Canale, R. P. (2015). *Numerical Methods for Engineers* (7th ed.). McGraw-Hill. Section 25.4: Systems of Equations.
- Hairer, E., Nørsett, S. P., & Wanner, G. (1993). *Solving Ordinary Differential Equations I: Nonstiff Problems* (2nd ed.). Springer.
- Süli, E., & Mayers, D. (2003). *An Introduction to Numerical Analysis*. Cambridge University Press. Chapter 12.
