from __future__ import annotations

from scalar import Scalar
from typing import Callable, Self
from enum import Enum
from math import sqrt, floor, ceil, log10
import numpy as np


class MeanOptions(Enum):
    PROPAGATED = 1
    SEM = 2
    BOTH = 3


PROPAGATED = MeanOptions.PROPAGATED
SEM = MeanOptions.SEM
BOTH = MeanOptions.BOTH


class Vector:
    def __init__(
        self,
        items: (
            float
            | np.float64
            | Scalar
            | list[float]
            | list[Scalar]
            | np.ndarray[tuple[int], np.dtype[np.float64]]
        ),
        name: str | None = None,
    ):
        if isinstance(items, np.ndarray) and items.ndim != 1:
            raise ValueError(
                f"'items=np.ndarray' provided to constructor of {type(self).__name__}(name=\"{name}\") has to have 'ndim=1'. Provided ndarray has 'ndim={items.ndim}'."
            )

        _items = (
            list(items) if isinstance(items, list) or isinstance(items, np.ndarray) else [items]
        )
        self.items: list[Scalar] = [
            (
                item
                if isinstance(item, Scalar)
                else Scalar(item, f"{name}_{i}" if isinstance(name, str) else str(item))
            )
            for (i, item) in enumerate(_items)
        ]
        if len(_items) == 1:
            self.name: str = _items[0].name if isinstance(_items[0], Scalar) else str(_items[0])
        else:
            self.name = "vec"
        self.name = name if isinstance(name, str) else self.name
        self._hook: Callable[[Self, Vector, Self, str], None] = lambda self, other, out, op: None

    @classmethod
    def _new(cls, items: list[Scalar], name: str) -> Self:
        obj = cls.__new__(cls)
        obj.items = items
        obj.name = name
        obj._hook = lambda self, other, out, op: None
        return obj

    @classmethod
    def _flex_new(
        cls,
        items: (
            float
            | np.float64
            | Scalar
            | list[float]
            | list[Scalar]
            | np.ndarray[tuple[int], np.dtype[np.float64]]
        ),
        name: str | None = None,
    ):
        obj = cls.__new__(cls)
        if isinstance(items, np.ndarray) and items.ndim != 1:
            raise ValueError(
                f"'items=np.ndarray' provided to constructor of {cls.__name__}(name=\"{name}\") has to be 'ndim=1'. Provided ndarray has 'ndim={items.ndim}'."
            )
        _items = (
            list(items) if isinstance(items, list) or isinstance(items, np.ndarray) else [items]
        )
        obj.items = [
            (
                item
                if isinstance(item, Scalar)
                else Scalar(item, f"{name}_{i}" if isinstance(name, str) else str(item))
            )
            for (i, item) in enumerate(_items)
        ]
        if len(_items) == 1:
            obj.name = _items[0].name if isinstance(_items[0], Scalar) else str(_items[0])
        else:
            obj.name = "vec"
        obj.name = name if isinstance(name, str) else obj.name
        obj._hook = lambda self, other, out, op: None
        return obj

    def setError(
        self, error: float | np.float64 | list[float] | np.ndarray[tuple[int], np.dtype[np.float64]]
    ):
        if isinstance(error, np.ndarray) and error.ndim != 1:
            raise ValueError(
                f"'error=np.ndarray' provided to .setError() of {type(self).__name__}(name=\"{self.name}\") has to be 'ndim=1'. Provided ndarray has 'ndim={error.ndim}'."
            )
        _error = (
            list(error) if isinstance(error, list) or isinstance(error, np.ndarray) else [error]
        )
        if len(_error) == self.length():
            for i, e in zip(self.items, _error):
                i.setError(e)
        elif len(_error) == 1:
            for i in self.items:
                i.setError(_error[0])
        else:
            raise ValueError(
                f"Error must be of length 1 or same as Vector. Expected 1 or {self.length()}, got {len(_error)}."
            )
        return self

    def setName(self, name: str):
        self.name = name
        return self

    def broadcast(self, length: int):
        if self.length() == length:
            return self
        elif self.length() == 1:
            return self._new([self.items[0]] * length, self.name)
        else:
            raise ValueError(
                f'Self of length "{self.length()}" not broadcastable to length: "{length}". Own length must be "1" or "{length}".'
            )

    def length(self):
        return len(self)

    def values(self):
        return np.array([i.value for i in self.items], dtype=np.float64)

    def errors(self):
        return np.array([i.error for i in self.items], dtype=np.float64)

    def _rounded(self):
        out: list[tuple[float, float]] = []
        for i in self.items:
            out.append(i._rounded())
        return out

    def _value_repr(self):
        return f"[{" ".join([i._value_repr() for i in self.items])}]"

    def _error_repr(self):
        return f"[{" ".join([i._error_repr() for i in self.items])}]"

    def _name_repr(self):
        return [i._name_repr() for i in self.items]

    def __repr__(self):
        return f"Vector({self.name}: {self._value_repr()} ± {self._error_repr()})"

    def __len__(self):
        return len(self.items)

    def __iter__(self):
        yield from self.items

    def __getitem__(self, key):
        return self.items[key]

    def _rename_items(self, rename: Callable[[int, Scalar], str]):
        for i, item in enumerate(self.items):
            item.name = rename(i, item)
        return self

    def __call__(self):
        self.name = f"({self.name})"
        return self

    def __add__(self, other) -> Self:
        if not isinstance(other, Vector):
            other = self._flex_new(
                other, name=other.name if isinstance(other, Scalar) else str(other)
            )

        if self.length() >= other.length():
            out_value = [
                (s + o)() for (s, o) in zip(self.items, other.broadcast(self.length()).items)
            ]
        else:
            out_value = [
                (s + o)() for (s, o) in zip(self.broadcast(other.length()).items, other.items)
            ]
        out_name = f"{self.name} + {other.name}"
        out = self._new(out_value, out_name)
        self._hook(self, other, out, "+")
        return out

    def __radd__(self, other):
        if not isinstance(other, Vector):
            other = self._flex_new(
                other, name=other.name if isinstance(other, Scalar) else str(other)
            )

        out = self + other
        out.name = f"{other.name} + {self.name}"
        return out

    def __mul__(self, other):
        if not isinstance(other, Vector):
            other = self._flex_new(
                other, name=other.name if isinstance(other, Scalar) else str(other)
            )

        if self.length() >= other.length():
            out_value = [
                (s * o)() for (s, o) in zip(self.items, other.broadcast(self.length()).items)
            ]
        else:
            out_value = [
                (s * o)() for (s, o) in zip(self.broadcast(other.length()).items, other.items)
            ]

        out_name = f"{self.name} * {other.name}"
        out = self._new(out_value, out_name)
        self._hook(self, other, out, "*")
        return out

    def __rmul__(self, other):
        if not isinstance(other, Vector):
            other = self._flex_new(
                other, name=other.name if isinstance(other, Scalar) else str(other)
            )

        out = self * other
        out.name = f"{other.name} * {self.name}"
        return out

    def __neg__(self):
        out = self * (-1)
        out.name = f"- {self.name}"
        return out

    def __sub__(self, other):
        if not isinstance(other, Vector):
            other = self._flex_new(
                other, name=other.name if isinstance(other, Scalar) else str(other)
            )

        out = self + (-other)
        out.name = f"{self.name} - {other.name}"
        return out

    def __rsub__(self, other):
        if not isinstance(other, Vector):
            other = self._flex_new(
                other, name=other.name if isinstance(other, Scalar) else str(other)
            )

        out = other + (-self)
        out.name = f"{other.name} - {self.name}"
        return out

    def __truediv__(self, other):
        if not isinstance(other, Vector):
            other = self._flex_new(
                other, name=other.name if isinstance(other, Scalar) else str(other)
            )

        if self.length() >= other.length():
            out_value = [
                (s / o)() for (s, o) in zip(self.items, other.broadcast(self.length()).items)
            ]
        else:
            out_value = [
                (s / o)() for (s, o) in zip(self.broadcast(other.length()).items, other.items)
            ]

        out_name = f"{self.name} / {other.name}"
        out = self._new(out_value, out_name)
        self._hook(self, other, out, "/")
        return out

    def __rtruediv__(self, other):
        if not isinstance(other, Vector):
            other = self._flex_new(
                other, name=other.name if isinstance(other, Scalar) else str(other)
            )

        out = other / self
        out.name = f"{other.name} / {self.name}"
        return out

    def __pow__(self, other):
        if not isinstance(other, Vector):
            other = self._flex_new(
                other, name=other.name if isinstance(other, Scalar) else str(other)
            )

        if self.length() >= other.length():
            out_value = [
                (s**o)() for (s, o) in zip(self.items, other.broadcast(self.length()).items)
            ]
        else:
            out_value = [
                (s**o)() for (s, o) in zip(self.broadcast(other.length()).items, other.items)
            ]
        out_name = f"{self.name} ** {other.name}"
        out = self._new(out_value, out_name)
        self._hook(self, other, out, "**")
        return out

    def sum(self):
        out = sum(self.items)
        if isinstance(out, Scalar):
            return out.setName(f"Σ({self.name})")
        else:
            return Scalar(0, "Σ0")

    def mean(self, mean_options: MeanOptions = MeanOptions.PROPAGATED):
        match mean_options:
            case MeanOptions.PROPAGATED:
                return (self.sum() / self.length()).setName(f"μ{self.name}")
            case MeanOptions.SEM:
                mean = sum([i.value for i in self.items]) / self.length()
                stat = sqrt(
                    sum([(i.value - mean) ** 2 for i in self.items])
                    / (self.length() ** 2 - self.length())
                )
                out = self.sum() / self.length()
                out._dep = {}
                return out.setError(stat).setName(f"μ{self.name}")
            case MeanOptions.BOTH:
                mean = sum([i.value for i in self.items]) / self.length()
                stat = sqrt(
                    sum([(i.value - mean) ** 2 for i in self.items])
                    / (self.length() ** 2 - self.length())
                )
                return (self.sum() / self.length()).setError(stat).setName(f"μ{self.name}")

    __array_ufunc__ = None
