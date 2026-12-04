"""Dated, continuously compounded zero quotes; log-discount interpolation."""
from dataclasses import dataclass
from decimal import Decimal
from bisect import bisect_left
from datetime import date
from functools import lru_cache

from .dates import parse_date, year_fraction
from .numeric import ONE, ZERO, decimal, precise


@dataclass(frozen=True)
class ZeroCurve:
    as_of: date
    nodes: tuple
    max_age_days: int = 7

    def __post_init__(self):
        object.__setattr__(self, "as_of", parse_date(self.as_of))
        nodes = tuple((parse_date(d), decimal(r, "zero rate")) for d, r in self.nodes)
        if not 1 <= len(nodes) <= 2000:
            raise ValueError("Curve requires 1-2000 nodes")
        if any(d <= self.as_of or not -2 <= r <= 2 for d, r in nodes):
            raise ValueError("Curve nodes must follow as_of; zero rates must be in [-2, 2]")
        if any(nodes[i][0] >= nodes[i+1][0] for i in range(len(nodes)-1)):
            raise ValueError("Curve nodes must be strictly increasing without duplicates")
        if type(self.max_age_days) is not int or not 0 <= self.max_age_days <= 36600:
            raise ValueError("max_age_days must be an integer in [0, 36600]")
        object.__setattr__(self, "nodes", nodes)

    @classmethod
    def from_dict(cls, value):
        if not isinstance(value, dict) or set(value) - {"as_of", "nodes", "max_age_days"}:
            raise ValueError("Invalid curve fields")
        try:
            return cls(**value)
        except TypeError as exc:
            raise ValueError(f"Invalid curve: {exc}") from None

    def validate_settlement(self, settlement):
        if not self.as_of <= settlement <= self.nodes[-1][0]:
            raise ValueError("Settlement must be within the curve range")
        if (settlement - self.as_of).days > self.max_age_days:
            raise ValueError("Stale curve: settlement exceeds max_age_days")

    @lru_cache(maxsize=32768)
    @precise
    def log_discount(self, target):
        if not self.as_of <= target <= self.nodes[-1][0]:
            raise ValueError("Curve extrapolation is disabled; supply longer-dated nodes")
        if target == self.as_of:
            return ZERO
        dates = [d for d, _ in self.nodes]
        index = bisect_left(dates, target)
        right_date, right_rate = self.nodes[index]
        right = -right_rate * year_fraction(self.as_of, right_date, "ACT/365F")
        if index == 0:
            left_date, left = self.as_of, ZERO
        else:
            left_date, left_rate = self.nodes[index - 1]
            left = -left_rate * year_fraction(self.as_of, left_date, "ACT/365F")
        weight = Decimal((target - left_date).days) / (right_date - left_date).days
        return left + weight * (right - left)

    @precise
    def discount(self, settlement, payment):
        self.validate_settlement(settlement)
        if payment < settlement:
            raise ValueError("Cannot discount a payment before settlement")
        return (self.log_discount(payment) - self.log_discount(settlement)).exp()

    @precise
    def shifted(self, shift):
        shift = decimal(shift, "curve shift")
        return ZeroCurve(self.as_of, tuple((d, r + shift) for d, r in self.nodes), self.max_age_days)
