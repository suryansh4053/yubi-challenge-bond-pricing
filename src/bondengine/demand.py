"""Descriptive constant-elasticity demand fit, separate from yield sensitivity."""
from dataclasses import dataclass
from decimal import Decimal

from .numeric import ZERO, ONE, decimal, precise


@dataclass(frozen=True)
class DemandFit:
    observations: int
    elasticity: Decimal
    log_intercept: Decimal
    r_squared: Decimal
    min_price: Decimal
    max_price: Decimal

    @precise
    def predict(self, price):
        price = decimal(price, "price")
        if not self.min_price <= price <= self.max_price:
            raise ValueError("Demand prediction outside observed prices is disabled")
        return (self.log_intercept + self.elasticity * price.ln()).exp()


@precise
def fit_demand(observations):
    if not 3 <= len(observations) <= 100000:
        raise ValueError("Demand fit requires 3-100000 observations")
    points = [(decimal(p, "price"), decimal(q, "quantity")) for p, q in observations]
    if any(p <= 0 or q <= 0 for p, q in points):
        raise ValueError("Demand prices and quantities must be positive")
    xs, ys = [p.ln() for p, _ in points], [q.ln() for _, q in points]
    mx, my = sum(xs, ZERO) / len(xs), sum(ys, ZERO) / len(ys)
    variance = sum(((x - mx) ** 2 for x in xs), ZERO)
    if variance < Decimal("1e-24"):
        raise ValueError("Insufficient price variation to estimate elasticity")
    if all(q == points[0][1] for _, q in points):
        # Avoid treating rounding residue in the mean of identical logarithms
        # as genuine variance. R2=1 is our explicit perfect-constant-fit convention.
        return DemandFit(len(points), ZERO, ys[0], ONE,
                         min(p for p, _ in points), max(p for p, _ in points))
    slope = sum(((x - mx) * (y - my) for x, y in zip(xs, ys)), ZERO) / variance
    intercept = my - slope * mx
    residual = sum(((y - intercept - slope * x) ** 2 for x, y in zip(xs, ys)), ZERO)
    total = sum(((y - my) ** 2 for y in ys), ZERO)
    r2 = ONE if total == 0 else max(ZERO, min(ONE, ONE - residual / total))
    return DemandFit(len(points), slope, intercept, r2,
                     min(p for p, _ in points), max(p for p, _ in points))
