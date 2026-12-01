"""Market regime classification (context for the satellites and the journal).

risk_on : benchmark above its long SMA and volatility not stressed
caution : one of the two conditions fails
risk_off: benchmark below its long SMA and volatility stressed
unknown : not enough history yet (treated like risk_off for new satellite risk)
"""

from __future__ import annotations

import math

from .features import Features


def classify(feat: Features, t: int, cfg: dict) -> dict:
    bench = cfg["universe"]["benchmark"]
    px = float(feat.close[bench].iloc[t])
    sma = feat.regime_sma.iloc[t]
    vol = feat.regime_vol.iloc[t]
    if sma != sma or vol != vol:  # NaN during warm-up
        return {"label": "unknown", "benchmark": bench, "reasons": ["insufficient history for regime"],
                "above_sma": None, "vol": None, "satellite_mult": 0.0}
    above = px > float(sma)
    stressed = float(vol) >= cfg["regime"]["vol_stressed"]
    if above and not stressed:
        label, mult = "risk_on", 1.0
    elif not above and stressed:
        label, mult = "risk_off", 0.0
    else:
        label, mult = "caution", 0.5
    reasons = [
        f"{bench} {'above' if above else 'below'} its {cfg['regime']['sma']}-day SMA ({px:.2f} vs {float(sma):.2f})",
        f"{cfg['regime']['vol_window']}-day realized vol {float(vol):.1%} "
        f"({'stressed' if stressed else 'normal'}; threshold {cfg['regime']['vol_stressed']:.0%})",
    ]
    return {"label": label, "benchmark": bench, "above_sma": above,
            "vol": None if math.isnan(vol) else round(float(vol), 4),
            "satellite_mult": mult, "reasons": reasons}
