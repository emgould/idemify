"""Regenerate the checked-in social card with Playwright from the repo root."""
from base64 import b64decode, b64encode
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = browser.new_page()
    data = page.evaluate("""async ([logo, font]) => {
        const img = new Image()
        img.src = 'data:image/svg+xml;base64,' + logo
        await img.decode()
        document.fonts.add(await new FontFace('Inter', 'url(data:font/ttf;base64,' + font + ')').load())
        const canvas = document.createElement('canvas')
        canvas.width = 1200
        canvas.height = 630
        const ctx = canvas.getContext('2d')
        const bg = ctx.createLinearGradient(0, 630, 1200, 0)
        bg.addColorStop(0, '#0c1c35')
        bg.addColorStop(1, '#13486a')
        ctx.fillStyle = bg
        ctx.fillRect(0, 0, 1200, 630)
        ctx.drawImage(img, 76, 66, 94, 94)
        ctx.fillStyle = 'white'
        ctx.font = '46px Inter'
        ctx.fillText('Idemify', 185, 130)
        ctx.font = '86px Inter'
        ctx.fillText('Two agents.', 80, 295)
        ctx.fillText('One shared file ID.', 80, 395)
        ctx.fillStyle = '#66e6d5'
        ctx.font = '40px monospace'
        ctx.fillText('idemify:file/google.com/items/abc', 84, 535)
        return canvas.toDataURL()
    }""", [b64encode(Path(f).read_bytes()).decode() for f in
           ('assets/logo.svg', 'site/fonts/Inter_700Bold.ttf')])
    Path('site/social.png').write_bytes(b64decode(data.split(',')[1]))
    browser.close()
