"""Render a preview from the local WebGL scene with a thermal-event and load overlay."""

from pathlib import Path
from playwright.sync_api import sync_playwright
import os, json, shutil, math, subprocess, base64, time, sys

root = Path(__file__).resolve().parent
out = root / "results"
dest = Path(os.environ.get("L", "/tmp"))
src = (out / "ASRC-168-Route-Replay.html").read_text()
html = src.replace('addEventListener("resize",draw);', (root / "film.js").read_text())
T = json.loads((out / "metrics.json").read_text())["duration_s"]
fps = 16
frames = math.ceil(T / 48 * fps) + 1
with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path=shutil.which("chromium"),
        args=[
            "--no-sandbox",
            "--enable-unsafe-swiftshader",
            "--use-angle=swiftshader",
            "--disable-dev-shm-usage",
        ],
    )
    ctx = b.new_context(offline=True, viewport={"width": 1400, "height": 920})
    page = ctx.new_page()
    page.on("pageerror", lambda e: print(str(e)))
    page.set_content(html, wait_until="domcontentloaded")
    page.wait_for_function("typeof window.movieFrame==='function'")

    def sample(t):
        return base64.b64decode(page.evaluate("t=>movieFrame(t)", t))

    start = time.monotonic()
    for i, t in enumerate([0, 679, 1550, 2303, T]):
        (dest / f"movie{i}.jpg").write_bytes(sample(t))
    print("Five trial frames", round(time.monotonic() - start, 3), flush=True)
    if "--test" not in sys.argv:
        name = out / "ASRC-168-Route-Preview.mp4"
        proc = subprocess.Popen(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-f",
                "image2pipe",
                "-vcodec",
                "mjpeg",
                "-framerate",
                str(fps),
                "-i",
                "-",
                "-c:v",
                "libx264",
                "-threads",
                "2",
                "-preset",
                "veryfast",
                "-crf",
                "17",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(name),
            ],
            stdin=subprocess.PIPE,
        )
        for i in range(frames):
            frame = sample(min(T, 48 * i / fps))
            proc.stdin.write(frame)
            if i % 90 == 0:
                print(
                    "Rendered",
                    i,
                    frames,
                    round(time.monotonic() - start, 2),
                    flush=True,
                )
        proc.stdin.write(frame * fps * 2)
        proc.stdin.close()
        assert proc.wait() == 0
        print("Finished", name.name)
    b.close()
