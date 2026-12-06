---

# Shooting Method — Theory

---

# **Table of Contents**

- [Overview](#overview)
- [Mathematical Foundations](#mathematical-foundations)
  - [The Shooting Function](#the-shooting-function)
  - [Linear Shooting by Superposition](#linear-shooting-by-superposition)
  - [Nonlinear Shooting as Root Finding](#nonlinear-shooting-as-root-finding)
- [Linear Shooting](#linear-shooting)
- [Nonlinear Shooting](#nonlinear-shooting)
  - [Secant Iteration](#secant-iteration)
  - [Newton Iteration and the Variational Equation](#newton-iteration-and-the-variational-equation)
  - [Algorithm](#algorithm)
- [Error Analysis](#error-analysis)
- [Limitations](#limitations)
- [Properties](#properties)
- [Example](#example)
- [Why the Shooting Method Matters](#why-the-shooting-method-matters)
- [Sources](#sources)

---

# Overview

Consider the two-point boundary value problem

$$
y'' = f(x, y, y'), \qquad a \le x \le b, \qquad y(a) = \alpha, \quad y(b) = \beta
$$

The only thing that prevents solving it as an initial value problem is the unknown slope $y'(a)$ (see `theory_bvp.md`). The **shooting method** guesses that slope, solves the resulting IVP with a standard IVP method, and corrects the guess until the solution "hits" the target value $\beta$ at $x = b$, like adjusting the angle of a cannon until the shot lands on the target.

Every evaluation of the method is an IVP solve, so shooting inherits the accuracy of the IVP solver (RK4 in BRUNO, `docs/theory/ode_ivp/theory_rk4.md`) and reuses all of its machinery.

---

# Mathematical Foundations

## The Shooting Function

For a given slope $t$, let $y(x; t)$ be the solution of the IVP

$$
y'' = f(x, y, y'), \qquad y(a) = \alpha, \qquad y'(a) = t
$$

written as the first-order system $u_1 = y$, $u_2 = y'$:

$$
u_1' = u_2, \qquad u_2' = f(x, u_1, u_2), \qquad u_1(a) = \alpha, \quad u_2(a) = t
$$

The BVP is solved when $t$ is a root of the **shooting function**

$$
\phi(t) = y(b; t) - \beta
$$

Shooting replaces a differential problem on $[a, b]$ by a **scalar equation** $\phi(t) = 0$, whose every evaluation requires one IVP solve.

## Linear Shooting by Superposition

For a linear BVP

$$
y'' = p(x)\,y' + q(x)\,y + r(x), \qquad y(a) = \alpha, \quad y(b) = \beta
$$

$y(x; t)$ depends **linearly** on $t$. Let $u$ and $v$ solve the two IVPs

$$
\begin{aligned}
u'' &= p(x)\,u' + q(x)\,u + r(x), & u(a) &= \alpha, & u'(a) &= 0 \\
v'' &= p(x)\,v' + q(x)\,v, & v(a) &= 0, & v'(a) &= 1
\end{aligned}
$$

Then $y(x; t) = u(x) + t\,v(x)$ satisfies the equation, $y(a) = \alpha$ and $y'(a) = t$. Requiring $y(b; t) = \beta$ gives

$$
t^* = \frac{\beta - u(b)}{v(b)}, \qquad y(x) = u(x) + \frac{\beta - u(b)}{v(b)}\, v(x)
$$

No iteration is needed: **two IVPs and one division** solve the BVP. The method requires $v(b) \neq 0$; under the uniqueness condition $q(x) > 0$ this always holds.

## Nonlinear Shooting as Root Finding

For nonlinear $f$, $\phi(t)$ is a nonlinear function of $t$ and must be solved iteratively. Any scalar root finder from the nonlinear equations module applies; the two standard choices are:

| Iteration | Needs | Convergence | IVPs per iteration |
|---|---|---|---|
| Secant | two starting values $t_0, t_1$ | superlinear, order $\approx 1.618$ | one system of size 2 |
| Newton | $\phi'(t)$ via the variational equation | quadratic | one system of size 4 |

---

# Linear Shooting

$$
\boxed{
\begin{aligned}
&\text{Solve } u'' = p u' + q u + r,\; u(a) = \alpha,\; u'(a) = 0 \\
&\text{Solve } v'' = p v' + q v,\; v(a) = 0,\; v'(a) = 1 \\
&w_i = u_i + \frac{\beta - u_N}{v_N}\, v_i, \qquad i = 0, \dots, N
\end{aligned}
}
$$

**Input:** $p, q, r$, endpoints $a, b$, boundary values $\alpha, \beta$, number of steps $N$.
**Output:** approximations $w_i \approx y(x_i)$ and the slope $t^* \approx y'(a)$.

```
x ← mesh of N + 1 points on [a, b]
U ← rk_solve( (u1, u2)' = (u2, p·u2 + q·u1 + r),  x, (α, 0) )
V ← rk_solve( (v1, v2)' = (v2, p·v2 + q·v1),      x, (0, 1) )
if V[N].v1 = 0:  stop — the BVP has no unique solution
t* ← (β − U[N].u1) / V[N].v1
w  ← U.u1 + t* · V.v1
return (x, w, t*)
```

Both IVPs share the mesh, so they can also be integrated as a single system of four equations.

---

# Nonlinear Shooting

## Secant Iteration

Starting from two guesses $t_0, t_1$:

$$
t_{k} = t_{k-1} - \phi(t_{k-1})\,\frac{t_{k-1} - t_{k-2}}{\phi(t_{k-1}) - \phi(t_{k-2})}, \qquad k = 2, 3, \dots
$$

Reasonable starting values come from the straight line between the boundary conditions and a first correction:

$$
t_0 = \frac{\beta - \alpha}{b - a}, \qquad t_1 = t_0 + \frac{\beta - y(b; t_0)}{b - a}
$$

## Newton Iteration and the Variational Equation

Newton's method

$$
t_{k+1} = t_k - \frac{\phi(t_k)}{\phi'(t_k)}
$$

needs $\phi'(t) = \partial y(b; t)/\partial t$. Define the **sensitivity** $z(x; t) = \partial y(x; t)/\partial t$. Differentiating the IVP with respect to $t$ gives the **variational equation**

$$
z'' = \frac{\partial f}{\partial y}(x, y, y')\, z + \frac{\partial f}{\partial y'}(x, y, y')\, z', \qquad z(a) = 0, \quad z'(a) = 1
$$

and then $\phi'(t) = z(b; t)$. The variational equation depends on $y$, so both are integrated **together** as one system of four equations:

$$
\begin{aligned}
u_1' &= u_2, & u_1(a) &= \alpha \\
u_2' &= f(x, u_1, u_2), & u_2(a) &= t \\
u_3' &= u_4, & u_3(a) &= 0 \\
u_4' &= f_y(x, u_1, u_2)\, u_3 + f_{y'}(x, u_1, u_2)\, u_4, & u_4(a) &= 1
\end{aligned}
$$

Each Newton step then costs one RK4 solve of this system, giving both $\phi(t_k) = u_1(b) - \beta$ and $\phi'(t_k) = u_3(b)$.

The partial derivatives $f_y$ and $f_{y'}$ are exact if computed symbolically (sympy); replacing them by finite differences in $t$ turns Newton into a secant-like method.

## Algorithm

**Input:** $f$ (and $f_y$, $f_{y'}$ for Newton), $a, b, \alpha, \beta$, $N$, tolerance $\text{TOL}$, maximum iterations $M$.
**Output:** $w_i \approx y(x_i)$, $t^* \approx y'(a)$ and the iteration history.

```
x ← mesh of N + 1 points on [a, b]
t ← (β − α) / (b − a)
for k = 1, ..., M:
    U ← rk_solve(extended system with u2(a) = t,  x, (α, t, 0, 1))
    φ  ← U[N].u1 − β
    record (k, t, φ)
    if |φ| < TOL:  return (x, U.u1, t, history)
    t ← t − φ / U[N].u3                      # Newton step
stop — maximum number of iterations exceeded
```

The secant version replaces the extended system by the two-equation system and the Newton step by the secant update.

---

# Error Analysis

The error of a shooting solution has two sources:

1. **The IVP solver.** With RK4 and step $h$, each IVP is computed with global error $O(h^4)$.
2. **The root finder.** The iteration stops when $|\phi(t_k)| < \text{TOL}$, which leaves an error of order $\text{TOL}$ in the right boundary value.

For linear shooting, the computed solution is $w = u + t^* v$, so the RK4 errors in $u$ and $v$ are **amplified** by $|t^*|$ and by the size of $u$ and $v$ themselves. As long as $u$ and $v$ stay moderate, the method keeps the full order:

$$
\max_i |y(x_i) - w_i| = O(h^4)
$$

When $u$ and $v$ grow very large, the amplification dominates (see **Limitations**).

---

# Limitations

- **Ill-conditioning.** If the equation has a rapidly growing mode, $u$ and $v$ become huge and $w = u + t^* v$ is obtained by cancellation. For $y'' = \lambda^2 y$, $y(0) = 1$, $y(1) = e^{-\lambda}$, shooting loses all accuracy around $\lambda = 40$ (see `theory_bvp.md`, **Conditioning**). Finite differences do not suffer from this.
- **No root or several roots.** $\phi(t) = 0$ may have no solution (the BVP has none) or several (the BVP is not unique); the iteration then diverges or converges to an arbitrary one, depending on the starting guess.
- **Blow-up for bad guesses.** For nonlinear problems, a poor $t$ can make the IVP blow up before reaching $x = b$, so $\phi(t)$ is not even defined. The divergence detection of the IVP solver reports this.
- **Multiple shooting.** Splitting $[a, b]$ into subintervals, shooting on each and matching values and slopes at the junctions removes most of these issues, at the cost of solving a larger nonlinear system.

---

# Properties

- Reduces the BVP to IVPs: reuses an IVP solver (RK4 in BRUNO).
- Linear case: two IVPs, no iteration, exact up to the IVP error.
- Nonlinear case: scalar root finding on $t = y'(a)$; secant needs only $f$, Newton also needs $f_y$ and $f_{y'}$.
- Inherits the order of the IVP solver: $O(h^4)$ with RK4.
- Returns the missing initial slope $y'(a)$ as a by-product.
- Unreliable for problems with strongly growing modes (ill-conditioning).

---

# Example

## Linear Shooting

Solve

$$
y'' = -\frac{2}{x}\,y' + \frac{2}{x^2}\,y + \frac{\sin(\ln x)}{x^2}, \qquad 1 \le x \le 2, \qquad y(1) = 1, \quad y(2) = 2
$$

with RK4 and $h = 0.1$ ($N = 10$). The exact solution is given in `theory_bvp.md`.

**Shooting parameter.** RK4 gives $u(2) = u_{10} = 1.46472815$ and $v(2) = v_{10} = 0.58332538$, so

$$
t^* = \frac{2 - 1.46472815}{0.58332538} = 0.91762140
$$

compared with the exact slope $y'(1) = 0.91762104$.

**Table.**

| $x_i$ | $u_i$ | $v_i$ | $w_i = u_i + t^* v_i$ | $y(x_i)$ | $\lvert y(x_i) - w_i \rvert$ |
|---|---|---|---|---|---|
| 1.0 | 1.00000000 | 0.00000000 | 1.00000000 | 1.00000000 | 0 |
| 1.1 | 1.00896058 | 0.09117986 | 1.09262916 | 1.09262930 | $1.34 \times 10^{-7}$ |
| 1.2 | 1.03245472 | 0.16851175 | 1.18708471 | 1.18708484 | $1.34 \times 10^{-7}$ |
| 1.3 | 1.06674375 | 0.23608704 | 1.28338227 | 1.28338236 | $9.78 \times 10^{-8}$ |
| 1.4 | 1.10928795 | 0.29659067 | 1.38144589 | 1.38144595 | $6.02 \times 10^{-8}$ |
| 1.5 | 1.15830000 | 0.35184379 | 1.48115939 | 1.48115942 | $3.06 \times 10^{-8}$ |
| 1.6 | 1.21248371 | 0.40311695 | 1.58239245 | 1.58239246 | $1.08 \times 10^{-8}$ |
| 1.7 | 1.27087454 | 0.45131840 | 1.68501396 | 1.68501396 | $5.44 \times 10^{-10}$ |
| 1.8 | 1.33273851 | 0.49711137 | 1.78889854 | 1.78889853 | $5.05 \times 10^{-9}$ |
| 1.9 | 1.39750618 | 0.54098928 | 1.89392951 | 1.89392951 | $4.41 \times 10^{-9}$ |
| 2.0 | 1.46472815 | 0.58332538 | 2.00000000 | 2.00000000 | 0 |

**Convergence.**

| $h$ | Max error | Ratio |
|---|---|---|
| 0.1 | $1.343 \times 10^{-7}$ | — |
| 0.05 | $7.736 \times 10^{-9}$ | 17.4 |
| 0.025 | $4.483 \times 10^{-10}$ | 17.3 |

Ratios close to $2^4 = 16$: the method inherits the fourth order of RK4.

## Nonlinear Shooting

Solve

$$
y'' = \frac{1}{8}\left(32 + 2x^3 - y\,y'\right), \qquad 1 \le x \le 3, \qquad y(1) = 17, \quad y(3) = \frac{43}{3}
$$

whose exact solution is $y(x) = x^2 + 16/x$, with $y'(1) = -14$. Use RK4 with $h = 0.1$ ($N = 20$).

**Partial derivatives** for the variational equation:

$$
f_y = -\frac{y'}{8}, \qquad f_{y'} = -\frac{y}{8}
$$

**Newton iteration**, starting from $t_0 = (43/3 - 17)/(3 - 1) = -1.3333$:

| $k$ | $t_k$ | $y(3; t_k)$ | $\phi(t_k)$ | $\phi'(t_k) = z(3; t_k)$ |
|---|---|---|---|---|
| 0 | −1.3333333333 | 20.4792024593 | $6.15 \times 10^{0}$ | 0.410155 |
| 1 | −16.3175826768 | 12.9056281461 | $-1.43 \times 10^{0}$ | 0.646360 |
| 2 | −14.1087451417 | 14.2693694419 | $-6.40 \times 10^{-2}$ | 0.590467 |
| 3 | −14.0004175912 | 14.3332006327 | $-1.33 \times 10^{-4}$ | 0.588022 |
| 4 | −14.0001919180 | 14.3333333328 | $-5.72 \times 10^{-10}$ | 0.588017 |
| 5 | −14.0001919171 | 14.3333333333 | $3.55 \times 10^{-15}$ | 0.588017 |

The number of correct digits roughly doubles from one iteration to the next (quadratic convergence). The limit $t^* = -14.00019$ differs from the exact slope $-14$ by the RK4 discretization error, not by the iteration.

**Secant iteration**, from $t_0 = -1.3333$ and $t_1 = t_0 + (\beta - y(3; t_0))/2 = -4.4063$:

| $k$ | $t_k$ | $\phi(t_k)$ |
|---|---|---|
| 0 | −1.3333333333 | $6.15 \times 10^{0}$ |
| 1 | −4.4062678963 | $4.84 \times 10^{0}$ |
| 2 | −15.8120064633 | $-1.10 \times 10^{0}$ |
| 3 | −13.6933813579 | $1.79 \times 10^{-1}$ |
| 4 | −13.9893729881 | $6.36 \times 10^{-3}$ |
| 5 | −14.0002550793 | $-3.71 \times 10^{-5}$ |
| 6 | −14.0001919040 | $7.67 \times 10^{-9}$ |
| 7 | −14.0001919171 | $3.55 \times 10^{-15}$ |

The secant method needs two more iterations than Newton, but each iteration solves a system of two equations instead of four and does not need $f_y$ or $f_{y'}$.

**Solution** (every fourth mesh point):

| $x_i$ | $w_i$ | $y(x_i)$ | $\lvert y(x_i) - w_i \rvert$ |
|---|---|---|---|
| 1.0 | 17.00000000 | 17.00000000 | 0 |
| 1.4 | 13.38863181 | 13.38857143 | $6.04 \times 10^{-5}$ |
| 1.8 | 12.12892814 | 12.12888889 | $3.93 \times 10^{-5}$ |
| 2.2 | 12.11274753 | 12.11272727 | $2.03 \times 10^{-5}$ |
| 2.6 | 12.91385378 | 12.91384615 | $7.63 \times 10^{-6}$ |
| 3.0 | 14.33333333 | 14.33333333 | 0 |

---

# Why the Shooting Method Matters

- It shows how a BVP can be solved **entirely with IVP tools**: the boundary condition at $x = b$ becomes a scalar equation for the missing initial value.
- In BRUNO, the `ode_bvp` executor can be built from existing pieces:
  - the pure `rk_solve` function of `ode_ivp`, applied to a system of 2 or 4 equations;
  - the secant and Newton iterations already studied in the nonlinear equations module.
- The constructor can obtain $f_y$ and $f_{y'}$ symbolically with sympy, so the Newton variant needs no extra input from the user.
- The linear variant needs no tolerance or iteration limit; the nonlinear one does, and the validator should require them.
- The iteration history $(k, t_k, \phi(t_k))$ is a natural table for the Renderer, and $t^* \approx y'(a)$ is a useful scalar result.
- For ill-conditioned problems the executor should detect very large intermediate values and recommend finite differences.

---

# Sources

- Burden, R. L., Faires, J. D., & Burden, A. M. (2016). *Numerical Analysis* (10th ed.). Cengage Learning. Sections 11.1 (The Linear Shooting Method) and 11.2 (The Shooting Method for Nonlinear Problems).
- Ascher, U. M., Mattheij, R. M. M., & Russell, R. D. (1995). *Numerical Solution of Boundary Value Problems for Ordinary Differential Equations*. SIAM. Chapter 4: Initial Value Methods.
- Stoer, J., & Bulirsch, R. (2002). *Introduction to Numerical Analysis* (3rd ed.). Springer. Sections 7.3.1–7.3.5 (Simple and Multiple Shooting).
- Keller, H. B. (1968). *Numerical Methods for Two-Point Boundary-Value Problems*. Blaisdell.
- Chapra, S. C., & Canale, R. P. (2015). *Numerical Methods for Engineers* (7th ed.). McGraw-Hill. Section 27.1.
