"""Validated immutable term sheets; rates are annual decimal fractions."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from .dates import BUSINESS_DAYS, DAY_COUNTS, parse_date
from .numeric import decimal, precise


@dataclass(frozen=True)
class Bond:
    id: str
    issue: date
    maturity: date
    face: Decimal = Decimal("100")
    coupon: Decimal = Decimal("0.08")
    frequency: int = 2
    coupon_day_count: str = "ACT/ACT-ICMA"
    yield_day_count: str = "ACT/ACT-ICMA"
    business_day: str = "unadjusted"
    end_of_month: bool = True
    first_coupon: date | None = None
    holidays: tuple = ()
    rate_steps: tuple = ()
    amortization: tuple = ()
    currency: str = "INR"

    @precise
    def __post_init__(self):
        if not isinstance(self.id, str) or not self.id.strip() or len(self.id) > 120:
            raise ValueError("Bond id must contain 1-120 characters")
        for field in ("issue", "maturity"):
            object.__setattr__(self, field, parse_date(getattr(self, field)))
        for field in ("face", "coupon"):
            object.__setattr__(self, field, decimal(getattr(self, field), field))
        if not self.issue < self.maturity or (self.maturity - self.issue).days > 36600:
            raise ValueError("Bond must have positive tenor, at most 100 years")
        if not Decimal("1e-12") <= self.face <= Decimal("1e15"):
            raise ValueError("Face must be between 1e-12 and 1e15")
        if not 0 <= self.coupon <= 2:
            raise ValueError("Coupon must be between 0 and 2 (0%-200%)")
        if type(self.frequency) is not int or self.frequency not in (1, 2, 4, 12):
            raise ValueError("Frequency must be 1, 2, 4 or 12")
        if self.coupon_day_count not in DAY_COUNTS or self.yield_day_count not in DAY_COUNTS:
            raise ValueError("Unsupported day-count convention")
        if self.business_day not in BUSINESS_DAYS or type(self.end_of_month) is not bool:
            raise ValueError("Invalid date-adjustment convention or end_of_month flag")
        if not isinstance(self.currency, str) or len(self.currency) != 3 or not self.currency.isalpha():
            raise ValueError("Currency must be a three-letter label; no FX conversion is performed")
        if self.first_coupon is not None:
            object.__setattr__(self, "first_coupon", parse_date(self.first_coupon))
            if not self.issue < self.first_coupon <= self.maturity:
                raise ValueError("First coupon must be after issue and no later than maturity")
        if len(self.holidays) > 10000:
            raise ValueError("At most 10000 holiday dates are supported")
        object.__setattr__(self, "holidays", tuple(sorted(set(map(parse_date, self.holidays)))))
        for name in ("rate_steps", "amortization"):
            entries = tuple((parse_date(d), decimal(v, name)) for d, v in getattr(self, name))
            if len(entries) > 1201 or len({d for d, _ in entries}) != len(entries):
                raise ValueError(f"{name}: too many entries or duplicate dates")
            if any(not self.issue <= d <= self.maturity for d, _ in entries):
                raise ValueError(f"{name}: dates must lie within the bond tenor")
            object.__setattr__(self, name, tuple(sorted(entries)))
        if any(not 0 <= v <= 2 for _, v in self.rate_steps):
            raise ValueError("Step coupons must be between 0 and 2")
        if any(v <= 0 for _, v in self.amortization) or sum((v for _, v in self.amortization), Decimal(0)) > self.face:
            raise ValueError("Amortization must be positive and total no more than face")

    @classmethod
    def from_dict(cls, record):
        if not isinstance(record, dict):
            raise ValueError("Bond must be a JSON object")
        unknown = set(record) - set(cls.__dataclass_fields__)
        if unknown:
            raise ValueError(f"Unknown bond fields: {', '.join(sorted(unknown))}")
        try:
            return cls(**record)
        except (TypeError, KeyError) as exc:
            raise ValueError(f"Invalid term sheet: {exc}") from None
