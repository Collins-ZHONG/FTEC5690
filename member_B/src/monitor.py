"""Assumption-drift monitor (FinTech improvement F2).

The model's Base case is calibrated once, on the full 29-month sample. Live, that
assumption decays: the pool seasons, the balance shrinks, and a rate expressed as
a percentage of the *current* balance moves even when dollar losses are flat. A
model that is never re-checked against incoming data silently drifts away from the
thing it claims to describe.

This module makes the drift observable. For each period it computes the realised
loss and prepayment metrics **under two explicit conventions** and compares each
with the assumption currently in force:

=========================================  ============================================
convention                                 why it is reported
=========================================  ============================================
net loss / **current** pool balance        what the projection actually uses; rises as the
                                           pool seasons even with flat dollar losses
net loss / **initial** pool balance        the issuer's own convention (cumulative loss as
                                           a percentage of the initial pool); stable, so a
                                           move in it is a genuine deterioration
prepayment / current balance, **net**      keeps reversals (negative months), so it is a
                                           lower bound on voluntary speed
prepayment / current balance, **positive   drops reversal months, so it is an upper bound;
months only**                              this is the convention that produces the 10.7%
                                           figure base's 10% CPR was set against
=========================================  ============================================

Thresholds live in ``DRIFT_BANDS`` and are registered in ``docs/assumptions.md``
as B-10, so a reader can change them and see the verdict move.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

# Relative deviation of the trailing mean from the assumption in force.
DRIFT_BANDS = {
    "green": 0.25,   # within +-25%: assumption still fits
    "amber": 0.50,   # 25-50%: re-estimate before the next report
    # above 50%: red
}

DEFAULT_WINDOW = 6


@dataclass(frozen=True)
class AssumptionInForce:
    name: str
    value: float
    convention: str
    source: str


def in_force(panel: dict, base_loss_rate: float, base_cpr: float) -> list[AssumptionInForce]:
    """The assumptions Base currently runs on, with the convention spelled out."""
    return [
        AssumptionInForce(
            name="net loss rate",
            value=base_loss_rate,
            convention="loss_rate_current_balance",
            source="stress_test.realised_loss_rate (12 x mean of monthly net_loss/opening balance)",
        ),
        AssumptionInForce(
            name="voluntary prepayment (CPR)",
            value=base_cpr,
            convention="cpr_positive_only",
            source="B-01: integer scenario assumption, set against the positive-month convention",
        ),
    ]


def monthly_metrics(panel: dict) -> pd.DataFrame:
    """Realised loss and speed metrics, one row per period, with both conventions."""
    pool = panel["pool"].copy()
    initial = float(panel["balance0"])
    opening = pool["pool_balance_start"].to_numpy(dtype=float)

    smm_net = pool["prepayment"].to_numpy(dtype=float) / opening
    positive = pool["prepayment"].to_numpy(dtype=float) > 0
    smm_pos = np.where(positive, smm_net, np.nan)

    out = pd.DataFrame(
        dict(
            period=pool["period"].astype(str),
            pool_balance_start=opening,
            net_loss=pool["net_loss"].to_numpy(dtype=float),
            prepayment=pool["prepayment"].to_numpy(dtype=float),
            loss_amount_annualised=pool["net_loss"].to_numpy(dtype=float) * 12.0,
            # (a) what the projection uses: percentage of the current balance
            loss_rate_current_balance=pool["net_loss"].to_numpy(dtype=float) * 12.0 / opening,
            # (b) the issuer's convention: percentage of the initial balance
            loss_rate_initial_balance=pool["net_loss"].to_numpy(dtype=float) * 12.0 / initial,
            smm_net=smm_net,
            smm_positive_only=smm_pos,
        )
    )
    # CPR = 1 - (1 - SMM)^12; negative SMM gives a negative CPR, which is the point
    # (it means collections ran below the scheduled principal).
    out["cpr_net"] = 1.0 - (1.0 - out["smm_net"]) ** 12
    out["cpr_positive_only"] = 1.0 - (1.0 - out["smm_positive_only"]) ** 12
    return out


def rolling(frame: pd.DataFrame, columns: list[str], window: int = DEFAULT_WINDOW) -> pd.DataFrame:
    out = frame.copy()
    for column in columns:
        out[f"{column}_trailing{window}"] = (
            out[column].rolling(window, min_periods=1).mean()
        )
    return out


def classify(assumption: float, observed: float) -> tuple[float, str]:
    """Relative deviation and its band."""
    if assumption == 0 or not np.isfinite(observed):
        return float("nan"), "n/a"
    deviation = observed / assumption - 1.0
    magnitude = abs(deviation)
    if magnitude <= DRIFT_BANDS["green"]:
        band = "green"
    elif magnitude <= DRIFT_BANDS["amber"]:
        band = "amber"
    else:
        band = "red"
    return deviation, band


def status(
    panel: dict,
    base_loss_rate: float,
    base_cpr: float,
    window: int = DEFAULT_WINDOW,
) -> pd.DataFrame:
    """One row per assumption in force: how far the trailing reality has moved."""
    metrics = rolling(monthly_metrics(panel), [
        "loss_rate_current_balance",
        "loss_rate_initial_balance",
        "cpr_net",
        "cpr_positive_only",
    ], window)
    last = metrics.iloc[-1]
    rows = []
    for spec in in_force(panel, base_loss_rate, base_cpr):
        observed = float(last[f"{spec.convention}_trailing{window}"])
        deviation, band = classify(spec.value, observed)
        rows.append(
            dict(
                assumption=spec.name,
                convention=spec.convention,
                value_in_force=spec.value,
                trailing_observed=observed,
                window_months=window,
                relative_deviation=deviation,
                band=band,
                action=_action(band),
                source=spec.source,
            )
        )
    # The other convention is reported alongside so the reader can see that the
    # verdict is convention-dependent, not a property of the data alone.
    for spec in in_force(panel, base_loss_rate, base_cpr):
        other = ("loss_rate_initial_balance" if spec.convention == "loss_rate_current_balance"
                 else "cpr_net")
        observed = float(last[f"{other}_trailing{window}"])
        deviation, band = classify(spec.value, observed)
        rows.append(
            dict(
                assumption=spec.name + " (other convention)",
                convention=other,
                value_in_force=spec.value,
                trailing_observed=observed,
                window_months=window,
                relative_deviation=deviation,
                band=band,
                action=_action(band),
                source="reported for comparison; not the assumption in force",
            )
        )
    return pd.DataFrame(rows)


def _action(band: str) -> str:
    return {
        "green": "no action, assumption still fits the trailing data",
        "amber": "re-estimate before the next report",
        "red": "assumption no longer describes the pool; re-calibrate and re-run scenarios",
        "n/a": "not assessable",
    }[band]


def detail(panel: dict, base_loss_rate: float, base_cpr: float,
           window: int = DEFAULT_WINDOW) -> pd.DataFrame:
    """Per-period series plus the band each period would have raised."""
    metrics = rolling(monthly_metrics(panel), [
        "loss_rate_current_balance", "loss_rate_initial_balance",
        "cpr_net", "cpr_positive_only",
    ], window)
    metrics["loss_band"] = [
        classify(base_loss_rate, v)[1] for v in metrics[f"loss_rate_current_balance_trailing{window}"]
    ]
    metrics["speed_band"] = [
        classify(base_cpr, v)[1] for v in metrics[f"cpr_positive_only_trailing{window}"]
    ]
    return metrics
