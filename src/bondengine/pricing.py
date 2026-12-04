"""Discounted cash-flow pricing, analytical risk and bracketed inverse pricing."""
from dataclasses import dataclass
from decimal import Decimal
from functools import lru_cache

from .dates import parse_date, year_fraction
from .numeric import ONE, ZERO, decimal, precise
from .schedule import accrued_interest, build_schedule

BP = Decimal("0.0001")


@dataclass(frozen=True)
class Valuation:
    bond_id: str
    settlement: object
    currency: str
    method: str
    dirty_amount: Decimal
    clean_amount: Decimal
    accrued_amount: Decimal
    dirty_per_100: Decimal
    clean_per_100: Decimal
    accrued_per_100: Decimal
    macaulay_duration: Decimal
    modified_duration: Decimal
    convexity: Decimal
    dv01_amount: Decimal
    yield_price_elasticity: Decimal | None
    cashflows: tuple


@lru_cache(maxsize=8192)
@precise
def prepared(bond, settlement):
    settlement = parse_date(settlement)
    if settlement < bond.issue:
        raise ValueError("Settlement cannot precede issue")
    schedule = build_schedule(bond)
    flows = tuple((f, year_fraction(settlement, f.payment, bond.yield_day_count,
                                  schedule.references, bond.frequency))
                  for f in schedule.flows if f.payment > settlement and f.amount > 0)
    if any(t <= 0 for _, t in flows):
        raise ValueError("Selected yield day count produces nonpositive payment time")
    return flows


@lru_cache(maxsize=65536)
@precise
def discount_factor(yield_rate, frequency, time):
    base = ONE + yield_rate / frequency
    if base <= 0:
        raise ValueError("Yield must be strictly greater than -frequency")
    exponent = -frequency * time
    if exponent == exponent.to_integral_value():
        return base ** int(exponent)
    return (log_base(base) * exponent).exp()


@lru_cache(maxsize=8192)
@precise
def log_base(base):
    # One logarithm per yield/frequency instead of one per dated payment.
    return base.ln()


@precise
def price(bond, settlement, yield_rate=None, curve=None):
    settlement = parse_date(settlement)
    if (yield_rate is None) == (curve is None):
        raise ValueError("Specify exactly one of yield_rate or curve")
    rate = decimal(yield_rate, "yield") if curve is None else None
    if rate is not None and not -bond.frequency < rate <= Decimal("1e6"):
        raise ValueError("Yield must exceed -frequency and be <= 1e6")
    if curve is not None:
        curve.validate_settlement(settlement)
    flows = prepared(bond, settlement)
    dirty = weighted = first = second = ZERO
    details = []
    for flow, time in flows:
        df = discount_factor(rate, bond.frequency, time) if curve is None else curve.discount(settlement, flow.payment)
        pv = flow.amount * df
        if curve is None:
            base = ONE + rate / bond.frequency
            sensitivity = time / base
            curvature = time * (time + ONE / bond.frequency) / (base * base)
        else:
            # Risk is with respect to a parallel shift of continuous zero rates.
            time = year_fraction(settlement, flow.payment, "ACT/365F")
            sensitivity, curvature = time, time * time
        dirty += pv
        weighted += time * pv
        first += sensitivity * pv
        second += curvature * pv
        details.append((flow, time, df, pv))
    accrued = accrued_interest(bond, settlement)
    scale = Decimal(100) / bond.face
    duration = first / dirty if dirty else ZERO
    return Valuation(bond.id, settlement, bond.currency,
                     "periodic_yield" if curve is None else "continuous_zero_curve",
                     dirty, dirty - accrued, accrued, dirty * scale,
                     (dirty - accrued) * scale, accrued * scale,
                     weighted / dirty if dirty else ZERO, duration,
                     second / dirty if dirty else ZERO, first * BP,
                     -rate * duration if rate is not None and dirty else None,
                     tuple(details))


@precise
def dirty_only(bond, settlement, rate):
    rate = decimal(rate, "yield")
    if not -bond.frequency < rate <= Decimal("1e6"):
        raise ValueError("Yield outside supported range")
    return sum((flow.amount * discount_factor(rate, bond.frequency, t)
                for flow, t in prepared(bond, parse_date(settlement))), ZERO)


@precise
def yield_to_maturity(bond, settlement, clean_per_100, tolerance="1e-20", max_iterations=240):
    settlement = parse_date(settlement)
    if not prepared(bond, settlement):
        raise ValueError("No remaining cash flows; yield is undefined")
    tolerance = decimal(tolerance, "tolerance")
    if not Decimal("1e-30") <= tolerance <= Decimal("1e-4"):
        raise ValueError("Tolerance must lie in [1e-30, 1e-4]")
    if type(max_iterations) is not int or not 1 <= max_iterations <= 1000:
        raise ValueError("max_iterations must be in [1, 1000]")
    target = decimal(clean_per_100, "clean price") * bond.face / 100 + accrued_interest(bond, settlement)
    if target <= 0:
        raise ValueError("Target dirty price must be positive")
    low, high = -Decimal(bond.frequency) + Decimal("1e-12"), ONE
    if dirty_only(bond, settlement, low) < target:
        raise ValueError("Target requires a yield too close to the singular lower bound")
    while dirty_only(bond, settlement, high) > target and high < Decimal("1e6"):
        high = min(high * 2, Decimal("1e6"))
    if dirty_only(bond, settlement, high) > target:
        raise ValueError("Cannot bracket yield below the supported upper bound")
    for _ in range(max_iterations):
        mid = (low + high) / 2
        value = dirty_only(bond, settlement, mid)
        if abs(value - target) <= tolerance * bond.face / 100:
            return mid
        if value > target:
            low = mid
        else:
            high = mid
    raise ValueError("Yield solver failed to meet the price tolerance")


def clear_caches():
    from .curve import ZeroCurve
    from .dates import _reference_index
    build_schedule.cache_clear()
    prepared.cache_clear()
    discount_factor.cache_clear()
    log_base.cache_clear()
    _reference_index.cache_clear()
    ZeroCurve.log_discount.cache_clear()
