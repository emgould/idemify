"""Run from site/film. All generated media stays here until manually promoted."""
import base64
import os
from pathlib import Path
import subprocess
import sys

from playwright.sync_api import sync_playwright

if __name__ == "__main__":
    Path("frames").mkdir(exist_ok=True)
    Path("zoom").mkdir(exist_ok=True)
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", "calendar.mp4", "-t", "12",
        "-vf", "fps=24,scale=1080:-2,crop=1080:350:0:132", "-q:v", "2",
        "frames/b%03d.jpg",
    ], check=True)
    with sync_playwright() as w:
        browser = w.chromium.launch(executable_path=os.getenv("CHROMIUM"), args=["--disable-gpu"])
        page = browser.new_page()
        page.goto(Path("zoom.html").resolve().as_uri())
        page.evaluate('async()=>{await bot.decode(); await document.fonts.load("bold 48px Inter")}')
        for i in range(59, 610):
            data = page.evaluate("t => draw(t)", i / 24)
            Path(f"zoom/{i}.jpg").write_bytes(base64.b64decode(data))
        browser.close()
    for script in ("mix.py", "compose.py"):
        subprocess.run([sys.executable, script], check=True)
