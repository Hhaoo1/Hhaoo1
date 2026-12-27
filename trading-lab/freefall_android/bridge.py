#!/usr/bin/env python3
"""Pont Android (adb) pour le cerveau Freefall : capture l'écran, applique les clics. Non officiel, non audité.

Par défaut : DRY-RUN (capture l'écran, montre ce que le cerveau voudrait faire, ne touche à RIEN).
Mode réel : --live (+ confirmation tapée). Blocage des applications sensibles (banque, trading, portefeuilles).
Protocole : protocol/freefall-protocol.v1.json du dépôt Freefall (une WebSocket, enveloppes JSON + trames binaires).
Usage : python bridge.py --adb localhost:PORT --text "ouvre les paramètres"   (le cerveau doit déjà tourner : freefall serve ...)
"""
from __future__ import annotations
import argparse, asyncio, io, json, os, re, shlex, struct, subprocess, sys, time, uuid
import websockets
from PIL import Image

DENY = ("bank", "banque", "pay", "wallet", "binance", "bybit", "okx", "coinbase", "kraken", "hyperliquid", "metamask",
        "trust", "revolut", "paypal", "boursorama", "creditagricole", "bnp", "societegenerale", "lcl", "ledger", "phantom",
        "tradingview", "robinhood", "etoro", "crypto", "authenticator", "password", "keepass", "bitwarden", "lastpass")
KEYS = {"enter": 66, "return": 66, "back": 4, "escape": 4, "esc": 4, "home": 3, "tab": 61, "space": 62, "delete": 67,
        "backspace": 67, "up": 19, "down": 20, "left": 21, "right": 22, "pageup": 92, "pagedown": 93, "menu": 82, "recent": 187}

class Adb:
    def __init__(self, serial: str | None, adb: str = "adb"):
        self.base = [adb] + (["-s", serial] if serial else [])
    def run(self, *args: str, timeout=20) -> bytes:
        return subprocess.run(self.base + list(args), capture_output=True, timeout=timeout, check=True).stdout
    def size(self) -> tuple[int, int]:
        m = re.search(rb"(\d+)x(\d+)", self.run("shell", "wm", "size")); return int(m[1]), int(m[2])
    def png(self) -> bytes: return self.run("exec-out", "screencap", "-p", timeout=30)
    def foreground(self) -> str:
        out = self.run("shell", "dumpsys", "window").decode("utf8", "replace")
        m = re.search(r"mCurrentFocus=.*?\{[^ ]+ [^ ]+ ([\w.]+)/", out) or re.search(r"mFocusedApp=.*? ([\w.]+)/", out)
        return m[1] if m else ""

def jpeg(png: bytes, maxside=1280) -> tuple[bytes, int, int]:
    im = Image.open(io.BytesIO(png)).convert("RGB"); w, h = im.size; s = min(1.0, maxside / max(w, h))
    if s < 1: im = im.resize((int(w * s), int(h * s)))
    b = io.BytesIO(); im.save(b, "JPEG", quality=70); return b.getvalue(), im.size[0], im.size[1]

def env(t: str, data: dict, sid: str | None, clock: float) -> str:
    return json.dumps({"type": t, "id": uuid.uuid4().hex[:12], "session": sid, "ts": round(time.time() - clock, 3), "data": data})

class Bridge:
    def __init__(self, a):
        self.a, self.adb, self.sid, self.seq, self.clock = a, Adb(a.adb), None, 0, time.time()
        self.sw, self.sh = self.adb.size(); self.fw = self.fh = 0; self.done = 0; self.stop = False
    def to_screen(self, x, y): return int(x * self.sw / self.fw), int(y * self.sh / self.fh)
    async def frame(self, ws):
        j, self.fw, self.fh = jpeg(self.adb.png()); self.seq += 1; t = time.time() - self.clock
        await ws.send(env("media.frame.meta", {"seq": self.seq, "width": self.fw, "height": self.fh, "display": 1, "scale": 1, "changed_rect": [], "captured": round(t, 3)}, self.sid, self.clock))
        await ws.send(struct.pack(">BdI", 1, t, self.seq) + j)
    def guard(self) -> str | None:
        if not self.a.live: return None
        if self.stop or self.done >= self.a.max_actions: return "max_actions"
        try: fg = self.adb.foreground().lower()
        except Exception: fg = ""
        if not fg and self.a.no_app_block: fg = "?"
        if not fg and not self.a.no_app_block: return "bad_command"
        if not self.a.no_app_block and any(w in fg for w in DENY + tuple(x.lower() for x in self.a.deny)): return "secure_field"
        if self.a.no_app_block and any(w in fg for w in tuple(x.lower() for x in self.a.deny)): return "secure_field"
        return None
    def act(self, line: str):
        v, _, rest = line.strip().partition(" "); v = v.lower(); n = re.findall(r"-?\d+(?:\.\d+)?", rest)
        if v in ("click", "double") and len(n) >= 2:
            x, y = self.to_screen(float(n[0]), float(n[1]))
            for _ in range(2 if v == "double" else 1): self.adb.run("shell", "input", "tap", str(x), str(y))
        elif v == "drag" and len(n) >= 4:
            p = [self.to_screen(float(n[0]), float(n[1])), self.to_screen(float(n[2]), float(n[3]))]
            self.adb.run("shell", "input", "swipe", *map(str, p[0] + p[1]), "300")
        elif v == "scroll" and len(n) >= 4:
            x, y = self.to_screen(float(n[0]), float(n[1])); dy = float(n[3]); d = int(self.sh * 0.3)
            self.adb.run("shell", "input", "swipe", str(x), str(y), str(x), str(max(0, min(self.sh - 1, y - d if dy < 0 else y + d))), "250")
        elif v == "type":
            t = rest.strip().strip('"')
            if not t.isascii(): raise ValueError("bad_command")      # adb input text : ASCII seulement
            self.adb.run("shell", "input", "text", shlex.quote(t.replace(" ", "%s")))
        elif v == "press":
            for k in re.split(r"[+\s]+", rest.strip().lower()):
                if k not in KEYS: raise ValueError("bad_command")
                self.adb.run("shell", "input", "keyevent", str(KEYS[k]))
        elif v == "wait": time.sleep(min(10, float(n[0]) / 1000 if n else 1))
        elif v in ("move", "say", "done", "note", "task", "inspect", "point", "point_at"): pass
        else: raise ValueError("bad_command")           # open, éléments d'accessibilité, etc. : non pris en charge, refusés
    async def run(self):
        mode = "background" if self.a.live else "dry-run"
        async with websockets.connect(self.a.url, max_size=None) as ws:
            await ws.send(env("session.create", {"client": "android-adb-bridge", "mode": mode, "modes": [mode], "capture": "screen", "platform": "linux",
                "confirmations": True, "input_backend": "adb", "capabilities": [],
                "displays": [{"id": 1, "width_pt": self.sw, "height_pt": self.sh, "scale": 1, "origin": [0, 0]}]}, None, self.clock))
            sent = False; end = time.time() + self.a.seconds
            while time.time() < end and not self.stop:
                try: m = await asyncio.wait_for(ws.recv(), 5)
                except asyncio.TimeoutError:
                    await self.frame(ws); continue
                if isinstance(m, bytes): continue
                e = json.loads(m); t, d = e["type"], e["data"]
                if t == "session.created":
                    self.sid = d["session"]; print("session", self.sid, "| cerveau", d.get("brain"), "| mode", mode, flush=True)
                    await self.frame(ws)
                    if not sent: await ws.send(env("input.text.append", {"text": self.a.text}, self.sid, self.clock)); sent = True
                elif t == "computer.commands":
                    res = []
                    for c in d["cmds"]:
                        at = round(time.time() - self.clock, 3); why = self.guard()
                        if not self.a.live:
                            print("  [dry-run]", c["line"], flush=True); res.append({"cmd_id": c["cmd_id"], "ok": True, "at": at, "observed": {"via": "dry-run", "planned": [c["line"]]}}); continue
                        if why: print("  REFUSÉ", why, c["line"], flush=True); res.append({"cmd_id": c["cmd_id"], "ok": False, "at": at, "error": why}); continue
                        try: self.act(c["line"]); self.done += 1; print("  fait :", c["line"], flush=True); res.append({"cmd_id": c["cmd_id"], "ok": True, "at": at, "observed": {"via": "adb"}})
                        except Exception as ex: res.append({"cmd_id": c["cmd_id"], "ok": False, "at": at, "error": "bad_command"}); print("  erreur", c["line"], repr(ex)[:80], flush=True)
                    await ws.send(env("computer.command.results", {"results": res}, self.sid, self.clock)); await asyncio.sleep(0.6); await self.frame(ws)
                elif t in ("say", "task.updated", "error", "confirm.request"):
                    print(" ", t, json.dumps(d, ensure_ascii=False)[:200], flush=True)
                    if t == "confirm.request": await ws.send(env("confirm.reply", {"id": d.get("id"), "allow": False}, self.sid, self.clock))   # pas d'interface : refus
                    if t == "task.updated" and d.get("state") in ("done", "failed", "stopped", "cancelled"): break

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--adb", help="adresse adb, ex. localhost:41234 (sinon l'appareil par défaut)"); p.add_argument("--url", default="ws://127.0.0.1:8765/v1/session")
    p.add_argument("--text", required=True); p.add_argument("--seconds", type=int, default=90)
    p.add_argument("--live", action="store_true", help="AGIT réellement (clics et saisie)"); p.add_argument("--max-actions", type=int, default=10)
    p.add_argument("--no-app-block", action="store_true", help="DÉSACTIVE le blocage des applis banque/trading/portefeuilles (à vos risques)")
    p.add_argument("--deny", nargs="*", default=[], help="fragments de nom d'application à bloquer en plus")
    a = p.parse_args()
    if a.live and input("MODE RÉEL : le pont va cliquer sur votre téléphone. Tapez OUI pour continuer : ").strip() != "OUI": sys.exit("annulé")
    if a.live and a.no_app_block and input("Blocage des applis bancaires/trading DÉSACTIVÉ : le pont pourra y cliquer, y saisir du texte, valider un paiement ou un ordre. Tapez JE COMPRENDS : ").strip() != "JE COMPRENDS": sys.exit("annulé")
    try: asyncio.run(Bridge(a).run())
    except KeyboardInterrupt: print("arrêté")
if __name__ == "__main__": main()
