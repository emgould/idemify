import os
from PIL import Image, ImageDraw, ImageFont
from functools import lru_cache
import numpy as np, sys, math, subprocess as sp
W, H = (1280, 720)
white = '#f3f8ff'
mint = '#6cf0d7'
ice = '#9ecaff'
gray = '#a5bad6'
amber = '#ffcf82'
red = '#ff9998'
navy = '#0a1931'
panel = '#112743'
line = '#2b496a'
logo = Image.open('logo.png').convert('RGBA')
Y, X = np.mgrid[:H, :W]
v = np.exp(-((X - 640) ** 2 / 310000 + (Y - 280) ** 2 / 180000))
bg = Image.fromarray(np.uint8(np.stack([5 + 10 * v, 13 + 32 * v, 30 + 47 * v], axis=2)))
d = ImageDraw.Draw(bg)
for x in range(0, W, 28):
    for y in range(0, H, 28):
        d.point((x, y), '#366086')

@lru_cache(None)
def font(n, b):
    return ImageFont.truetype(os.getenv('IDEMIFY_MONO_FONT', '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf') if b == 2 else 'Inter_' + ('700Bold' if b else '400Regular') + '.ttf', n)

def ease(x):
    x = max(0, min(1, x))
    return x * x * (3 - 2 * x)

def tx(im, x, y, s, n, c=white, b=1, anc='mm'):
    d = ImageDraw.Draw(im)
    d.text((round(x), round(y)), s, font=font(n, b), fill=c, anchor=anc)

def box(im, x, y, w, h, r=20, fill=panel, bd=line):
    ImageDraw.Draw(im).rounded_rectangle((x, y, x + w, y + h), r, fill, bd, 2)

def brand(im, p):
    n = round(120 - 70 * p)
    sz = round(84 - 55 * p)
    x = round(640 * (1 - p) + 148 * p)
    y = round(290 * (1 - p) + 54 * p)
    offset = round((font(sz, 1).getlength('Idemify') + n + 12) / 2)
    icon = logo.resize((n, n), Image.Resampling.LANCZOS)
    im.paste(icon, (x - offset, y - n // 2), icon)
    tx(im, x - offset + n + 12, y, 'Idemify', sz, white, 1, 'lm')

def key(im, uri, y=610, reveal=1, n=28):
    parts = uri.split('/')
    parts[0:1] = ['idemify:', parts[0][8:]]
    x = (W - font(n, 2).getlength(uri)) / 2
    for i, s in enumerate(parts):
        if i > 1:
            s = '/' + s
        f = ease(reveal * (len(parts) + 1) - i)
        c = mint if i == 0 else ice if i == 1 else amber if i == len(parts) - 1 else white
        if f:
            tx(im, x, y + 12 * (1 - f), s[:math.ceil(len(s) * f)], n, c, 2, 'lm')
        x += font(n, 2).getlength(s)

def tag(im, s):
    tx(im, 1218, 55, s, 21, mint, 2, 'rm')

def pill(im, x, y, s, c, w):
    box(im, x - w // 2, y - 26, w, 52, 26, c, c)
    tx(im, x, y, s, 22, navy)

def footage(im, name, k):
    a = Image.open('frames/%s%03d.jpg' % (name, k))
    im.paste(a, (100, 196), mask)
mask = Image.new('L', (1080, 350))
ImageDraw.Draw(mask).rounded_rectangle((0, 0, 1079, 349), 32, 255)
uri = 'idemify:calendar/google.com/collections/work/events/42'
act = 'idemify:action/acme.example/payment/refund'

def intro(t):
    a = bg.copy()
    key(a, uri, 415, (t - 0.65) / 1.92, 30)
    return a

def meet(t):
    a = bg.copy()
    tag(a, '01   /   COORDINATION')
    title = 'Move the board meeting to 11.' if t < 9.65 else 'Are they changing the same meeting?' if t < 13.35 else 'One meeting. One shared URI.' if t < 18 else 'Who goes first?'
    tx(a, 640, 134, title, 48)
    footage(a, 'b', min(288, max(1, int((t - 13.35) * 24) + 1)))
    if t < 13.35:
        tx(a, 250, 609, 'Board meeting', 31, mint)
        tx(a, 1030, 609, 'Event 42', 31, ice)
        tx(a, 640, 609, '10 AM   →   11 AM', 30)
    else:
        key(a, uri, 645, (t - 13.35) / 1.6)
        if t > 18:
            tx(a, 300, 582, 'Lock granted' if t < 22 else 'Updated once', 27, mint)
            tx(a, 980, 582, 'Waiting for lock' if t < 22 else 'Rechecked · No edit needed', 27, ice)
    return a

def ask(t):
    a = bg.copy()
    tag(a, '02   /   APPROVAL')
    tx(a, 640, 138, 'A lock gives you a turn.' if t < 26.95 else 'May this assistant move the meeting?', 47)
    box(a, 160, 215, 960, 316, 28)
    box(a, 218, 269, 160, 168, 19, '#e4f5ff', '#e4f5ff')
    box(a, 218, 269, 160, 45, 10, '#3875cd', '#3875cd')
    tx(a, 298, 291, 'TODAY', 21)
    tx(a, 298, 376, '11 AM' if t < 30.4 else '12 PM', 39, navy)
    tx(a, 431, 288, 'Board meeting', 40, white, 1, 'lm')
    tx(a, 433, 355, '11 AM   →   Noon' if t > 26.95 else 'Calendar access requires permission.', 29, gray, 0, 'lm')
    if t < 26.95:
        pill(a, 600, 444, 'Permission required', amber, 340)
    elif t < 30.35:
        pill(a, 549, 444, 'Allow once', mint, 237)
        pill(a, 874, 444, 'Deny', ice, 198)
        r = round(8 + 16 * ease((t - 29.7) / 0.6))
        ImageDraw.Draw(a).ellipse((632 - r, 454 - r, 632 + r, 454 + r), outline=white, width=3)
    else:
        pill(a, 679, 444, 'Approved for this change only', mint, 496)
    key(a, uri, 645)
    tx(a, 640, 578, 'Other meetings stay protected.' if t > 31.35 else 'One assistant   /   One meeting   /   One change', 26, ice)
    return a

def policy(t):
    a = bg.copy()
    tag(a, '03   /   CORPORATE GOVERNANCE')
    tx(a, 640, 133, 'Who can approve a refund?' if t >= 38 else 'Your company defines the rules.', 48)
    tx(a, 640, 210, 'Acme   /   Private action   ·   Experimental taxonomy', 24, gray)
    key(a, act, 265, (t - 34.4) / 1.4, 31)
    box(a, 100, 318, 1080, 288, 26)
    tx(a, 152, 373, 'Support assistant', 28, white, 1, 'lm')
    tx(a, 1128, 373, 'Invoice 42', 26, ice, 1, 'rm')
    for i, (amount, decision, col, start) in enumerate([('$45', 'Allowed', mint, 40.35), ('$500', 'Finance approval required', amber, 44.8)]):
        y = 456 + i * 90
        if t > start:
            ImageDraw.Draw(a).line((150, y - 44, 1130, y - 44), line, 2)
            tx(a, 152, y, amount, 37, white, 1, 'lm')
            if t > start + 0.63:
                tx(a, 1128, y + round((1 - ease((t - start - 0.63) / 0.44)) * 14), decision, 29, col, 1, 'rm')
    if t < 40.35:
        tx(a, 640, 485, 'Refunds above $100 require approval.', 34)
    tx(a, 640, 653, 'Company policy   /   Support can refund up to $100', 25, gray)
    return a

def payroll(t):
    a = bg.copy()
    tag(a, '03   /   CORPORATE GOVERNANCE')
    tx(a, 640, 143, 'Can support change payroll?', 48)
    key(a, 'idemify:action/acme.example/payroll/adjust', 256, 1, 31)
    for i, (who, what, c) in enumerate([('Support assistant', 'Denied', red), ('HR assistant', 'Payroll lead approval required', amber)]):
        y = 329 + i * 130
        box(a, 100, y, 1080, 105)
        tx(a, 150, y + 52, who, 29, white, 1, 'lm')
        tx(a, 1129, y + 52, what, 27, c, 1, 'rm')
    tx(a, 640, 642, 'Private action   ·   Experimental taxonomy', 24, gray)
    return a

def recap(t):
    a = bg.copy()
    tag(a, 'IDEMIFY   /   OPEN STANDARD')
    tx(a, 640, 145, 'What does the agent want to do?', 48)
    for i, (what, ident) in enumerate([('RESOURCE', 'idemify:file/google.com/items/invoice-42'), ('ACTION  ·  EXPERIMENTAL', act)]):
        y = 230 + i * 147
        tx(a, 640, y, what, 22, ice, 2)
        key(a, ident, y + 58, (t - 51.55 - i * 1.18) / 0.92, 29)
    if t > 54.8:
        pill(a, 640, 582, 'Your application enforces the rules.', mint, 620)
    return a

def network(t):
    return Image.open(f'zoom/{round(t * 24)}.jpg').resize((1280, 720), Image.Resampling.LANCZOS)
scenes = [(0, intro), (2.48, network), (24.85, meet), (35.37, ask), (45.08, policy), (59.58, payroll), (62.81, recap)]

def draw(t):
    i = max((i for i, (s, _) in enumerate(scenes) if t >= s))
    start, fn = scenes[i]
    a = fn(t if i < 2 else t - 11.5)
    f = ease((t - start) / (0.94 if i in [1, 7] else 0.54))
    if i and f < 1:
        a = Image.blend(scenes[i - 1][1](min(t, 25.35) if i < 3 else t - 11.5), a, f)
    brand(a, ease((t - 2.43) / 0.99) - ease((t - 68.72) / 0.94))
    ImageDraw.Draw(a).rectangle((0, 716, int(1280 * t / 75.5), 719), mint)
    return a

def kits(t):
    a = bg.copy()
    tag(a, 'INITIAL RELEASE   /   DEVELOPER PREVIEW')
    tx(a, 640, 159, 'Four SDKs. The same URI.', 55)
    key(a, uri, 290, min(1, (t - 68.9) / 1.24), 30)
    d = ImageDraw.Draw(a)
    for i, (lang, col) in enumerate(zip(['Rust', 'Go', 'TypeScript', 'Python'], [amber, mint, ice, white])):
        x = 226 + 276 * i
        f = ease((t - 69.5 - i * 0.36) / 0.53)
        d.line((640, 339, x, 339, x, 339 + int(f * 83)), line, 4)
        d.ellipse((x - 6, 333 + int(f * 83), x + 6, 345 + int(f * 83)), col)
        if f:
            z = round(435 + 15 * (1 - f))
            box(a, x - 123, z, 246, 105, 18, panel, col)
            tx(a, x, z + 52, lang, 36, col)
    tx(a, 640, 619, 'Each SDK builds the same URI from the same inputs.', 27, gray, 0)
    return a

def org(t):
    a = bg.copy()
    tag(a, 'IDEMIFY   /   OPEN STANDARD')
    f = ease((t - 78.7) / 1.14)
    x = 640 - int(f * 327)
    if t < 78.83:
        tx(a, 640, 147, 'Keep it entirely private.', 52)
    else:
        tx(a, 640, 147, 'Share a common language.', 52)
    d = ImageDraw.Draw(a)
    if f > 0:
        d.line((x, 350, 1280 - x, 350), mint, 4)
        for j in range(3):
            u = int(x + (1280 - 2 * x) * ((t * 0.51 + j / 3) % 1))
            d.ellipse((u - 8, 342, u + 8, 358), white)
    for k, (name, hue) in enumerate([('Acme', mint), ('Northstar', ice)]):
        if k and (not f):
            continue
        cx = x if not k else 1280 - x + int(630 * (1 - f))
        box(a, cx - 226, 233, 452, 228, 26, panel, hue)
        tx(a, cx, 293, name, 40, hue)
        tx(a, cx, 362, 'Private registry', 27)
        tx(a, cx, 405, 'Local policy', 25, gray, 0)
    if not f:
        tx(a, 640, 561, 'No central platform to join.', 36, mint)
        tx(a, 640, 619, 'Your definitions and data stay with you.', 26, gray, 0)
    elif f > 0.5:
        tx(a, 640, 529, 'Shared public definition   /   Email recipient', 26, ice)
        key(a, 'idemify:mail/recipients/alex%40example.org', 593, (t - 79.36) / 1.52, 30)
        tx(a, 640, 659, 'Each company applies its own rules.', 23, gray, 0)
    return a

def closing(t):
    a = bg.copy()
    tx(a, 640, 420, 'An open URI standard', 54, mint)
    tx(a, 640, 506, 'For any company. Across providers.', 40, white)
    tx(a, 640, 621, 'idemify.org', 32, ice, 2)
    return a

def frame(t):
    if t < 68.7:
        a = draw(t)
    else:
        if t < 74.67:
            a = Image.blend(recap(t - 11.5), kits(t), ease((t - 68.7) / 0.54))
        elif t < 84.3:
            a = Image.blend(kits(t), org(t), ease((t - 74.67) / 0.48))
        else:
            a = Image.blend(org(t), closing(t), ease((t - 84.3) / 0.77))
        brand(a, 1 - ease((t - 84.3) / 0.85))
    d = ImageDraw.Draw(a)
    d.rectangle((0, 716, 1279, 719), '#06152a')
    d.rectangle((0, 716, int(1280 * t / 90.5), 719), mint)
    return a
if __name__ == '__main__':
    p = sp.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1280x720 -r 24 -i - -i final.wav -i final.srt -map 0:v -map 1:a -map 2:s -c:v libx264 -preset veryfast -threads 5 -crf 17 -pix_fmt yuv420p -c:a aac -b:a 128k -c:s mov_text -metadata:s:s:0 language=eng -disposition:s:0 0 -movflags +faststart release.mp4'.split(), stdin=sp.PIPE)
    for j in range(2172):
        p.stdin.write(frame(j / 24).tobytes())
    p.stdin.close()
    sys.exit(p.wait())
