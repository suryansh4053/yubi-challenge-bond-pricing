"""One isolated decimal context for every public numerical operation."""
from decimal import Context, Decimal, InvalidOperation, ROUND_HALF_EVEN, localcontext
from functools import wraps

CONTEXT = Context(prec=50, rounding=ROUND_HALF_EVEN)
ZERO, ONE = Decimal(0), Decimal(1)


def precise(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        # Never inherit caller precision, rounding, traps or thread context.
        with localcontext(CONTEXT):
            return fn(*args, **kwargs)
    return wrapped


@precise
def decimal(value, name="value"):
    if isinstance(value, (bool, float)):
        raise ValueError(f"{name}: use a decimal string or integer, not float/bool")
    if not isinstance(value, (str, int, Decimal)) or len(str(value)) > 100:
        raise ValueError(f"{name}: invalid decimal")
    try:
        result = Decimal(value)
    except (InvalidOperation, ValueError):
        raise ValueError(f"{name}: invalid decimal") from None
    if not result.is_finite() or abs(result) > Decimal("1e30"):
        raise ValueError(f"{name}: must be finite with magnitude <= 1e30")
    if result and (result.adjusted() < -100 or len(result.as_tuple().digits) > 50):
        raise ValueError(f"{name}: supports at most 50 digits and magnitude >= 1e-100")
    return result


@precise
def display(value, places=10):
    return format(value.quantize(Decimal(1).scaleb(-places)), "f")
