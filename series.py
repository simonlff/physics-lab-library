from measurement import Measurement, BOTH, PROPAGATED, SEM
from vector import Vector

"""
- store list of measurements that can be operated on in parallel. 
 (simple for loop implementation for oprations)
- have method that turns list of measurement into vector/one measurement of means.
- methods for creating latex table snippets?
- no dpendend blocks yet.
"""


class Series:
    def __init__(self, data: list[Measurement | float], name: str | None = None):
        self.name = name
