"""Screenshot the interactive deck for the README and link previews.

Serves docs/ on a free local port, drives headless Chrome through the DevTools protocol in
real time (so every slide transition and chart animation has finished), and writes:

  docs/assets/slide-<n>.png   1600x900 screenshots of selected slides
  docs/assets/preview.png     1200x630 social/link-preview image (og:image)
  docs/assets/tour.gif        960x540 animated tour of the deck

Run from the project root:  python python/capture_screenshots.py
Needs Chrome or Edge and the `websockets` and `Pillow` packages.
"""
from __future__ import annotations

import asyncio
import base64
import functools
import http.server
import json
import shutil
import socket
import subprocess
import tempfile
import threading
import time
import urllib.request
from io import BytesIO
from pathlib import Path

import websockets
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
ASSETS = DOCS / "assets"
BROWSERS = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"]
README_SLIDES = [1, 4, 7, 8, 10, 12]               # hero, fan, calculator, earnings, drift, validation
TOUR_SLIDES = [1, 2, 4, 6, 7, 8, 9, 10, 11, 12, 14]
WAIT_S = 4.5


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def serve_docs(port: int):
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(DOCS))
    handler.log_message = lambda *a, **k: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


async def capture(ws_url: str, url: str, slides: list[int]) -> dict[int, bytes]:
    out = {}
    async with websockets.connect(ws_url, max_size=50_000_000) as ws:
        n = 0

        async def cmd(method, **params):
            nonlocal n
            n += 1
            my = n
            await ws.send(json.dumps({"id": my, "method": method, "params": params}))
            while True:
                m = json.loads(await ws.recv())
                if m.get("id") == my:
                    return m.get("result", {})

        await cmd("Emulation.setDeviceMetricsOverride", width=1600, height=900, deviceScaleFactor=1, mobile=False)
        await cmd("Emulation.setEmulatedMedia", features=[{"name": "prefers-color-scheme", "value": "light"}])
        await cmd("Page.enable")
        await cmd("Page.navigate", url=url + "#1")
        await asyncio.sleep(WAIT_S)
        for s in slides:
            await cmd("Runtime.evaluate", expression=f"location.hash = '#{s}'")
            await asyncio.sleep(WAIT_S)
            shot = await cmd("Page.captureScreenshot", format="png")
            out[s] = base64.b64decode(shot["data"])
            print(f"captured slide {s}", flush=True)
    return out


def main():
    exe = next((b for b in BROWSERS if Path(b).exists()), None)
    if exe is None:
        raise SystemExit("Chrome/Edge not found")
    port, dbg = free_port(), free_port()
    srv = serve_docs(port)
    profile = Path(tempfile.mkdtemp(prefix="nvda-shots-"))
    proc = subprocess.Popen([exe, "--headless=new", f"--remote-debugging-port={dbg}", "--hide-scrollbars",
                             f"--user-data-dir={profile}", "--window-size=1600,900", "about:blank"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            try:
                tabs = json.load(urllib.request.urlopen(f"http://127.0.0.1:{dbg}/json"))
                page = next(t for t in tabs if t["type"] == "page")
                break
            except Exception:
                time.sleep(0.2)
        else:
            raise SystemExit("could not reach headless Chrome")
        slides = sorted(set(README_SLIDES) | set(TOUR_SLIDES))
        shots = asyncio.run(capture(page["webSocketDebuggerUrl"], f"http://127.0.0.1:{port}/index.html", slides))
    finally:
        proc.terminate()
        srv.shutdown()
        time.sleep(0.5)
        shutil.rmtree(profile, ignore_errors=True)

    ASSETS.mkdir(parents=True, exist_ok=True)
    imgs = {s: Image.open(BytesIO(b)).convert("RGB") for s, b in shots.items()}
    for s in README_SLIDES:
        imgs[s].quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) \
            .save(ASSETS / f"slide-{s:02d}.png", optimize=True)
    # link preview: 1200x630 crop of the fan chart slide
    fan = imgs[4]
    w, h = fan.size
    ch = int(w * 630 / 1200)
    fan.crop((0, (h - ch) // 2, w, (h - ch) // 2 + ch)).resize((1200, 630), Image.LANCZOS).save(ASSETS / "preview.png", optimize=True)
    frames = [imgs[s].resize((960, 540), Image.LANCZOS).quantize(colors=128, method=Image.Quantize.MEDIANCUT,
                                                                   dither=Image.Dither.NONE) for s in TOUR_SLIDES]
    frames[0].save(ASSETS / "tour.gif", save_all=True, append_images=frames[1:], duration=2600, loop=0, optimize=True)
    total = sum(p.stat().st_size for p in ASSETS.iterdir())
    print(f"wrote {len(list(ASSETS.iterdir()))} files to docs/assets ({total / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
