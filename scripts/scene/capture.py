"""Serve the banner scene and store the frames it sends back.

    python scripts/scene/capture.py           serve on http://localhost:8766/scripts/scene/
    python scripts/scene/capture.py --encode  turn .frames/*.png into animated WebP

In the page's console: await record(20, "dark"), then the same with
?theme=light and "light". Needs Pillow for --encode.
"""

import re
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FRAMES = ROOT / ".frames"


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *args):
        pass

    def do_POST(self):
        name = re.fullmatch(r"/frame/([a-z]+(?:-[a-z0-9]+)*\.png)", self.path)
        size = int(self.headers.get("Content-Length", 0))
        if not name or not 0 < size < 20_000_000:
            self.send_error(400)
            return
        FRAMES.mkdir(exist_ok=True)
        (FRAMES / name.group(1)).write_bytes(self.rfile.read(size))
        self.send_response(204)
        self.end_headers()


def encode() -> None:
    from PIL import Image, ImageDraw

    # 64 frames at 960px keeps the banner around 1 MB per theme; GitHub shows it under 900px anyway.
    for theme in ("dark", "light"):
        raw = [Image.open(f).convert("RGB") for f in sorted(FRAMES.glob(f"{theme}-[0-9]*.png"))]
        frames = [raw[round(i * (len(raw) - 1) / 63)] for i in range(64)]
        w0, h0 = frames[0].size
        w, h = 960, round(h0 * 960 / w0)
        mask = Image.new("L", (w * 4, h * 4), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, w * 4 - 1, h * 4 - 1), 72, fill=255)
        mask = mask.resize((w, h), Image.LANCZOS)
        frames = [f.resize((w, h), Image.LANCZOS) for f in frames]
        for f in frames:
            f.putalpha(mask)
        out = ROOT / "assets" / theme / "banner.webp"
        frames[2].save(out.with_name("banner-still.webp"), quality=86)   # shown for prefers-reduced-motion
        frames[0].save(out, save_all=True, append_images=frames[1:], duration=81, loop=0, quality=54, method=4)
        print(out.name, theme, len(frames), "frames", out.stat().st_size // 1024, "KB")
    # Poses for the SVGs. See make_sprites.py for the exact calls.
    scene = ROOT / "scripts" / "scene"
    pose = Image.open(FRAMES / "sprite-swing.png").convert("RGBA").transpose(Image.FLIP_LEFT_RIGHT)
    pose.resize((208, 360), Image.LANCZOS).save(scene / "spidey-swing.webp", quality=88)
    Image.open(FRAMES / "sprite-hang.png").convert("RGBA").resize((260, 390), Image.LANCZOS).save(
        scene / "spidey-hang.webp", quality=88)


if __name__ == "__main__":
    if "--encode" in sys.argv:
        encode()
    else:
        ThreadingHTTPServer(("127.0.0.1", 8766), Handler).serve_forever()
