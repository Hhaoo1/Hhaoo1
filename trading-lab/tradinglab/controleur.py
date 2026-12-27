"""Contrôleur : LECTURE SEULE. Il observe, vérifie et signale ; il ne change aucune règle,
ne passe aucun ordre, n'écrit que dans controleur/ (ajout seulement).
Sources web : une seule, publique, en lecture (data-api.binance.vision), nombres uniquement.
Tout ce qui vient du réseau est traité comme une donnée non fiable, jamais comme une consigne."""
from __future__ import annotations
import csv, hashlib, json, subprocess, sys, time
from datetime import datetime, timezone, date
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
FWD, OUT = ROOT / "forward", ROOT / "controleur"
START_CAPITAL = 200.0
BRICK_STOP, TOTAL_STOP = -0.25, -0.15          # règles de PORTEFEUILLE01_CONSIGNES.md
STALE_H = 36                                    # journal considéré périmé au-delà
PROTECTED = ["signals/REGLE_DECISION.md", "controleur/backtest_ref.json", "tradinglab/auditeur.py", "signals/carte_bab2.md", "tradinglab/carry_bot.py",
             "tradinglab/bab_bot.py", "tradinglab/smc_lab.py"] + \
            [str(p.relative_to(ROOT)) for p in sorted((ROOT / "tradinglab").glob("forward*.py"))]

def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

def check_integrity() -> list[tuple[str, str]]:
    """Alerte si un fichier de règles protégé a changé depuis la première observation."""
    res, base_f = [], OUT / "baseline.json"
    now = {f: sha(ROOT / f) for f in PROTECTED if (ROOT / f).exists()}
    if not base_f.exists():
        base_f.write_text(json.dumps({"enregistre": datetime.now(timezone.utc).isoformat(), "sha256": now}, indent=1))
        res.append(("INFO", f"référence d'intégrité enregistrée ({len(now)} fichiers)"))
        return res
    base = json.loads(base_f.read_text())["sha256"]
    for f, h in now.items():
        if f not in base:
            res.append(("ATTENTION", f"nouveau fichier protégé non référencé : {f}"))
        elif base[f] != h:
            res.append(("ALERTE", f"FICHIER DE RÈGLES MODIFIÉ : {f}"))
    for f in base:
        if f not in now:
            res.append(("ALERTE", f"fichier protégé disparu : {f}"))
    ref = (ROOT / "signals/REGLE_DECISION.sha256").read_text().split()[0]
    if sha(ROOT / "signals/REGLE_DECISION.md") != ref:
        res.append(("ALERTE", "REGLE_DECISION.md ne correspond plus à son empreinte officielle"))
    if not res:
        res.append(("OK", "règles de jugement et de stratégie inchangées"))
    return res

def check_flags() -> list[tuple[str, str]]:
    res = []
    for p in FWD.rglob("STOP"):
        res.append(("ALERTE", f"fichier STOP présent : {p.relative_to(ROOT)}"))
    for p in FWD.rglob("erreur.txt"):
        res.append(("ALERTE", f"erreur enregistrée : {p.relative_to(ROOT)} : {p.read_text()[:160]!r}"))
    return res or [("OK", "aucun STOP, aucune erreur.txt")]

def bot_state(name: str) -> dict | None:
    f = FWD / name / "journal.csv"
    if not f.exists():
        return None
    df = pd.read_csv(f, usecols=["ts_ms", "valeur"])
    if df.empty:
        return None
    v = df["valeur"].astype(float)
    return dict(name=name, n=len(df), last=float(v.iloc[-1]), peak=float(v.max()),
                dd=float(v.iloc[-1] / v.max() - 1), ret=float(v.iloc[-1] / START_CAPITAL - 1),
                age_h=(time.time() * 1000 - float(df["ts_ms"].iloc[-1])) / 3.6e6,
                monotone=bool(df["ts_ms"].is_monotonic_increasing))

def check_bots() -> tuple[list[dict], list[tuple[str, str]]]:
    states, res = [], []
    for n in ("turtle2_bot", "bab_bot", "carry_bot", "trend_bot"):
        s = bot_state(n)
        if s is None:
            res.append(("ATTENTION", f"{n} : pas de journal")); continue
        states.append(s)
        if s["ret"] <= BRICK_STOP:
            res.append(("ALERTE", f"{n} : {s['ret']:+.1%} depuis le départ, limite brique {BRICK_STOP:.0%} atteinte : SUGGESTION de réduire (non appliquée)"))
        elif s["ret"] <= BRICK_STOP / 2:
            res.append(("ATTENTION", f"{n} : {s['ret']:+.1%} depuis le départ (limite {BRICK_STOP:.0%})"))
        if s["age_h"] > STALE_H:
            res.append(("ATTENTION", f"{n} : dernier relevé il y a {s['age_h']:.0f} h"))
        if not s["monotone"]:
            res.append(("ALERTE", f"{n} : journal non chronologique (altération possible)"))
    trio = [s for s in states if s["name"] in ("turtle2_bot", "bab_bot", "carry_bot")]
    if len(trio) == 3:
        tot = sum(s["last"] for s in trio) / (3 * START_CAPITAL) - 1
        if tot <= TOTAL_STOP:
            res.append(("ALERTE", f"PORTEFEUILLE-01 : {tot:+.1%}, limite {TOTAL_STOP:.0%} atteinte : SUGGESTION de tout réduire (non appliquée)"))
        res.append(("INFO", f"PORTEFEUILLE-01 (tiers égaux) : {tot:+.2%} sur 600 $"))
    return states, res or [("OK", "bots dans leurs limites")]

def check_freshness(today: date) -> list[tuple[str, str]]:
    res = []
    d = FWD / "decisions.csv"
    if d.exists():
        df = pd.read_csv(d, usecols=["date", "late"])
        last = pd.to_datetime(df["date"]).max().date()
        lag = (today - last).days
        late = int(df["late"].astype(str).str.lower().eq("true").sum())
        res.append(("ATTENTION" if lag > 2 else "OK", f"décisions funding_xs : dernière {last} (retard {lag} j), {late} tardive(s) sur {len(df)}"))
    for c in ("BTC", "ETH", "SOL"):
        fs = sorted((FWD / "footprint" / c).glob("*.csv.gz"))
        if fs:
            last = date.fromisoformat(fs[-1].name[:10]); lag = (today - last).days
            res.append(("ATTENTION" if lag > 2 else "OK", f"footprint {c} : dernier jour {last} ({len(fs)} fichiers, retard {lag} j)"))
    return res

def web_context() -> tuple[dict | None, list[tuple[str, str]]]:
    """Lecture seule, un hôte, nombres uniquement. Échec toléré, jamais bloquant."""
    import urllib.request
    url = "https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=1d&limit=31"
    try:
        with urllib.request.urlopen(url, timeout=20) as r:
            k = json.loads(r.read())
        c = [float(x[4]) for x in k]
        if len(c) < 15 or any(not (v > 0) for v in c):
            raise ValueError("données inattendues")
        r1 = pd.Series(c).pct_change().dropna()
        ctx = dict(btc=c[-1], r7=c[-1] / c[-8] - 1, r30=c[-1] / c[0] - 1,
                   vol30=float(r1.std() * 365 ** .5), source="data-api.binance.vision")
        return ctx, [("INFO", f"BTC {ctx['btc']:,.0f} $ · 7 j {ctx['r7']:+.1%} · 30 j {ctx['r30']:+.1%} · volatilité 30 j {ctx['vol30']:.0%}/an")]
    except Exception as e:
        return None, [("ATTENTION", f"contexte web indisponible ({type(e).__name__}) : ignoré")]

def run() -> str:
    OUT.mkdir(exist_ok=True); (OUT / "rapports").mkdir(exist_ok=True)
    today = datetime.now(timezone.utc).date()
    sect = {"Intégrité des règles": check_integrity(), "Drapeaux STOP / erreurs": check_flags()}
    states, bres = check_bots()
    sect["Bots en simulation"] = bres
    sect["Fraîcheur des suivis"] = check_freshness(today)
    from .auditeur import audit
    sect["Auditeur : backtest contre simulation"] = audit()
    ctx, wres = web_context()
    sect["Contexte de marché (lecture seule, non utilisé pour décider)"] = wres
    alerts = sum(1 for s in sect.values() for lvl, _ in s if lvl == "ALERTE")
    warns = sum(1 for s in sect.values() for lvl, _ in s if lvl == "ATTENTION")
    L = [f"# Rapport du contrôleur : {datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S} UTC", "",
         f"**Alertes : {alerts} · attentions : {warns}.** Le contrôleur observe seulement : aucune règle, aucun ordre, aucune position n'a été modifié.", ""]
    for t, items in sect.items():
        L += [f"## {t}"] + [f"- **{lvl}** : {m}" for lvl, m in items] + [""]
    if states:
        L += ["## Valeurs des bots (départ 200 $)", "", "| Bot | Valeur | Depuis départ | Recul vs sommet | Relevés |", "|---|---|---|---|---|"]
        L += [f"| {s['name']} | {s['last']:.2f} $ | {s['ret']:+.2%} | {s['dd']:+.2%} | {s['n']} |" for s in states]
        L += [""]
    L += ["## Rappel", "Aucun verdict avant 2027-04-04/05 (signals/REGLE_DECISION.md). Le contrôleur ne peut que SIGNALER ou SUGGÉRER de réduire ; toute nouvelle règle passe par une fiche gelée et le test à deux étapes. Ceci n'est pas un conseil financier."]
    txt = "\n".join(L)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d_%H%M%S")   # un rapport par lancement
    rp = OUT / "rapports" / f"{stamp}.md"
    if not rp.exists():                                   # ajout seulement, jamais d'écrasement
        rp.write_text(txt)
    jf = OUT / "journal.csv"
    seen = set(pd.read_csv(jf)["date"].astype(str)) if jf.exists() else set()
    if str(today) not in seen:
        new = not jf.exists()
        with jf.open("a", newline="") as f:
            w = csv.writer(f)
            if new: w.writerow(["date", "alertes", "attentions", "btc", "pf01_ret"])
            trio = [s for s in states if s["name"] in ("turtle2_bot", "bab_bot", "carry_bot")]
            pf = sum(s["last"] for s in trio) / (3 * START_CAPITAL) - 1 if len(trio) == 3 else ""
            w.writerow([today, alerts, warns, ctx["btc"] if ctx else "", f"{pf:.5f}" if pf != "" else ""])
    return txt

if __name__ == "__main__":
    print(run())
