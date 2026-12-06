import numpy as np
import pandas as pd

from tradinglab import footprint_rec as fr


def fake_trades(n=5000, t0=1_700_000_000_000, seed=0):
    rng = np.random.default_rng(seed)
    T = np.sort(t0 + rng.integers(0, 40 * 60_000, n))               # 40 minutes de transactions
    return [{"a": 1000 + i, "p": f"{100 * np.exp(0.003 * rng.standard_normal()):.4f}", "q": f"{rng.random() + 0.1:.4f}",
             "T": int(T[i]), "m": bool(rng.random() < 0.5)} for i in range(n)]


def make_fetch(trades):
    def fetch(sym, params):
        if "fromId" in params:
            rows = [x for x in trades if x["a"] >= params["fromId"]]
        else:
            rows = list(trades)                                          # 1er passage : tout depuis le début
        return rows[:1000]
    return fetch


def test_two_runs_have_no_gap_and_no_double_count(tmp_path, monkeypatch):
    monkeypatch.setattr(fr, "DIR", tmp_path)
    trades = fake_trades()
    f = make_fetch(trades)
    # 1er passage : seulement les 2000 premières transactions disponibles
    first = make_fetch(trades[:2000])
    fr.run(["X"], 1.0, fetch=first)
    st = __import__("json").loads((tmp_path / "state.json").read_text())
    assert st["X"] < trades[1999]["a"]                              # la bougie incomplète n'a pas été comptée
    fr.run(["X"], 1.0, fetch=f)                                     # 2e passage : tout le reste
    df = fr.load("X")
    done = df.bar.max()
    ref = [x for x in trades if x["T"] // fr.BAR_MS <= done]
    assert abs((df.buy_q + df.sell_q).sum() - sum(float(x["q"]) for x in ref)) < 1e-6
    assert (df.buy_n + df.sell_n).sum() == len(ref)
    assert not df.duplicated(["bar", "bucket"]).any()
    assert abs(df.sell_q.sum() - sum(float(x["q"]) for x in ref if x["m"])) < 1e-6   # m = vrai => l'agresseur vend


def test_bar_stats_poc_and_delta():
    df = pd.DataFrame({"bar": [0, 0, 0], "bucket": [0, 1, 2], "buy_q": [1.0, 9.0, 0.1], "sell_q": [0.2, 1.0, 5.0],
                       "buy_n": [1, 1, 1], "sell_n": [1, 1, 1]})
    df["time"] = pd.to_datetime(0, unit="ms")
    df["price"] = [100.0, 100.02, 100.04]
    s = fr.bar_stats(df)
    assert s.delta.iloc[0] == (1 + 9 + 0.1) - (0.2 + 1 + 5)
    assert s.poc.iloc[0] == 100.02
    assert s.desequilibres_achat.iloc[0] == 2 and s.desequilibres_vente.iloc[0] == 1
