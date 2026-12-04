"""Accrual dates remain separate from adjusted payment dates."""
from calendar import isleap, monthrange
from bisect import bisect_left, bisect_right
from datetime import date, timedelta
from decimal import Decimal
from functools import lru_cache

from .numeric import ZERO, precise

DAY_COUNTS = {"ACT/360", "ACT/365F", "ACT/ACT-ISDA", "ACT/ACT-ICMA", "30E/360"}
BUSINESS_DAYS = {"unadjusted", "following", "modified_following", "preceding"}


@lru_cache(maxsize=2048)
def _reference_index(references):
    previous = None
    for left, right in references:
        if left >= right or (previous is not None and left != previous):
            raise ValueError("ICMA reference periods must be contiguous and increasing")
        previous = right
    return tuple(a for a, _ in references), tuple(b for _, b in references)


def parse_date(value):
    if type(value) is date:
        result = value
    elif isinstance(value, str):
        try:
            result = date.fromisoformat(value)
        except ValueError:
            raise ValueError(f"Invalid ISO date: {value}") from None
        if result.isoformat() != value:
            raise ValueError("Dates must use YYYY-MM-DD")
    else:
        raise ValueError("Dates must use YYYY-MM-DD")
    if not 1900 <= result.year <= 2200:
        raise ValueError("Supported date range is 1900-01-01 through 2200-12-31")
    return result


def shift_months(anchor, months, end_of_month):
    """Always shift from the original anchor to prevent February date drift."""
    index = anchor.year * 12 + anchor.month - 1 + months
    year, month = divmod(index, 12)
    month += 1
    last = monthrange(year, month)[1]
    anchor_is_eom = anchor.day == monthrange(anchor.year, anchor.month)[1]
    day = last if end_of_month and anchor_is_eom else min(anchor.day, last)
    return date(year, month, day)


def adjust_date(day, convention, holidays=frozenset()):
    if convention not in BUSINESS_DAYS:
        raise ValueError(f"Unsupported business-day convention: {convention}")
    if convention == "unadjusted":
        return day

    def seek(direction):
        current = day
        for _ in range(32):
            if current.weekday() < 5 and current not in holidays:
                return current
            current += timedelta(days=direction)
        raise ValueError("No business day within 31 days; check the holiday calendar")

    result = seek(-1 if convention == "preceding" else 1)
    if convention == "modified_following" and result.month != day.month:
        return seek(-1)
    return result


@precise
def year_fraction(start, end, convention, references=(), frequency=2):
    if convention not in DAY_COUNTS:
        raise ValueError(f"Unsupported day count: {convention}")
    if start > end:
        raise ValueError("Day-count start must not follow end")
    if start == end:
        return ZERO
    if convention == "ACT/360":
        return Decimal((end - start).days) / 360
    if convention == "ACT/365F":
        return Decimal((end - start).days) / 365
    if convention == "30E/360":
        return Decimal(360 * (end.year - start.year) + 30 * (end.month - start.month)
                       + min(end.day, 30) - min(start.day, 30)) / 360
    if convention == "ACT/ACT-ISDA":
        total, cursor = ZERO, start
        while cursor < end:
            stop = min(end, date(cursor.year + 1, 1, 1))
            total += Decimal((stop - cursor).days) / (366 if isleap(cursor.year) else 365)
            cursor = stop
        return total
    if type(frequency) is not int or frequency not in (1, 2, 4, 12):
        raise ValueError("ICMA requires frequency 1, 2, 4 or 12")
    starts, ends = _reference_index(tuple(references))
    if not starts or start < starts[0] or end > ends[-1]:
        raise ValueError("ICMA reference periods do not cover the requested interval")
    first, last = bisect_right(ends, start), bisect_left(starts, end) - 1
    if first == last:
        return Decimal((end-start).days) / ((ends[first]-starts[first]).days*frequency)
    head = Decimal((ends[first]-start).days) / ((ends[first]-starts[first]).days*frequency)
    tail = Decimal((end-starts[last]).days) / ((ends[last]-starts[last]).days*frequency)
    return head + Decimal(last-first-1)/frequency + tail
