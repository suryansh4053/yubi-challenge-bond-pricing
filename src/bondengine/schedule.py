"""Maturity-anchored regular grid, short/long front stubs and cash flows."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from functools import lru_cache

from .dates import adjust_date, shift_months, year_fraction
from .models import Bond
from .numeric import ZERO, precise


@dataclass(frozen=True)
class CashFlow:
    start: date
    end: date
    payment: date
    opening_principal: Decimal
    rate: Decimal
    accrual_factor: Decimal
    coupon: Decimal
    principal: Decimal

    @property
    @precise
    def amount(self):
        return self.coupon + self.principal


@dataclass(frozen=True)
class Schedule:
    flows: tuple[CashFlow, ...]
    references: tuple


@lru_cache(maxsize=2048)
@precise
def build_schedule(bond: Bond):
    months = 12 // bond.frequency
    grid, step = [bond.maturity], 1
    while grid[-1] > bond.issue:
        grid.append(shift_months(bond.maturity, -months * step, bond.end_of_month))
        step += 1
    grid.reverse()
    # Cover holiday-delayed final payment under the ICMA discount clock.
    extended = grid + [shift_months(bond.maturity, months, bond.end_of_month),
                       shift_months(bond.maturity, 2 * months, bond.end_of_month)]
    references = tuple(zip(extended, extended[1:]))
    ends = [d for d in grid if d > bond.issue]
    if bond.first_coupon is not None:
        if bond.first_coupon not in ends:
            raise ValueError("first_coupon must lie on the maturity-anchored coupon grid")
        ends = [d for d in ends if d >= bond.first_coupon]
    starts = [bond.issue] + ends[:-1]
    rates, repayments = dict(bond.rate_steps), dict(bond.amortization)
    if set(rates) - set(starts):
        raise ValueError("Coupon changes must occur at an accrual-period start")
    if set(repayments) - set(ends):
        raise ValueError("Amortization dates must be unadjusted coupon-period ends")
    flows, outstanding, rate = [], bond.face, bond.coupon
    holidays = frozenset(bond.holidays)
    for start, end in zip(starts, ends):
        rate = rates.get(start, rate)
        factor = year_fraction(start, end, bond.coupon_day_count, references, bond.frequency)
        principal = outstanding if end == bond.maturity else repayments.get(end, ZERO)
        if principal > outstanding or (end < bond.maturity and principal >= outstanding):
            raise ValueError("Principal cannot be exhausted before stated maturity")
        payment = adjust_date(end, bond.business_day, holidays)
        if payment <= start or (flows and payment <= flows[-1].payment):
            raise ValueError("Adjusted payments must be strictly increasing and after accrual start")
        flows.append(CashFlow(start, end, payment, outstanding, rate, factor,
                              outstanding * rate * factor, principal))
        outstanding -= principal
    if outstanding != ZERO:
        raise ArithmeticError("Principal conservation failed")
    return Schedule(tuple(flows), references)


@precise
def accrued_interest(bond, settlement):
    schedule = build_schedule(bond)
    # Receivable convention: unpaid completed coupons remain fully accrued.
    # Already paid (including advanced) coupons have no accrued receivable.
    result = ZERO
    for flow in schedule.flows:
        if flow.payment > settlement and flow.start < settlement:
            if settlement >= flow.end:
                result += flow.coupon
            else:
                result += flow.opening_principal * flow.rate * year_fraction(
                    flow.start, settlement, bond.coupon_day_count,
                    schedule.references, bond.frequency)
    return result
