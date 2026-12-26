"""Render the transparent pose stills the SVGs reuse (run capture.py first, then --encode).

    python scripts/scene/make_sprites.py
"""

from playwright.sync_api import sync_playwright

POSES = [
    ("hang", "window.sprite('hang', 520, 780, .22, 5.2, Math.PI, 0, false, ['open', 'open'])"),
    ("swing", "window.sprite('swing', 520, 900, .6, 5.4, 0, .12)"),
]

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    page = browser.new_page()
    page.goto("http://127.0.0.1:8766/scripts/scene/?theme=dark&t=0.9")
    page.wait_for_function("window.ready === true", timeout=90000)
    for name, call in POSES:
        print(name, page.evaluate(f"async () => {{ const r = {call}; await window.still('sprite-{name}'); return r; }}"))
    browser.close()
