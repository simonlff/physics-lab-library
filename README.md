# uncertanty-propagation

**Uncertainty propagation for lab courses that handles correlations correctly.**

`uncertanty-propagation` is a small Python library for analysing lab data. Values carry their uncertainty through any arithmetic, and the result's uncertainty follows Gaussian error propagation with respect to the independent inputs $x_i$:

$$
\Delta f = \sqrt{\sum_i \left( \frac{\partial f}{\partial x_i}\, \Delta x_i \right)^2 }
$$

The partial derivatives are computed automatically with **forward-mode automatic differentiation**: every value carries its derivatives with respect to all inputs. As a result, correlations are handled correctly, even when the same quantity appears more than once in a calculation.

```python
from scalar import Scalar

x = Scalar(2.0, "x").setError(0.1)

x - x   # Scalar(x - x: 0 ± 0)      naive propagation: ± 0.141
x + x   # Scalar(x + x: 4 ± 0.2)    naive propagation: ± 0.141
```

## Background

`uncertanty-propagation` was written for **PAP 2** (Physikalisches Anfängerpraktikum 2) at **Heidelberg University**.

The first version applied the textbook formula at every step and treated all contributions as independent. That breaks as soon as a variable appears more than once (see above). This was fixed by having every value remember its partial derivatives with respect to all original inputs, and pushing those derivatives through each operation with the chain rule. Only later was it realized that this is exactly forward-mode automatic differentiation: dual numbers had been reinvented along the way.

## Demo

[`demo.ipynb`](demo.ipynb) walks through every feature with executed examples. It also explains how the propagation works internally and compares the options of `mean()`.

---

## Part 1 — The mathematical core: `Scalar` & `Vector`

### `Scalar`

A single value with an uncertainty.

```python
from scalar import Scalar

x = Scalar(2.0, "x").setError(0.1)   # independent input variable
y = Scalar(3.0, "y").setError(0.2)
c = Scalar(4.0, "c")                 # exact constant (no error set)

x / (x + y)()        # Scalar(x / (x + y): 0.4 ± 0.02)
x ** y               # uncertain exponents are supported too
```

- Operators: `+`, `-`, `*`, `/`, `**`, unary `-`, with plain numbers on either side.
- Results get a readable name built from the expression. `obj()` wraps the name in parentheses, and `.setName()` replaces it.
- `.setError()` also works on intermediate results. It adds an independent contribution, such as a systematic error, in quadrature at any point in the calculation.
- `._rounded()` rounds the value and its uncertainty for lab reports: the uncertainty is rounded _up_ to 1 significant digit, or 2 if the leading digit is 1 or 2.

### `Vector`

An array of `Scalar`s with element-wise operations.

```python
import numpy as np
from vector import Vector, PROPAGATED, SEM, BOTH

v = Vector([1.0, 2.0, 3.0], "v").setError(0.1)                 # one error for all elements
w = Vector(np.array([4.0, 5.0, 6.0]), "w").setError([0.1, 0.2, 0.3])

v * w + 1            # element-wise, with broadcasting of length-1 / scalar operands
v.values(), v.errors()   # plain NumPy arrays for plotting and fitting
v.sum()              # Scalar
v.mean(BOTH)         # Scalar; options PROPAGATED (default), SEM, BOTH
```

---

## Part 2 — The lab layer: `Measurement` & `Series`

This part of the library is still a work in progress, and its API may still change.

### `Measurement`

A `Vector` with a **unit** and rounded output. Its main use case is $n$ repeated measurements of the same quantity.

```python
from scalar import Scalar
from measurement import Measurement, BOTH
import numpy as np

L = Measurement([0.500, 0.750, 1.000, 1.250], "L", "m").setError(0.002)
T = Measurement([1.42, 1.74, 2.01, 2.24], "T", "s").setError(0.02)

g = (L * Scalar(4 * np.pi**2, "4π²") / T**2).setName("g")
# Measurement(g: [9.79 9.78 9.77 9.83] ± [0.28 0.23 0.2 0.18], [m / s**2])

g.mean(BOTH)
# Measurement(μg: [9.79] ± [0.12], [m / s**2])
```

- Units are combined symbolically (`V / A`, `m / s**2`, …).
- Adding quantities with different units prints a warning, and the result's unit becomes `Bad Unit`.
- `mean()` returns a length-1 `Measurement` that keeps the unit.

### `Series` and `Block` (planned)

- **`Series`**: $m$ measurements of different values, e.g. as a function of a control variable. Shape $(n, m)$.
- **`Block`**: $k$ related series. Shape $(n, m, k)$.

`series.py` currently only holds a placeholder.

### Planned

- Element-wise application of arbitrary functions (`sin`, `exp`, `log`, …) with automatic propagation.
- Plotting and table output directly from data objects.

A companion LaTeX/Typst helper is also planned. It would generate report boilerplate and embed formatted results from this library directly from a notebook. Nothing is implemented yet.

---

## Known limitations

- Only arithmetic operators are supported so far. There are no elementary functions yet.
- `Scalar * Vector`, with the `Scalar` on the **left**, raises a `TypeError`. Write `Vector * Scalar` instead.
- In `5 - m` or `5 / m`, with a plain number on the left, the `Measurement` loses its unit.
- An uncertain exponent prints a leftover debug message (`Full exp called!`).
- Rounded output can show floating-point artifacts, e.g. `0.013000000000000001`.

---

_[`demo.ipynb`](demo.ipynb) and this README were written with the help of generative AI._
