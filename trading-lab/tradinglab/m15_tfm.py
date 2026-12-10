"""Scores de l'idée M15-D : prévision TimesFM à +96 bougies pour chaque crypto, toutes les 96 bougies.
Calcul reprenable : les résultats sont écrits par morceaux dans .cache_m15/tfm_scores.parquet."""
from __future__ import annotations
import sys, time
import numpy as np, pandas as pd, torch, timesfm
from tradinglab import m15_lab as L

OUT = ".cache_m15/tfm_scores.parquet"
CTX, H, K = 512, 96, 96


def main(period_end: str = "2023-12-31"):
    O, C = L.panel()
    pos = L.decision_positions(len(C), K)
    ent = O.index[pos + 1]
    m = (ent >= pd.Timestamp(L.DESIGN[0], tz="UTC")) & (ent < pd.Timestamp(period_end, tz="UTC") + pd.Timedelta(days=1))
    pos = pos[m]
    model = timesfm.TimesFM_2p5_200M_torch.from_pretrained("google/timesfm-2.5-200m-pytorch")
    model.compile(timesfm.ForecastConfig(max_context=CTX, max_horizon=H, normalize_inputs=True, use_continuous_quantile_head=True,
                                         force_flip_invariance=True, infer_is_positive=True, fix_quantile_crossing=True))
    Cf = C.ffill(limit=8)
    age = C.notna().cumsum().values
    try:
        done = pd.read_parquet(OUT)
    except Exception:
        done = pd.DataFrame(columns=C.columns, dtype=float)
    todo = [p for p in pos if C.index[p] not in done.index]
    print(f"{len(pos)} décisions, {len(todo)} restantes", flush=True)
    t0 = time.time()
    for i in range(0, len(todo), 8):                 # 8 dates x 20 cryptos = 160 séries par lot
        chunk = todo[i:i + 8]
        series, where = [], []
        for ti, p in enumerate(chunk):
            for j, c in enumerate(C.columns):
                w = Cf[c].values[p - CTX + 1:p + 1]
                if p >= CTX and age[p, j] >= CTX and not np.isnan(w).any() and (w > 0).all():
                    series.append(w.astype(np.float32)); where.append((ti, j))
        res = np.full((len(chunk), C.shape[1]), np.nan)
        if series:
            pt, _ = model.forecast(horizon=H, inputs=series)
            for (ti, j), f in zip(where, pt):
                last = Cf.iloc[chunk[ti], j]
                res[ti, j] = f[H - 1] / last - 1
        part = pd.DataFrame(res, index=[C.index[p] for p in chunk], columns=C.columns)
        done = pd.concat([done, part]).sort_index()
        done.to_parquet(OUT)
        print(f"{i + len(chunk)}/{len(todo)} · {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
