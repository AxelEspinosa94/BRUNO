---

# Finite Difference Method for BVPs — Theory

---

# **Table of Contents**

- [Overview](#overview)
- [Mathematical Foundations](#mathematical-foundations)
  - [Difference Quotients](#difference-quotients)
  - [The Discrete Problem](#the-discrete-problem)
- [Linear Finite Differences](#linear-finite-differences)
  - [Tridiagonal System](#tridiagonal-system)
  - [Existence and Uniqueness of the Discrete Solution](#existence-and-uniqueness-of-the-discrete-solution)
  - [Solving the System: Thomas Algorithm](#solving-the-system-thomas-algorithm)
- [Nonlinear Finite Differences](#nonlinear-finite-differences)
  - [Newton's Method with a Tridiagonal Jacobian](#newtons-method-with-a-tridiagonal-jacobian)
- [Algorithm](#algorithm)
- [Error Analysis](#error-analysis)
  - [Local and Global Error](#local-and-global-error)
  - [Richardson Extrapolation](#richardson-extrapolation)
- [Other Boundary Conditions](#other-boundary-conditions)
- [Properties](#properties)
- [Example](#example)
- [Why the Finite Difference Method Matters](#why-the-finite-difference-method-matters)
- [Sources](#sources)

---

# Overview

Consider the two-point boundary value problem

$$
y'' = f(x, y, y'), \qquad a \le x \le b, \qquad y(a) = \alpha, \quad y(b) = \beta
$$

The **finite difference method** does not march from one boundary to the other. It replaces $y''$ and $y'$ by **difference quotients** at every interior mesh point and writes one algebraic equation per point. The boundary conditions enter the first and last equations directly, and all unknowns are found **simultaneously**.

For linear problems this produces a single tridiagonal linear system; for nonlinear problems, a nonlinear system solved with Newton's method. Because it never integrates a growing mode across the interval, the method remains reliable where shooting becomes ill-conditioned (`theory_bvp.md`, **Conditioning**).

---

# Mathematical Foundations

## Difference Quotients

On the mesh $x_i = a + ih$, $h = (b - a)/N$, Taylor expansions of $y(x_{i \pm 1})$ about $x_i$ give the **central differences**

$$
y''(x_i) = \frac{y(x_{i+1}) - 2y(x_i) + y(x_{i-1})}{h^2} - \frac{h^2}{12}\, y^{(4)}(\xi_i)
$$

$$
y'(x_i) = \frac{y(x_{i+1}) - y(x_{i-1})}{2h} - \frac{h^2}{6}\, y'''(\eta_i)
$$

with $\xi_i, \eta_i \in (x_{i-1}, x_{i+1})$. Both are **second-order** accurate and use only the neighbors $x_{i-1}$ and $x_{i+1}$, which is what makes the resulting systems tridiagonal. These are the same formulas as the central derivatives of the numerical derivative module.

## The Discrete Problem

Dropping the $O(h^2)$ terms and writing $w_i \approx y(x_i)$, the BVP becomes, at each interior node,

$$
\frac{w_{i+1} - 2w_i + w_{i-1}}{h^2} = f\!\left(x_i,\; w_i,\; \frac{w_{i+1} - w_{i-1}}{2h}\right), \qquad i = 1, \dots, N - 1
$$

with $w_0 = \alpha$ and $w_N = \beta$. This is a system of $N - 1$ equations for the $N - 1$ unknowns $w_1, \dots, w_{N-1}$.

---

# Linear Finite Differences

## Tridiagonal System

For the linear BVP

$$
y'' = p(x)\,y' + q(x)\,y + r(x)
$$

the discrete equation at $x_i$ is

$$
\frac{w_{i+1} - 2w_i + w_{i-1}}{h^2} = p_i\,\frac{w_{i+1} - w_{i-1}}{2h} + q_i\, w_i + r_i
$$

with $p_i = p(x_i)$, $q_i = q(x_i)$, $r_i = r(x_i)$. Multiplying by $-h^2$ and collecting terms:

$$
-\left(1 + \frac{h}{2}p_i\right) w_{i-1} + \left(2 + h^2 q_i\right) w_i - \left(1 - \frac{h}{2}p_i\right) w_{i+1} = -h^2 r_i
$$

In matrix form, $A\mathbf{w} = \mathbf{d}$ with

$$
A =
\begin{pmatrix}
2 + h^2 q_1 & -1 + \frac{h}{2}p_1 & & & \\
-1 - \frac{h}{2}p_2 & 2 + h^2 q_2 & -1 + \frac{h}{2}p_2 & & \\
& \ddots & \ddots & \ddots & \\
& & -1 - \frac{h}{2}p_{N-2} & 2 + h^2 q_{N-2} & -1 + \frac{h}{2}p_{N-2} \\
& & & -1 - \frac{h}{2}p_{N-1} & 2 + h^2 q_{N-1}
\end{pmatrix}
$$

$$
\mathbf{d} =
\begin{pmatrix}
-h^2 r_1 + \left(1 + \frac{h}{2}p_1\right)\alpha \\
-h^2 r_2 \\
\vdots \\
-h^2 r_{N-2} \\
-h^2 r_{N-1} + \left(1 - \frac{h}{2}p_{N-1}\right)\beta
\end{pmatrix}
$$

The boundary values only appear in the **first and last entries** of $\mathbf{d}$.

## Existence and Uniqueness of the Discrete Solution

**Theorem.** Suppose $p$, $q$ and $r$ are continuous on $[a, b]$ and $q(x) \ge 0$ there. If

$$
h < \frac{2}{L}, \qquad L = \max_{a \le x \le b} |p(x)|
$$

then the tridiagonal system has a unique solution.

The condition makes the off-diagonal entries $-(1 \pm \tfrac{h}{2}p_i)$ negative and makes $A$ **diagonally dominant**:

$$
|2 + h^2 q_i| \ge \left|1 + \tfrac{h}{2}p_i\right| + \left|1 - \tfrac{h}{2}p_i\right| = 2
$$

with strict inequality in the first and last rows. If $h \ge 2/L$, the discrete system may be singular or produce oscillating, meaningless solutions even when the BVP is well-posed.

## Solving the System: Thomas Algorithm

A tridiagonal system is solved in $O(N)$ operations by Gaussian elimination without pivoting, known as the **Thomas algorithm**. It is the LU (Crout) factorization specialized to three diagonals. Writing row $i$ as $l_i w_{i-1} + d_i w_i + u_i w_{i+1} = g_i$:

```
# forward elimination
c'_1 ← u_1 / d_1,   g'_1 ← g_1 / d_1
for i = 2, ..., n:
    m    ← d_i − l_i · c'_{i−1}
    c'_i ← u_i / m
    g'_i ← (g_i − l_i · g'_{i−1}) / m
# back substitution
w_n ← g'_n
for i = n − 1, ..., 1:
    w_i ← g'_i − c'_i · w_{i+1}
```

Diagonal dominance guarantees that no pivot $m$ vanishes. Storing only the three diagonals needs $O(N)$ memory instead of the $O(N^2)$ of a dense matrix.

---

# Nonlinear Finite Differences

For nonlinear $f$, the discrete problem is the nonlinear system $\mathbf{F}(\mathbf{w}) = \mathbf{0}$ with components

$$
F_i(\mathbf{w}) = -w_{i-1} + 2w_i - w_{i+1} + h^2 f\!\left(x_i,\; w_i,\; \frac{w_{i+1} - w_{i-1}}{2h}\right), \qquad i = 1, \dots, N - 1
$$

where $w_0 = \alpha$ and $w_N = \beta$ are fixed.

**Theorem.** If $f$ satisfies the hypotheses of the BVP uniqueness theorem (`theory_bvp.md`) with $\partial f / \partial y \ge \delta > 0$ and $|\partial f / \partial y'| \le L$, then the nonlinear system has a unique solution for $h < 2/L$. As in the continuous case, this is sufficient, not necessary.

## Newton's Method with a Tridiagonal Jacobian

Each $F_i$ depends only on $w_{i-1}$, $w_i$ and $w_{i+1}$, so the Jacobian $J = \partial \mathbf{F} / \partial \mathbf{w}$ is **tridiagonal**. With $f_y$ and $f_{y'}$ evaluated at $\big(x_i, w_i, (w_{i+1} - w_{i-1})/(2h)\big)$:

$$
J_{i,i-1} = -1 - \frac{h}{2} f_{y'}, \qquad J_{i,i} = 2 + h^2 f_y, \qquad J_{i,i+1} = -1 + \frac{h}{2} f_{y'}
$$

Newton's iteration

$$
J(\mathbf{w}^{(k)})\, \mathbf{v}^{(k)} = -\mathbf{F}(\mathbf{w}^{(k)}), \qquad \mathbf{w}^{(k+1)} = \mathbf{w}^{(k)} + \mathbf{v}^{(k)}
$$

therefore costs one $O(N)$ tridiagonal solve per iteration. A natural initial guess is the straight line between the boundary values:

$$
w_i^{(0)} = \alpha + \frac{\beta - \alpha}{b - a}\,(x_i - a)
$$

Convergence is quadratic once the iterate is close to the solution; the iteration stops when $\|\mathbf{v}^{(k)}\|_\infty < \text{TOL}$.

---

# Algorithm

**Input:** $f$ (linear: $p, q, r$; nonlinear: $f, f_y, f_{y'}$), $a, b, \alpha, \beta$, $N$; for the nonlinear case, $\text{TOL}$ and maximum iterations $M$.
**Output:** $w_i \approx y(x_i)$, $i = 0, \dots, N$ (and the iteration history in the nonlinear case).

```
h ← (b − a) / N
x ← mesh of N + 1 points;  interior nodes x_1, ..., x_{N−1}

# linear
build the three diagonals and d (boundary values in d_1 and d_{N−1})
w_interior ← thomas(lower, diag, upper, d)

# nonlinear
w ← straight line between (a, α) and (b, β)
for k = 1, ..., M:
    build F(w) and the tridiagonal J(w)
    v ← thomas(J, −F(w))
    w ← w + v
    record (k, ‖v‖∞)
    if ‖v‖∞ < TOL:  break
else: stop — maximum number of iterations exceeded

return (x, [α, w_1, ..., w_{N−1}, β])
```

---

# Error Analysis

## Local and Global Error

The local truncation error of the discrete equation is the remainder of the central differences:

$$
\tau_i = \frac{h^2}{12}\left(y^{(4)}(\xi_i) - 2p_i\, y'''(\eta_i)\right) = O(h^2)
$$

Under the uniqueness conditions, the global error has the same order:

$$
\max_i |y(x_i) - w_i| = O(h^2)
$$

Halving $h$ divides the error by about 4. This is lower than shooting with RK4 ($O(h^4)$), which is why shooting is usually more accurate on well-conditioned problems for the same $h$.

## Richardson Extrapolation

The error of central differences expands in **even powers** of $h$:

$$
y(x_i) = w_i(h) + c_1 h^2 + c_2 h^4 + c_3 h^6 + \dots
$$

so results with $h$, $h/2$ and $h/4$ at the common mesh points can be combined to cancel successive terms:

$$
\begin{aligned}
\text{Ext}_1 &= w(h/2) + \frac{w(h/2) - w(h)}{3} && O(h^4) \\
\text{Ext}_2 &= w(h/4) + \frac{w(h/4) - w(h/2)}{3} && O(h^4) \\
\text{Ext}_3 &= \text{Ext}_2 + \frac{\text{Ext}_2 - \text{Ext}_1}{15} && O(h^6)
\end{aligned}
$$

This is the same idea as Romberg integration in the integration module (`theory_romberg.md`), applied to a whole mesh instead of a single number. It requires the solution to be smooth enough for the expansion to hold.

---

# Other Boundary Conditions

Neumann and Robin conditions are handled by adding the boundary node as an unknown and eliminating a **ghost point** outside the interval. For $y'(a) = \alpha$, the central difference

$$
\frac{w_1 - w_{-1}}{2h} = \alpha \quad\Rightarrow\quad w_{-1} = w_1 - 2h\alpha
$$

is substituted into the discrete equation at $x_0$, which keeps the system tridiagonal and second-order accurate.

---

# Properties

- Global method: all unknowns are solved at once; boundary conditions enter the system directly.
- Linear BVPs: one tridiagonal system, solved in $O(N)$ by the Thomas algorithm.
- Nonlinear BVPs: Newton's method with a tridiagonal Jacobian, $O(N)$ per iteration, quadratic convergence.
- Central differences: global error $O(h^2)$; Richardson extrapolation raises it to $O(h^4)$ and $O(h^6)$.
- Requires $h < 2/L$ ($L = \max|p|$ or a bound on $|f_{y'}|$) for diagonal dominance and a unique discrete solution.
- Remains accurate for problems that are ill-conditioned for shooting.

---

# Example

## Linear Finite Differences

Solve the linear BVP of `theory_bvp.md`:

$$
y'' = -\frac{2}{x}\,y' + \frac{2}{x^2}\,y + \frac{\sin(\ln x)}{x^2}, \qquad 1 \le x \le 2, \qquad y(1) = 1, \quad y(2) = 2
$$

with $h = 0.1$ ($N = 10$, 9 unknowns).

**Step-size condition.** $L = \max_{[1,2]} |p(x)| = \max |{-2/x}| = 2$, so $h < 2/L = 1$: the system has a unique solution and is diagonally dominant.

**First equation** ($x_1 = 1.1$): $p_1 = -1.8181818$, $q_1 = 1.6528926$, $r_1 = 0.0786495$, so

$$
2.01652893\, w_1 - 1.09090909\, w_2 = -h^2 r_1 + \left(1 + \tfrac{h}{2}p_1\right)\alpha = 0.90830441
$$

**Table.**

| $x_i$ | $w_i$ | $y(x_i)$ | $\lvert y(x_i) - w_i \rvert$ |
|---|---|---|---|
| 1.0 | 1.00000000 | 1.00000000 | 0 |
| 1.1 | 1.09260052 | 1.09262930 | $2.88 \times 10^{-5}$ |
| 1.2 | 1.18704313 | 1.18708484 | $4.17 \times 10^{-5}$ |
| 1.3 | 1.28333687 | 1.28338236 | $4.55 \times 10^{-5}$ |
| 1.4 | 1.38140205 | 1.38144595 | $4.39 \times 10^{-5}$ |
| 1.5 | 1.48112026 | 1.48115942 | $3.92 \times 10^{-5}$ |
| 1.6 | 1.58235990 | 1.58239246 | $3.26 \times 10^{-5}$ |
| 1.7 | 1.68498902 | 1.68501396 | $2.49 \times 10^{-5}$ |
| 1.8 | 1.78888175 | 1.78889853 | $1.68 \times 10^{-5}$ |
| 1.9 | 1.89392110 | 1.89392951 | $8.41 \times 10^{-6}$ |
| 2.0 | 2.00000000 | 2.00000000 | 0 |

**Convergence.**

| $h$ | Max error | Ratio |
|---|---|---|
| 0.1 | $4.549 \times 10^{-5}$ | — |
| 0.05 | $1.142 \times 10^{-5}$ | 3.98 |
| 0.025 | $2.859 \times 10^{-6}$ | 4.00 |
| 0.0125 | $7.156 \times 10^{-7}$ | 4.00 |

Ratios ≈ 4 = $2^2$: second order.

**Richardson extrapolation** with $h = 0.1, 0.05, 0.025$:

| | Max error on the mesh |
|---|---|
| $w(h)$ | $4.55 \times 10^{-5}$ |
| $\text{Ext}_1$ | $6.79 \times 10^{-8}$ |
| $\text{Ext}_2$ | $4.30 \times 10^{-9}$ |
| $\text{Ext}_3$ | $6.26 \times 10^{-11}$ |

| $x_i$ | $w_i(0.1)$ | $\text{Ext}_3$ | $y(x_i)$ |
|---|---|---|---|
| 1.2 | 1.1870431288 | 1.1870848404 | 1.1870848405 |
| 1.5 | 1.4811202621 | 1.4811594170 | 1.4811594170 |
| 1.8 | 1.7888817462 | 1.7888985346 | 1.7888985346 |

Three solves at second order produce a result more accurate than shooting with RK4 at $h = 0.1$ ($1.34 \times 10^{-7}$).

## Nonlinear Finite Differences

Solve the nonlinear BVP of `theory_shooting.md`:

$$
y'' = \frac{1}{8}\left(32 + 2x^3 - y\,y'\right), \qquad 1 \le x \le 3, \qquad y(1) = 17, \quad y(3) = \frac{43}{3}
$$

with exact solution $y = x^2 + 16/x$, using $h = 0.1$ ($N = 20$, 19 unknowns) and the straight line between the boundary values as initial guess.

**Jacobian entries**, with $f_y = -y'/8$ and $f_{y'} = -y/8$:

$$
J_{i,i-1} = -1 + \frac{h}{16} w_i, \qquad J_{i,i} = 2 - \frac{h^2}{8} \cdot \frac{w_{i+1} - w_{i-1}}{2h}, \qquad J_{i,i+1} = -1 - \frac{h}{16} w_i
$$

**Newton iterations.**

| $k$ | $\lVert \mathbf{v}^{(k)} \rVert_\infty$ |
|---|---|
| 1 | $3.66 \times 10^{0}$ |
| 2 | $2.08 \times 10^{-1}$ |
| 3 | $4.31 \times 10^{-4}$ |
| 4 | $1.09 \times 10^{-9}$ |
| 5 | $9.26 \times 10^{-16}$ |

Quadratic convergence: the exponent of the correction roughly doubles each iteration.

**Solution** (every fourth mesh point):

| $x_i$ | $w_i$ | $y(x_i)$ | $\lvert y(x_i) - w_i \rvert$ |
|---|---|---|---|
| 1.0 | 17.00000000 | 17.00000000 | 0 |
| 1.4 | 13.38629656 | 13.38857143 | $2.27 \times 10^{-3}$ |
| 1.8 | 12.12652887 | 12.12888889 | $2.36 \times 10^{-3}$ |
| 2.2 | 12.11101980 | 12.11272727 | $1.71 \times 10^{-3}$ |
| 2.6 | 12.91301262 | 12.91384615 | $8.34 \times 10^{-4}$ |
| 3.0 | 14.33333333 | 14.33333333 | 0 |

**Convergence.**

| $h$ | Max error | Ratio |
|---|---|---|
| 0.2 | $9.952 \times 10^{-3}$ | — |
| 0.1 | $2.462 \times 10^{-3}$ | 4.04 |
| 0.05 | $6.138 \times 10^{-4}$ | 4.01 |
| 0.025 | $1.534 \times 10^{-4}$ | 4.00 |

Here $f_y = -y'/8$ changes sign on $[1, 3]$ (the exact $y'$ goes from $-14$ to $4.2$), so the hypotheses of the uniqueness theorem do not hold everywhere, yet the method converges without trouble: the conditions are sufficient, not necessary.

---

# Why the Finite Difference Method Matters

- It is the robust alternative to shooting: it solves the whole interval at once and does not suffer from growing modes.
- In BRUNO, it ties the `ode_bvp` module to existing modules:
  - the central differences of the numerical derivative module;
  - the tridiagonal / LU solvers of the linear algebra module (or `scipy.linalg.solve_banded`);
  - Newton's method from the nonlinear equations module, now for a system with a tridiagonal Jacobian.
- The constructor can derive $p$, $q$, $r$ (linear case) or $f_y$, $f_{y'}$ (nonlinear case) symbolically from the user's $f(x, y, y')$, so the user only enters one function.
- The validator can evaluate $\max|p(x)|$ on the mesh and require $h < 2/L$ for the linear method, and require $N \ge 2$, a positive tolerance and an iteration limit for the nonlinear one.
- Richardson extrapolation is a cheap optional post-processing step that the executor can offer, reusing the same solver for $h$, $h/2$ and $h/4$.

---

# Sources

- Burden, R. L., Faires, J. D., & Burden, A. M. (2016). *Numerical Analysis* (10th ed.). Cengage Learning. Sections 11.3 (Finite-Difference Methods for Linear Problems) and 11.4 (Finite-Difference Methods for Nonlinear Problems).
- LeVeque, R. J. (2007). *Finite Difference Methods for Ordinary and Partial Differential Equations*. SIAM. Chapter 2: Steady States and Boundary Value Problems.
- Ascher, U. M., Mattheij, R. M. M., & Russell, R. D. (1995). *Numerical Solution of Boundary Value Problems for Ordinary Differential Equations*. SIAM. Chapter 5: Finite Difference Methods.
- Chapra, S. C., & Canale, R. P. (2015). *Numerical Methods for Engineers* (7th ed.). McGraw-Hill. Section 27.1.
