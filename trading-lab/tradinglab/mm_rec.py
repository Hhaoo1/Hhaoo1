"""Enregistrement EN DIRECT du carnet et des transactions Hyperliquid (flux websocket), pour MESURER le market making.

Meilleur prix (flux `bbo`, une mise à jour par bloc ; le flux `l2Book` complet n'arrive que toutes les ~12 s, trop lent) : à chaque changement du
meilleur prix acheteur / vendeur ou de leur taille on garde : heure, prix et taille de chaque côté.
Transactions : toutes (heure, prix, taille, sens, identifiant). `side` vient d'Hyperliquid ; son sens exact (agresseur acheteur ou vendeur) est
VÉRIFIÉ par mm_sim.check_side() sur les données avant toute mesure.
Fichiers en ajout seulement : forward/mm/<crypto>/books_AAAA-MM-JJ.csv.gz et trades_AAAA-MM-JJ.csv.gz (gzip multi-membres, lisibles par pandas).
"""
from __future__ import annotations

import asyncio
import gzip
import json
import ssl
import time
from collections import defaultdict
from pathlib import Path

import websockets

URL = "wss://api.hyperliquid.xyz/ws"
DIR = Path("forward/mm")
COINS = ["BTC", "ETH", "SOL", "DOGE", "MEME"]
CA = "/root/.ccr/ca-bundle.crt"
BOOK_COLS = "t,bid_px,bid_sz,ask_px,ask_sz"
TRADE_COLS = "t,px,sz,side,tid"


def _day(ms: int) -> str:
    return time.strftime("%Y-%m-%d", time.gmtime(ms / 1000))


def book_row(d: dict):
    """Ligne du meilleur prix à partir d'un message bbo, ou None si un côté est vide."""
    bid, ask = d["bbo"]
    if not bid or not ask:
        return None
    return (d["time"], bid["px"], bid["sz"], ask["px"], ask["sz"])


class Sink:
    """Tampon par fichier ; écrit par blocs (ajout gzip)."""
    def __init__(self, root: Path):
        self.root, self.buf, self.last_book = root, defaultdict(list), {}
        self.n_books, self.n_trades = defaultdict(int), defaultdict(int)

    def book(self, coin: str, row: tuple):
        key = row[1:]                                     # on ne garde que les CHANGEMENTS du haut du carnet
        if self.last_book.get(coin) == key:
            return
        self.last_book[coin] = key
        self.buf[(coin, "books", _day(row[0]))].append(",".join(map(str, row)))
        self.n_books[coin] += 1

    def trade(self, coin: str, x: dict):
        self.buf[(coin, "trades", _day(x["time"]))].append(f"{x['time']},{x['px']},{x['sz']},{x['side']},{x['tid']}")
        self.n_trades[coin] += 1

    def flush(self):
        for (coin, kind, day), rows in self.buf.items():
            if not rows:
                continue
            f = self.root / coin / f"{kind}_{day}.csv.gz"
            f.parent.mkdir(parents=True, exist_ok=True)
            new = not f.exists()
            with gzip.open(f, "ab") as g:
                if new:
                    g.write((BOOK_COLS if kind == "books" else TRADE_COLS).encode() + b"\n")
                g.write(("\n".join(rows) + "\n").encode())
        self.buf = defaultdict(list)


async def record(coins: list[str], minutes: float, root: Path = DIR, url: str = URL) -> dict:
    sink = Sink(root)
    end = time.time() + minutes * 60
    seen = set()
    ctx = ssl.create_default_context(cafile=CA)
    while time.time() < end:
        try:
            async with websockets.connect(url, ssl=ctx, open_timeout=20, ping_interval=20, max_size=2 ** 22) as ws:
                for c in coins:
                    for ch in ({"type": "bbo", "coin": c}, {"type": "trades", "coin": c}):
                        await ws.send(json.dumps({"method": "subscribe", "subscription": ch}))
                last_flush = time.time()
                while time.time() < end:
                    m = json.loads(await asyncio.wait_for(ws.recv(), 30))
                    ch, d = m.get("channel"), m.get("data")
                    if ch == "bbo":
                        row = book_row(d)
                        if row:
                            sink.book(d["coin"], row)
                    elif ch == "trades":
                        for x in d:
                            if x["tid"] not in seen:                    # une reconnexion peut renvoyer les mêmes transactions
                                seen.add(x["tid"])
                                sink.trade(x["coin"], x)
                    if time.time() - last_flush > 30:
                        sink.flush(); last_flush = time.time()
        except (websockets.WebSocketException, asyncio.TimeoutError, OSError):
            sink.flush()
            await asyncio.sleep(2)                                      # reconnexion
    sink.flush()
    return {"books": dict(sink.n_books), "trades": dict(sink.n_trades)}


def run(minutes: float = 20.0, coins=COINS) -> str:
    out = asyncio.run(record(list(coins), minutes))
    return "\n".join(f"{c}: {out['trades'].get(c, 0):,} transactions, {out['books'].get(c, 0):,} changements du meilleur prix" for c in coins)
