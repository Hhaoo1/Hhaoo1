import numpy as np
import pandas as pd
import pytest

from tradinglab import signal_lab as sl


def panel(n_coins=14, seed=0, planted=0.0):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2020-01-01", "2025-06-01", freq="D")
    cols = [f"C{i}" for i in range(n_coins)]
    r = 0.03 * rng.standard_normal((len(idx), n_coins))
    c = pd.DataFrame(100 * np.cumprod(1 + r, axis=0), index=idx, columns=cols)
    nxt = c.pct_change().shift(-1)                                       # rendement de DEMAIN (n'existe que dans ce test pour planter un signal)
    sig = planted * nxt.fillna(0.0) + 0.03 * rng.standard_normal(c.shape)
    return {"c": c, "v": c * 0 + 1.0, "qv": c * 0 + 1.0, "tb": c * 0 + 0.5, "o": c, "h": c, "l": c, "sig": sig}


def idea(id_="T-01", note="x"):
    def build_planted(p):
        return p["sig"]
    return sl.Idea(id_, "t", "h", "m", "d", "r" + note, build_planted, rebal=1, quantile=0.3, cost_bps=1.0)


@pytest.fixture(autouse=True)
def tmp_ledger(tmp_path, monkeypatch):
    monkeypatch.setattr(sl, "LEDGER", tmp_path / "ledger.csv")


def test_planted_signal_passes_and_noise_is_refused():
    st = sl.run_stage(idea("P-01"), panel(planted=1.0, seed=1), "conception", n_null=40)
    assert st["verdict"] == "PASSE" and st["sharpe"] > 1
    st = sl.run_stage(idea("N-01"), panel(planted=0.0, seed=2), "conception", n_null=40)
    assert st["verdict"] == "REFUSÉE"


def test_final_exam_rules():
    p = panel(planted=1.0, seed=3)
    with pytest.raises(PermissionError):                                  # pas de final sans conception réussie
        sl.run_stage(idea("A-01"), p, "final", n_null=20)
    sl.run_stage(idea("A-01"), p, "conception", n_null=40)
    sl.run_stage(idea("A-01"), p, "final", n_null=40)
    with pytest.raises(PermissionError):                                  # une seule fois
        sl.run_stage(idea("A-01"), p, "final", n_null=20)
    bad = panel(planted=0.0, seed=4)
    sl.run_stage(idea("B-01"), bad, "conception", n_null=40)               # refusée
    with pytest.raises(PermissionError):
        sl.run_stage(idea("B-01"), bad, "final", n_null=20)


def test_changed_rule_needs_a_new_id_and_every_trial_is_logged():
    p = panel(planted=0.0, seed=5)
    sl.run_stage(idea("C-01", "v1"), p, "conception", n_null=20)
    with pytest.raises(ValueError):
        sl.run_stage(idea("C-01", "v2"), p, "conception", n_null=20)
    sl.run_stage(idea("C-02", "v2"), p, "conception", batch_size=5, n_null=20)
    led = sl.read_ledger()
    assert list(led.trial) == [1, 2] and led.alpha.iloc[1] == 0.05 / 5


def test_weights_are_dollar_neutral_and_use_only_available_coins():
    S = pd.DataFrame(np.arange(40, dtype=float).reshape(2, 20), index=pd.date_range("2024-01-01", periods=2))
    S.iloc[0, :12] = np.nan                                              # 8 cryptos seulement : sous le minimum, à plat
    W = sl.weights_from_scores(S, 0.2)
    assert W.iloc[0].abs().sum() == 0
    assert abs(W.iloc[1].sum()) < 1e-12 and abs(W.iloc[1].abs().sum() - 1.0) < 1e-12 and W.iloc[1].iloc[-1] > 0 > W.iloc[1].iloc[0]


def test_declared_ideas_are_hashable_and_distinct():
    from tradinglab.signal_ideas import IDEAS
    assert len(IDEAS) == 5 and len({i.id for i in IDEAS}) == 5 and len({i.spec_hash for i in IDEAS}) == 5


# ----------------------------------------------------------------------------- idées « événements »
def hourly(n=30000, seed=0, rebound=0.0):
    """Bougies horaires synthétiques ; `rebound` > 0 : après une chute extrême à gros volume, la suite des 6 heures remonte (signal planté)."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2021-12-01", periods=n, freq="h")
    out = {k: {} for k in ("o", "h", "l", "c", "v")}
    for coin in ("A", "B", "C"):
        r = 0.004 * rng.standard_normal(n)
        v = np.exp(rng.standard_normal(n) * 0.3) * 100
        shock = rng.random(n) < 0.003
        r[shock] = -0.03 * np.sign(rng.standard_normal(shock.sum()) + 1e-9)
        v[shock] *= 8
        for t in np.where(shock)[0]:
            if t + 6 < n and rebound:
                r[t + 1:t + 7] += -np.sign(r[t]) * rebound / 6
        c = 100 * np.exp(np.cumsum(r))
        o = np.concatenate([[100], c[:-1]])
        for k, a in (("o", o), ("h", np.maximum(o, c) * 1.001), ("l", np.minimum(o, c) * 0.999), ("c", c), ("v", v)):
            out[k][coin] = a
    return {k: pd.DataFrame(v, index=idx) for k, v in out.items()}


def test_event_trade_accounting_is_exact():
    idx = pd.date_range("2024-01-01", periods=20, freq="h")
    o = pd.DataFrame({"X": np.arange(100.0, 120.0)}, index=idx)
    c = o + 0.5
    trig = pd.DataFrame({"X": 0.0}, index=idx)
    trig.iloc[3] = 1.0                                                    # déclencheur à la clôture de la bougie 3
    tr = sl.event_trades(trig, {"o": o, "c": c}, hold=6, cost_bps=8.0)
    assert len(tr) == 1
    entry, exit_ = o.iloc[4, 0], c.iloc[9, 0]                             # entrée à l'ouverture de 4, sortie à la clôture de 9
    assert abs(tr.ret.iloc[0] - ((exit_ / entry - 1) - 16 / 1e4)) < 1e-12
    assert tr.entree.iloc[0] == idx[4] and tr.sortie.iloc[0] == idx[9] + pd.Timedelta(hours=1)
    trig.iloc[5] = 1.0                                                    # déclencheur pendant la position : ignoré
    assert len(sl.event_trades(trig, {"o": o, "c": c}, hold=6, cost_bps=8.0)) == 1


def test_event_trigger_uses_only_the_past():
    from tradinglab.signal_ideas import build_liqcasc
    p = hourly(5000, seed=3)
    full = build_liqcasc(p)
    cut = 3000
    part = build_liqcasc({k: v.iloc[:cut] for k, v in p.items()})
    pd.testing.assert_frame_equal(full.iloc[:cut], part)
    assert (full != 0).to_numpy().sum() > 5


def test_event_idea_planted_rebound_passes_and_noise_is_refused(monkeypatch):
    from tradinglab.signal_ideas import build_liqcasc
    monkeypatch.setattr(sl, "EVENT_DESIGN", ("2022-01-01", "2024-06-30"))
    mk = lambda i: sl.Idea(i, "t", "h", "m", "d", "r", build_liqcasc, rebal=6, cost_bps=8.0, kind="event")
    st = sl.run_stage(mk("E-01"), hourly(30000, seed=1, rebound=0.04), "conception", n_null=40)
    assert st["verdict"] == "PASSE" and st["n_trades"] >= 50, st
    st = sl.run_stage(mk("E-02"), hourly(30000, seed=2, rebound=0.0), "conception", n_null=40)
    assert st["verdict"] == "REFUSÉE"
    sl.run_stage(mk("E-01"), hourly(30000, seed=1, rebound=0.04), "final", n_null=20)     # le final est autorisé après une conception réussie
    with pytest.raises(PermissionError):
        sl.run_stage(mk("E-01"), hourly(30000, seed=1, rebound=0.04), "final", n_null=20)


def test_legacy_ideas_keep_their_hash():
    from tradinglab.signal_ideas import IDEAS, LIQCASC
    led = pd.read_csv("signals/ledger.csv")
    for i in IDEAS + [LIQCASC]:
        assert i.spec_hash == led[led.idea_id == i.id].spec_hash.iloc[0]


# ----------------------------------------------------------------------------- idées « taille de position »
def regime_panel(seed=0, risk_off_drift=-0.004, n=2600, informed=True):
    """BTC/ETH synthétiques avec régimes persistants : calme (rendement positif) / agité (forte volatilité ET rendement négatif).
    panel["expo"] : exposition PLANTÉE (connaît le régime du lendemain, 1 en calme, 0,3 en agité) si informed, sinon indépendante des rendements."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2018-06-01", periods=n, freq="D")
    state = np.zeros(n, dtype=int)
    for t in range(1, n):
        state[t] = state[t - 1] if rng.random() < 0.99 else 1 - state[t - 1]
    vol = np.where(state == 1, 0.05, 0.02)
    mu = np.where(state == 1, risk_off_drift, 0.002)
    c = pd.DataFrame({k: 100 * np.cumprod(1 + mu + vol * rng.standard_normal(n)) for k in ("BTC", "ETH")}, index=idx)
    nxt = np.roll(state, -1)                                           # le régime de demain (lookahead, uniquement pour planter)
    base = nxt if informed else (np.random.default_rng(seed + 99).random(n) < 0.3).astype(int)
    return {"c": c, "expo": pd.Series(np.where(base == 1, 0.3, 1.0), index=idx)}


def overlay_idea(id_="V-01"):
    def build_planted(p):
        return p["expo"]
    return sl.Idea(id_, "t", "h", "m", "d", "r", build_planted, rebal=7, cost_bps=10.0, kind="overlay")


def test_overlay_accounting_is_exact():
    idx = pd.date_range("2024-01-01", periods=10)
    r = pd.Series(0.01, index=idx)
    e = pd.Series(0.5, index=idx)
    out, el = sl.overlay_returns(e, r, rebal=1, cost_bps=10.0)
    assert out.iloc[0] == 0.0 and abs(out.iloc[1] - (0.5 * 0.01 - 0.5 * 10 / 1e4)) < 1e-12 and abs(out.iloc[2] - 0.5 * 0.01) < 1e-12


def test_volmgmt_uses_only_the_past_and_never_levers():
    from tradinglab.signal_ideas import build_volmgmt
    p = regime_panel(1)
    full = build_volmgmt(p)
    part = build_volmgmt({"c": p["c"].iloc[:1500]})
    pd.testing.assert_series_equal(full.iloc[:1500], part)
    assert full.max() <= 1.0 and full.min() >= 0.0


def test_overlay_passes_with_a_planted_warning_and_is_refused_on_noise(monkeypatch):
    monkeypatch.setattr(sl, "OVERLAY_DESIGN", ("2019-01-01", "2024-12-31"))
    st = sl.run_stage(overlay_idea("V-01"), regime_panel(2), "conception", n_null=40)
    assert st["verdict"] == "PASSE" and st["sharpe"] > st["bh_sharpe"] + 0.2, st
    # volatilité sans lien avec le rendement futur : le surcroît de Sharpe doit disparaître
    st = sl.run_stage(overlay_idea("V-02"), regime_panel(3, informed=False), "conception", n_null=40)
    assert st["verdict"] == "REFUSÉE"
    with pytest.raises(PermissionError):
        sl.run_stage(overlay_idea("V-02"), regime_panel(3, informed=False), "final", n_null=20)


def season_panel(seed, planted):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2019-01-01", periods=2600, freq="D")
    r = rng.normal(0, 0.02, len(idx))
    if planted:
        r[idx.dayofweek == 0] += 0.02                      # lundi : +2 % en moyenne
    return {"c": pd.DataFrame({"BTC": 100 * np.cumprod(1 + r)}, index=idx)}


def season_idea(id_):
    def build_mon(panel):
        idx = panel["c"].index
        return pd.Series((idx.dayofweek == 6).astype(float), index=idx)
    return sl.Idea(id_, "t", "h", "m", "d", "r", build_mon, rebal=1, cost_bps=10.0, kind="season")


def test_season_passes_planted_monday_and_refuses_noise(monkeypatch, tmp_path):
    monkeypatch.setattr(sl, "LEDGER", tmp_path / "l.csv")
    assert sl.run_stage(season_idea("S-01"), season_panel(1, True), "conception", n_null=100)["verdict"] == "PASSE"
    assert sl.run_stage(season_idea("S-02"), season_panel(2, False), "conception", n_null=100)["verdict"] == "REFUSÉE"


def test_lot2_scores_use_only_the_past():
    from tradinglab import signal_ideas as si
    rng = np.random.default_rng(4)
    idx = pd.date_range("2022-01-01", periods=120, freq="D")
    c = pd.DataFrame(100 * np.cumprod(1 + rng.normal(0, 0.02, (120, 5)), axis=0), index=idx, columns=list("ABCDE"))
    for idea in si.LOT2_IDEAS:
        full = idea.build({"c": c})
        cut = idea.build({"c": c.iloc[:90]})
        pd.testing.assert_frame_equal(full.iloc[:90], cut)


def test_overlay_threshold_scales_with_batch_size(monkeypatch, tmp_path):
    monkeypatch.setattr(sl, "LEDGER", tmp_path / "l.csv")
    st = sl.run_stage(overlay_idea("V-09"), regime_panel(2), "conception", batch_size=6, n_null=30)
    assert abs(st["alpha"] - 0.05 / 6) < 1e-12


def test_breadth_uses_only_the_past_and_needs_ten_coins():
    from tradinglab import signal_ideas as si
    rng = np.random.default_rng(8)
    idx = pd.date_range("2022-01-01", periods=200, freq="D")
    c = pd.DataFrame(100 * np.cumprod(1 + rng.normal(0.002, 0.02, (200, 12)), axis=0), index=idx, columns=[f"C{i}" for i in range(12)])
    full = si.build_breadth({"c": c})
    pd.testing.assert_series_equal(full.iloc[:120], si.build_breadth({"c": c.iloc[:120]}))
    assert si.build_breadth({"c": c.iloc[:, :9]}).sum() == 0                      # moins de 10 cryptos : toujours en liquidités


def beta_panel(seed, planted):
    """24 cryptos avec des bêtas contre BTC de 0,3 à 1,8. planted : l'alpha spécifique est plus élevé pour les bêtas faibles (le « BAB » est réel)."""
    rng = np.random.default_rng(seed)
    n, k = 1500, 24
    idx = pd.date_range("2020-01-01", periods=n, freq="D")
    betas = np.linspace(0.3, 1.8, k)
    m = rng.normal(0.0005, 0.03, n)
    alpha = (1.8 - betas) * 0.0012 if planted else np.zeros(k)
    r = m[:, None] * betas + alpha + rng.normal(0, 0.02, (n, k))
    c = pd.DataFrame(100 * np.cumprod(1 + r, axis=0), index=idx, columns=[f"C{i}" for i in range(k)])
    c["BTC"] = 100 * np.cumprod(1 + m)
    return {"c": c}


def test_beta_neutral_weights_have_zero_net_beta_and_unit_gross():
    p = beta_panel(1, False)
    from tradinglab import signal_ideas as si
    S = si.build_bab(p).dropna(how="all")
    S = S.loc[S.index[::7]]
    W = sl.weights_from_scores(S, 0.2, beta=-S).dropna()
    W = W[(W.abs().sum(axis=1) > 0)]
    assert len(W) > 50
    net_beta = (W * (-S).reindex(W.index).fillna(0)).sum(axis=1)
    assert net_beta.abs().max() < 1e-9
    assert np.allclose(W.abs().sum(axis=1), 1.0)
    assert np.allclose(W.sum(axis=1).abs().max(), W.sum(axis=1).abs().max()) and (W.sum(axis=1) != 0).any()   # pas neutre en dollars : c'est voulu


def test_bab_passes_planted_effect_and_refuses_noise(monkeypatch, tmp_path):
    from tradinglab import signal_ideas as si
    monkeypatch.setattr(sl, "LEDGER", tmp_path / "l.csv")
    monkeypatch.setattr(sl, "DESIGN", ("2020-06-01", "2023-12-31"))
    mk = lambda i: sl.Idea(i, "t", "h", "m", "d", "r", si.build_bab, rebal=7, quantile=0.2, cost_bps=10.0, scheme="beta")
    assert sl.run_stage(mk("B-01"), beta_panel(1, True), "conception", n_null=60)["verdict"] == "PASSE"
    assert sl.run_stage(mk("B-02"), beta_panel(2, False), "conception", n_null=60)["verdict"] == "REFUSÉE"


def switch_panel(seed, planted):
    """BTC + 14 altcoins. planted : par blocs de 90 jours, les altcoins (ou BTC) sont mieux orientés de +0,4 %/jour (la force relative PERSISTE)."""
    rng = np.random.default_rng(seed)
    n = 1800
    idx = pd.date_range("2019-01-01", periods=n, freq="D")
    m = rng.normal(0.0005, 0.03, n)
    sign = np.repeat(rng.choice([-1.0, 1.0], n // 90 + 1), 90)[:n] if planted else np.zeros(n)
    alts = m[:, None] + (sign * 0.004)[:, None] + rng.normal(0, 0.02, (n, 14))
    btc = m + rng.normal(0, 0.01, n)
    c = pd.DataFrame(100 * np.cumprod(1 + alts, axis=0), index=idx, columns=[f"A{i}" for i in range(14)])
    c["BTC"] = 100 * np.cumprod(1 + btc)
    return {"c": c}


def test_switch_accounting_and_planted_persistence(monkeypatch, tmp_path):
    from tradinglab import signal_ideas as si
    # comptabilité exacte : bascule complète = 2 unités de frais
    idx = pd.date_range("2024-01-01", periods=4, freq="D")
    sig = pd.Series([1.0, 0.0, 0.0, 0.0], index=idx)
    z = pd.Series(0.0, index=idx)
    out = sl.switch_returns(sig, z, z, rebal=1, cost_bps=10.0)
    assert abs(out.iloc[2] + 2 * 10 / 1e4) < 1e-12 and out.iloc[1] == 0 and out.iloc[3] == 0
    monkeypatch.setattr(sl, "LEDGER", tmp_path / "l.csv")
    mk = lambda i: sl.Idea(i, "t", "h", "m", "d", "r", si.build_domrot, rebal=7, cost_bps=10.0, kind="switch")
    assert sl.run_stage(mk("D-01"), switch_panel(1, True), "conception", n_null=60)["verdict"] == "PASSE"
    assert sl.run_stage(mk("D-02"), switch_panel(2, False), "conception", n_null=60)["verdict"] == "REFUSÉE"


def test_domrot_uses_only_the_past():
    from tradinglab import signal_ideas as si
    p = switch_panel(5, True)
    full = si.build_domrot(p)
    pd.testing.assert_series_equal(full.iloc[:300], si.build_domrot({"c": p["c"].iloc[:300]}))


def test_babwide_universe_is_top_volume_known_at_t_and_past_only():
    from tradinglab import signal_ideas as si
    rng = np.random.default_rng(6)
    n, k = 260, 90
    idx = pd.date_range("2022-01-01", periods=n, freq="D")
    c = pd.DataFrame(100 * np.cumprod(1 + rng.normal(0, 0.03, (n, k)), axis=0), index=idx, columns=[f"C{i}" for i in range(k)])
    c["BTC"] = 100 * np.cumprod(1 + rng.normal(0, 0.03, n))
    qv = pd.DataFrame(np.tile(np.arange(1, k + 2, dtype=float), (n, 1)), index=idx, columns=list(c.columns))   # volume croissant avec l'indice
    p = {"c": c, "qv": qv}
    S = si.build_babwide(p)
    assert (S.notna().sum(axis=1) <= si.BABWIDE_N).all() and S["BTC"].isna().all()
    last = S.iloc[-1].dropna()
    assert len(last) == si.BABWIDE_N and "C0" not in last.index                      # les plus petits volumes sont exclus
    pd.testing.assert_frame_equal(S.iloc[:200], si.build_babwide({"c": c.iloc[:200], "qv": qv.iloc[:200]}))


def test_lot3_scores_use_only_the_past_and_volrev_flips_with_volume():
    from tradinglab import signal_ideas as si
    rng = np.random.default_rng(12)
    idx = pd.date_range("2022-01-01", periods=250, freq="D")
    c = pd.DataFrame(100 * np.cumprod(1 + rng.normal(0, 0.02, (250, 6)), axis=0), index=idx, columns=list("ABCDEF"))
    qv = pd.DataFrame(rng.uniform(1, 2, (250, 6)) * 1e6, index=idx, columns=c.columns)
    for f in (si.build_high90, si.build_volrev):
        pd.testing.assert_frame_equal(f({"c": c, "qv": qv}).iloc[:200], f({"c": c.iloc[:200], "qv": qv.iloc[:200]}))
    h = si.build_high90({"c": c, "qv": qv}).dropna()
    assert ((h <= 1 + 1e-12) & (h > 0)).all().all()
    q_hi, q_lo = qv.copy(), qv.copy()
    q_hi.iloc[-7:] *= 10                                                   # choc de volume fort -> inversion
    q_lo.iloc[-7:] *= 0.1                                                  # volume faible -> prolongation
    ret7 = (c / c.shift(7) - 1).iloc[-1]
    assert np.allclose(si.build_volrev({"c": c, "qv": q_hi}).iloc[-1], -ret7) and np.allclose(si.build_volrev({"c": c, "qv": q_lo}).iloc[-1], ret7)


def idio_panel(seed, mode):
    """24 cryptos, bêtas variés. mode 'ivol' : le risque propre bas rapporte plus ; 'resmom' : l'alpha propre est persistant par blocs de 60 jours ; 'none' : bruit."""
    rng = np.random.default_rng(seed)
    n, k = 1500, 24
    idx = pd.date_range("2020-01-01", periods=n, freq="D")
    betas = rng.uniform(0.5, 1.5, k)
    sd = np.linspace(0.01, 0.04, k)
    m = rng.normal(0.0005, 0.03, n)
    alpha = np.zeros((n, k))
    if mode == "ivol":
        alpha += ((0.04 - sd) * 0.15)[None, :]
    if mode == "resmom":
        alpha = np.repeat(rng.choice([-0.004, 0.004], (n // 60 + 1, k)), 60, axis=0)[:n]
    r = m[:, None] * betas + alpha + rng.normal(0, 1, (n, k)) * sd
    c = pd.DataFrame(100 * np.cumprod(1 + r, axis=0), index=idx, columns=[f"C{i}" for i in range(k)])
    c["BTC"] = 100 * np.cumprod(1 + m)
    return {"c": c}


def test_ivol_and_resmom_engine_planted_and_noise(monkeypatch, tmp_path):
    from tradinglab import signal_ideas as si
    monkeypatch.setattr(sl, "LEDGER", tmp_path / "l.csv")
    monkeypatch.setattr(sl, "DESIGN", ("2020-06-01", "2023-12-31"))
    mk = lambda i, f: sl.Idea(i, "t", "h", "m", "d", "r", f, rebal=7, quantile=0.2, cost_bps=10.0, scheme="beta", beta_fn=si.beta90)
    assert sl.run_stage(mk("I-01", si.build_ivol), idio_panel(1, "ivol"), "conception", n_null=60)["verdict"] == "PASSE"
    assert sl.run_stage(mk("I-02", si.build_ivol), idio_panel(2, "none"), "conception", n_null=60)["verdict"] == "REFUSÉE"
    assert sl.run_stage(mk("R-01", si.build_resmom), idio_panel(3, "resmom"), "conception", n_null=60)["verdict"] == "PASSE"
    assert sl.run_stage(mk("R-02", si.build_resmom), idio_panel(4, "none"), "conception", n_null=60)["verdict"] == "REFUSÉE"


def test_ivol_resmom_use_only_the_past_and_weights_are_beta_neutral():
    from tradinglab import signal_ideas as si
    p = idio_panel(5, "ivol")
    for f in (si.build_ivol, si.build_resmom):
        pd.testing.assert_frame_equal(f(p).iloc[:400], f({"c": p["c"].iloc[:400]}))
    S = si.build_ivol(p).iloc[::7]
    B = si.beta90(p).reindex(index=S.index, columns=S.columns)
    W = sl.weights_from_scores(S, 0.2, beta=B)
    W = W[W.abs().sum(axis=1) > 0]
    assert len(W) > 50 and np.allclose((W * B.clip(lower=sl.BETA_FLOOR).reindex(W.index).fillna(0)).sum(axis=1), 0, atol=1e-9)


def storm_panel(seed, informative):
    """24 cryptos. Blocs de 120 jours calmes / orageux pour BTC. informative : l'alpha bêta-faible est positif en calme, très négatif en orage (le filtre sert) ; sinon aucun alpha."""
    rng = np.random.default_rng(seed)
    n, k = 1800, 24
    idx = pd.date_range("2019-06-01", periods=n, freq="D")
    calm = np.repeat(rng.integers(0, 2, n // 120 + 1), 120)[:n].astype(bool)
    betas = np.linspace(0.4, 1.8, k)
    m = rng.normal(0.0005, 1, n) * np.where(calm, 0.01, 0.05)
    a = (1.8 - betas)[None, :] * np.where(calm, 0.003, -0.006)[:, None] if informative else 0.0
    r = m[:, None] * betas + a + rng.normal(0, 0.015, (n, k))
    c = pd.DataFrame(100 * np.cumprod(1 + r, axis=0), index=idx, columns=[f"C{i}" for i in range(k)])
    c["BTC"] = 100 * np.cumprod(1 + m)
    return {"c": c}


def snipe_idea(i):
    from tradinglab import signal_ideas as si
    return sl.Idea(i, "t", "h", "m", "d", "r", si.build_bab, rebal=7, quantile=0.2, cost_bps=10.0, kind="gate", scheme="beta", gate_fn=si.gate_snipe)


def test_gate_accounting_no_lookahead_and_planted(monkeypatch, tmp_path):
    from tradinglab import signal_ideas as si
    monkeypatch.setattr(sl, "LEDGER", tmp_path / "l.csv")
    monkeypatch.setattr(sl, "DESIGN", ("2020-09-01", "2023-12-31"))
    # comptabilité : poids à zéro quand le tir est refusé, frais sur chaque variation
    idx = pd.date_range("2024-01-01", periods=6, freq="D")
    Wd = pd.DataFrame({"A": [0.5, 0.0], "B": [-0.5, 0.0]}, index=idx[[0, 3]])
    R = pd.DataFrame({"A": [0.01] * 6, "B": [0.0] * 6}, index=idx)
    out = sl.weights_to_returns(Wd, R, 10.0, idx)
    assert abs(out.iloc[1] - (0.5 * 0.01 - 0.5 * 0.0 - (0.5 + 0.5) * 10 / 1e4)) < 1e-12           # entrée : frais sur 1,0 de poids
    assert abs(out.iloc[4] - (0.0 - 1.0 * 10 / 1e4)) < 1e-12 and out.iloc[5] == 0                  # sortie : frais ; ensuite à plat
    # la porte n'utilise que le passé
    p = storm_panel(1, True)
    S = si.build_bab(p)
    B = -S
    dates = S.index[::7]
    W = sl.weights_from_scores(S.loc[dates], 0.2, B.loc[dates])
    R2 = p["c"].pct_change()
    r_u = sl.weights_to_returns(W, R2, 10.0, S.index)
    g_full = si.gate_snipe(p, S.loc[dates], W, B.loc[dates], r_u)
    cut = 900
    pc = {"c": p["c"].iloc[:cut]}
    Sc = si.build_bab(pc); Bc = -Sc; dc = Sc.index[::7]
    Wc = sl.weights_from_scores(Sc.loc[dc], 0.2, Bc.loc[dc])
    ruc = sl.weights_to_returns(Wc, pc["c"].pct_change(), 10.0, Sc.index)
    g_cut = si.gate_snipe(pc, Sc.loc[dc], Wc, Bc.loc[dc], ruc)
    pd.testing.assert_series_equal(g_full.loc[:g_cut.index[-1]].astype(bool), g_cut.astype(bool))
    # effet planté (le filtre sert) accepté ; bruit refusé
    assert sl.run_stage(snipe_idea("G-01"), storm_panel(1, True), "conception", n_null=100)["verdict"] == "PASSE"
    assert sl.run_stage(snipe_idea("G-02"), storm_panel(2, False), "conception", n_null=100)["verdict"] == "REFUSÉE"
