from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class ForecastResult:
    horizon: int
    mean: list[float]
    quantiles: dict[str, list[float]]


# ---------- Pure math helpers ----------

def _mean(xs: list[float]) -> float:
    return sum(xs) / len(xs)


def _std(xs: list[float]) -> float:
    m = _mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / len(xs))


def _linear_trend(xs: list[float]) -> float:
    n = len(xs)
    mx = (n - 1) / 2.0
    my = _mean(xs)
    num = sum((i - mx) * (xs[i] - my) for i in range(n))
    den = sum((i - mx) ** 2 for i in range(n)) or 1.0
    return num / den


def _z_for_quantile(q: float) -> float:
    a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02,
         1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00]
    b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02,
         6.680131188771972e+01, -1.328068155288572e+01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00,
         -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00,
         3.754408661907416e+00]
    plow, phigh = 0.02425, 1 - 0.02425
    if q < plow:
        u = math.sqrt(-2 * math.log(q))
        return (((((c[0]*u+c[1])*u+c[2])*u+c[3])*u+c[4])*u+c[5]) / \
               ((((d[0]*u+d[1])*u+d[2])*u+d[3])*u+1)
    if q <= phigh:
        u = q - 0.5
        r = u * u
        return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*u / \
               (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)
    u = math.sqrt(-2 * math.log(1 - q))
    return -(((((c[0]*u+c[1])*u+c[2])*u+c[3])*u+c[4])*u+c[5]) / \
            ((((d[0]*u+d[1])*u+d[2])*u+d[3])*u+1)


# ---------- Public API ----------

def compute_forecast(
    series: list[float],
    horizon: int,
    quantiles: list[float],
) -> ForecastResult:
    n = len(series)
    window = min(n, max(3, n // 3))
    recent = series[-window:]

    base = _mean(recent)
    slope = _linear_trend(series)
    sigma = _std(series) or 1e-6

    mean: list[float] = []
    growth_sigmas: list[float] = []
    for step in range(1, horizon + 1):
        mean.append(base + slope * step)
        growth_sigmas.append(sigma * math.sqrt(step))

    qmap: dict[str, list[float]] = {}
    for q in quantiles:
        z = _z_for_quantile(q)
        key = f"p{int(round(q * 100))}"
        qmap[key] = [round(mean[i] + z * growth_sigmas[i], 6) for i in range(horizon)]

    return ForecastResult(
        horizon=horizon,
        mean=[round(v, 6) for v in mean],
        quantiles=qmap,
    )
