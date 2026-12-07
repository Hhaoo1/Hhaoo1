"""Collecte LECTURE SEULE des flux publics Hyperliquid (transactions + carnet L2) pour la simulation MM-01. Aucun ordre, aucune clé."""
from __future__ import annotations

import asyncio
import gzip
import json
import time
from pathlib import Path

COINS = ["BTC", "ETH", "SOL"]
WS = "wss://api.hyperliquid.xyz/ws"
DIR = Path("forward/mm")


async def collect(minutes: float, directory: Path = DIR, coins=COINS) -> dict:
    import websockets
    directory.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%dT%H%M%S", time.gmtime())
    path = directory / f"flux_{stamp}.jsonl.gz"
    n = {"trades": 0, "l2Book": 0}
    end = time.time() + minutes * 60
    with gzip.open(path, "wt") as f:
        while time.time() < end:
            try:
                async with websockets.connect(WS, open_timeout=15, ping_interval=20) as ws:
                    for c in coins:
                        for t in ("trades", "l2Book"):
                            await ws.send(json.dumps({"method": "subscribe", "subscription": {"type": t, "coin": c}}))
                    while time.time() < end:
                        m = json.loads(await asyncio.wait_for(ws.recv(), 30))
                        ch = m.get("channel")
                        if ch in n:
                            now = int(time.time() * 1000)
                            if ch == "trades":
                                rows = [[x["coin"], int(x["time"]), float(x["px"]), float(x["sz"]), x["side"]] for x in m["data"]]
                            else:
                                d = m["data"]
                                rows = [[d["coin"], int(d["time"]), [[float(l["px"]), float(l["sz"])] for l in d["levels"][0][:5]],
                                         [[float(l["px"]), float(l["sz"])] for l in d["levels"][1][:5]]]]
                            f.write(json.dumps({"k": ch, "r": now, "d": rows}) + "\n")
                            n[ch] += len(rows)
            except Exception as e:                       # coupure : on se reconnecte (le trou sera visible dans les horodatages)
                f.write(json.dumps({"k": "gap", "r": int(time.time() * 1000), "d": str(e)[:80]}) + "\n")
                await asyncio.sleep(2)
    return {"fichier": str(path), **n}


def main(minutes: float = 60):
    print(asyncio.run(collect(minutes)))
