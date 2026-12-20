# Aaj Ki News: "Top 5 news" countdown reel (Punjabi "pa" or Hindi "hi"), rendered for every social format.
# Usage: python3 -I tools/top5.py story.json [formats]
#   formats: comma list of 9x16,4x5,1x1,16x9 (default: all)
# story.json keys: lang ("pa"|"hi", default pa), out_dir, slug, date, title, labels{optional overrides},
#                  stories[{n, tag, short, headline, facts[], source}]
# Writes <out_dir>/<slug>-<fmt>.mp4 and <slug>-<fmt>-cover.jpg. Music is the original synth track from music.py.
import json, sys, os, math, subprocess
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(HERE, "assets")
LB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
LR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SCRIPT = {"pa": "Gurmukhi", "hi": "Devanagari"}
# On-screen labels per language. Any key can be overridden with "labels" in the story JSON.
# {n} = story number, {total} = number of stories.
LABELS = {
 "pa": dict(header="ਪੰਜਾਬ ਦੀਆਂ ਵੱਡੀਆਂ ਖ਼ਬਰਾਂ", source="ਸਰੋਤ: ", news_no="ਖ਼ਬਰ ਨੰਬਰ", news_no_n="ਖ਼ਬਰ ਨੰਬਰ {n}",
            news_frac="ਖ਼ਬਰ {n}/{total}", of_top="ਅੱਜ ਦੀਆਂ ਟਾਪ {total} 'ਚੋਂ", intro_pill="ਪੂਰੀ ਖ਼ਬਰ, ਸਿਰਫ਼ 60 ਸਕਿੰਟਾਂ ਵਿੱਚ",
            outro1="ਹਰ ਵੱਡੀ ਖ਼ਬਰ ਸਭ ਤੋਂ ਪਹਿਲਾਂ ਪਾਉਣ ਲਈ", outro2="'Aaj Ki News' ਨੂੰ ਹੁਣੇ ਫ਼ਾਲੋ ਕਰੋ",
            buttons="ਲਾਈਕ  •  ਸ਼ੇਅਰ  •  ਫ਼ਾਲੋ", watch="▶ ਪੂਰੀ ਖ਼ਬਰ ਦੇਖੋ"),
 "hi": dict(header="देश की बड़ी ख़बरें", source="स्रोत: ", news_no="ख़बर नंबर", news_no_n="ख़बर नंबर {n}",
            news_frac="ख़बर {n}/{total}", of_top="आज की टॉप {total} में से", intro_pill="पूरी ख़बर, सिर्फ़ 60 सेकंड में",
            outro1="हर बड़ी ख़बर सबसे पहले पाने के लिए", outro2="'Aaj Ki News' को अभी फ़ॉलो करें",
            buttons="लाइक  •  शेयर  •  फ़ॉलो", watch="▶ पूरी ख़बर देखें"),
}
GB = GBo = GR = None
def set_lang(lang):
    global GB, GBo, GR, LATIN_FOR
    sc = SCRIPT[lang]
    GB, GBo, GR = (os.path.join(A, f"NotoSans{sc}-{w}.ttf") for w in ("Black", "Bold", "Regular"))
    LATIN_FOR = {GB: LB, GBo: LB, GR: LR}
FPS = 30
FORMATS = {"9x16": (1080, 1920), "4x5": (1080, 1350), "1x1": (1080, 1080), "16x9": (1920, 1080)}
RED = (200, 16, 30); DRED = (120, 6, 18); YEL = (255, 204, 0); WHITE = (255, 255, 255); INK = (20, 20, 24)

_fc = {}
def font(path, size):
    k = (path, int(size))
    if k not in _fc: _fc[k] = ImageFont.truetype(path, max(8, int(size)), layout_engine=ImageFont.Layout.RAQM)
    return _fc[k]

def is_g(ch):   # Indic character -> native font; everything else (Latin, digits, ₹, °) -> DejaVu
    o = ord(ch); return 0x0900 <= o <= 0x0A7F
def runs(text):
    out = []
    for ch in text:
        if ch in " ,.!?:;'\"()-–—/" and out: out[-1][1] += ch; continue
        g = is_g(ch)
        if out and out[-1][0] == g: out[-1][1] += ch
        else: out.append([g, ch])
    return out
def tlen(text, path, size):
    lf = font(LATIN_FOR[path], size * 0.86); gf = font(path, size)
    return sum((gf if g else lf).getlength(s) for g, s in runs(text))
def text(d, x, base_y, s, path, size, fill, align="l", shadow=None):
    """Draw mixed Gurmukhi/Latin text with a shared baseline."""
    w = tlen(s, path, size)
    if align == "c": x = x - w / 2
    elif align == "r": x = x - w
    lf = font(LATIN_FOR[path], size * 0.86); gf = font(path, size)
    for g, part in runs(s):
        f = gf if g else lf
        if shadow: d.text((x + shadow[0], base_y + shadow[1]), part, font=f, fill=shadow[2], anchor="ls")
        d.text((x, base_y), part, font=f, fill=fill, anchor="ls"); x += f.getlength(part)
    return w
def wrap(s, path, size, maxw):
    words = s.split(); lines = []; cur = ""
    for w in words:
        t = (cur + " " + w).strip()
        if tlen(t, path, size) <= maxw or not cur: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines
def ease(x): x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3
def mix(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

LOGO = Image.open(os.path.join(A, "logo.png")).convert("RGBA")
_lc = {}
def logo(d):
    d = int(d)
    if d not in _lc: _lc[d] = LOGO.resize((d, d), Image.LANCZOS)
    return _lc[d]
def paste_logo(img, cx, cy, diam, ring=True):
    if ring:
        r = diam / 2 + diam * 0.04
        ImageDraw.Draw(img).ellipse([cx - r, cy - r, cx + r, cy + r], fill=WHITE)
    L = logo(diam); img.paste(L, (int(cx - diam / 2), int(cy - diam / 2)), L)

class Reel:
    def __init__(self, data, fmt):
        self.data = data; self.fmt = fmt
        set_lang(data.get("lang", "pa"))
        self.L = dict(LABELS[data.get("lang", "pa")], **data.get("labels", {}))
        self.W, self.H = FORMATS[fmt]; W, H = self.W, self.H
        self.land = W > H
        self.s = (H if self.land else W) / 1080
        s = self.s
        self.hb = int(150 * s)                    # header bar height
        self.fh = int(92 * s); self.th = int(70 * s)  # footer strip, ticker band
        self.top = self.hb + int(40 * s)
        self.bot = H - self.fh - self.th - int(30 * s)
        self.intro, self.per, self.outro = 4.5, 10.0, 5.5
        self.stories = data["stories"]
        self.total = self.intro + self.per * len(self.stories) + self.outro
        self.base = self.make_base(); self.ticker = self.make_ticker()
        self.layouts = [self.layout(st) for st in self.stories]

    def lab(self, k, st):
        return self.L[k].format(n=st["n"], total=len(self.stories))

    # ---------- static layers ----------
    def make_base(self):
        W, H, s = self.W, self.H, self.s
        g = Image.new("RGB", (1, 256))
        for y in range(256):
            t = y / 255; g.putpixel((0, y), mix((14, 20, 48), (88, 10, 26), t ** 1.3))
        img = g.resize((W, H), Image.BILINEAR)
        ov = Image.new("L", (W, H), 0); od = ImageDraw.Draw(ov)
        step = int(70 * s)
        for x in range(-H, W, step): od.line([(x, H), (x + H, 0)], fill=18, width=max(2, int(14 * s)))
        img.paste((255, 255, 255), (0, 0), ov)
        d = ImageDraw.Draw(img)
        # header
        for y in range(self.hb):
            d.line([(0, y), (W, y)], fill=mix(RED, DRED, y / self.hb))
        d.rectangle([0, self.hb, W, self.hb + int(8 * s)], fill=YEL)
        # footer black strip
        d.rectangle([0, H - self.fh, W, H], fill=(0, 0, 0))
        return img
    def make_ticker(self):
        s = self.s; size = 38 * s; gap = int(40 * s); r = int(9 * s)
        pieces = []
        for st in self.stories:   # each item drawn alone and cropped to its real ink, so the loop has no seams
            msg = f"{st['n']}. {st['short']}"
            one = Image.new("RGB", (int(tlen(msg, GBo, size) * 1.5) + 400, self.th), YEL)
            text(ImageDraw.Draw(one), 100, int(self.th * 0.7), msg, GBo, size, INK)
            bb = one.convert("L").point(lambda v: 255 if v < 110 else 0).getbbox()
            pieces.append(one.crop((bb[0], 0, bb[2], self.th)))
        w = sum(p.width + 2 * gap + 2 * r for p in pieces)
        one = Image.new("RGB", (w, self.th), YEL); d = ImageDraw.Draw(one); x = 0
        for p in pieces:
            one.paste(p, (x, 0)); x += p.width + gap
            cy = self.th // 2; d.ellipse([x, cy - r, x + 2 * r, cy + r], fill=RED); x += 2 * r + gap
        reps = self.W // w + 3
        strip = Image.new("RGB", (w * reps, self.th), YEL)
        for k in range(reps): strip.paste(one, (k * w, 0))
        self.tw = w
        return strip

    # ---------- story text fit ----------
    def layout(self, st):
        s = self.s
        if self.land: x0, x1 = int(640 * s), self.W - int(80 * s)
        else: x0, x1 = int(60 * s), self.W - int(60 * s)
        maxw = x1 - x0
        self.compact = self.fmt == "1x1"
        if self.compact: top, bottom = self.top + int(150 * s), self.bot; avail = bottom - top
        else:
            top = self.top + (int(40 * s) if self.land else int(190 * s))   # below number badge row (portrait)
            bottom = self.bot - (0 if self.land else int(90 * s))            # room for progress dots
            avail = bottom - top - int(100 * s)                              # tag pill
        hs = {"9x16": 104, "4x5": 92, "1x1": 78, "16x9": 84}[self.fmt] * s
        while True:
            fs = max(34 * s, hs * (0.6 if self.fmt == "9x16" else 0.56))
            hl = wrap(st["headline"], GB, hs, maxw)
            facts = [wrap(f, GR, fs, maxw - int(46 * s)) for f in st["facts"]]
            h = len(hl) * hs * 1.32 + 50 * s + sum(len(f) * fs * 1.45 + 22 * s for f in facts)
            if h <= avail or hs < 40 * s: break
            hs -= 3 * s
        return dict(x0=x0, maxw=maxw, top=top, hs=hs, fs=fs, hl=hl, facts=facts, h=h, avail=avail)

    # ---------- per-frame drawing ----------
    def header(self, img, d, t, show_logo=True):
        s, W = self.s, self.W
        ld = self.hb * 0.80; lx = int(30 * s + ld / 2); ly = int(self.hb / 2)
        tx = int(lx + ld / 2 + 30 * s)
        if show_logo: paste_logo(img, lx, ly, ld)
        else: tx = int(50 * s)
        text(d, tx, int(self.hb * 0.50), self.L["header"], GB, 46 * s, WHITE, shadow=(2, 2, (60, 0, 0)))
        text(d, tx, int(self.hb * 0.86), self.data["date"], GBo, 32 * s, YEL)
        # pulsing LIVE pill
        pw, ph = 150 * s, 54 * s; px1 = W - 40 * s; px0 = px1 - pw; py0 = self.hb / 2 - ph / 2
        d.rounded_rectangle([px0, py0, px1, py0 + ph], radius=ph / 2, fill=WHITE)
        p = 0.5 + 0.5 * math.sin(t * 6); r = 10 * s
        cx, cy = px0 + 30 * s, py0 + ph / 2
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=mix((255, 150, 150), RED, p))
        d.text((px0 + 50 * s, cy), "LIVE", font=font(LB, 30 * s), fill=RED, anchor="lm")
    def footer(self, img, d, t, source):
        s, W, H = self.s, self.W, self.H
        off = int((t * 160 * s) % self.tw)
        img.paste(self.ticker.crop((off, 0, off + W, self.th)), (0, H - self.fh - self.th))
        d.rectangle([0, H - self.fh - self.th - int(6 * s), W, H - self.fh - self.th], fill=RED)
        if source: text(d, 40 * s, H - self.fh / 2 + 12 * s, self.L["source"] + source, GR, 30 * s, (200, 200, 200))
        d.text((W - 40 * s, H - self.fh / 2), "#AajKiNews", font=font(LB, 34 * s), fill=YEL, anchor="rm")
        d.rectangle([0, H - self.fh, int(W * t / self.total), H - self.fh + int(6 * s)], fill=YEL)

    def badge(self, d, cx, cy, r, n, a):
        r2 = r * (0.6 + 0.4 * a)
        d.ellipse([cx - r2 - 8 * self.s, cy - r2 - 8 * self.s, cx + r2 + 8 * self.s, cy + r2 + 8 * self.s], fill=WHITE)
        d.ellipse([cx - r2, cy - r2, cx + r2, cy + r2], fill=YEL)
        d.text((cx, cy), str(n), font=font(LB, r2 * 1.25), fill=RED, anchor="mm")
    def dots(self, d, cx, cy, cur, vertical=False):
        s = self.s; r = 30 * s; gap = 84 * s; n = len(self.stories)
        for k, st in enumerate(self.stories):
            off = (k - (n - 1) / 2) * gap
            x, y = (cx, cy + off) if vertical else (cx + off, cy)
            on = k == cur; done = k < cur
            fill = YEL if on else ((255, 255, 255) if done else (60, 60, 80))
            rr = r * (1.2 if on else 1)
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=fill)
            d.text((x, y), str(st["n"]), font=font(LB, rr * 1.05), fill=RED if on else INK, anchor="mm")

    def story(self, img, d, k, lt):
        s, L, st = self.s, self.layouts[k], self.stories[k]
        a0 = ease(lt / 0.5)
        if self.land:
            pcx = int(320 * s); pcy = int((self.top + self.bot) / 2) - int(60 * s)
            self.badge(d, pcx, pcy, 150 * s, st["n"], a0)
            text(d, pcx, pcy + 230 * s, self.lab("news_no", st), GBo, 36 * s, (220, 220, 230), align="c")
            self.dots(d, pcx, self.bot - 30 * s, k)
            y = L["top"] + max(0, (L["avail"] - L["h"]) / 2)
        elif self.compact:
            bx = int(60 * s + 62 * s); by = self.top + int(62 * s)
            self.badge(d, bx, by, 62 * s, st["n"], a0)
            tf = 40 * s; tw = tlen(st["tag"], GB, tf) + 56 * s; tx = bx + 100 * s
            d.rounded_rectangle([tx, by - 36 * s, tx + tw, by + 36 * s], radius=12 * s, fill=RED)
            text(d, tx + 28 * s, by + 15 * s, st["tag"], GB, tf, WHITE)
            text(d, tx + tw + 24 * s, by + 15 * s, self.lab("news_frac", st), GBo, 38 * s, YEL)
            y = L["top"] + max(0, (L["avail"] - L["h"]) / 2) - 100 * s
        else:
            bx = int(60 * s + 85 * s); by = self.top + int(85 * s)
            self.badge(d, bx, by, 85 * s, st["n"], a0)
            text(d, bx + 120 * s, by - 8 * s, self.lab("news_no_n", st), GB, 50 * s, YEL)
            text(d, bx + 120 * s, by + 46 * s, self.lab("of_top", st), GR, 34 * s, (220, 220, 230))
            self.dots(d, self.W / 2, self.bot - 30 * s, k)
            y = L["top"] + max(0, (L["avail"] - L["h"]) / 2) * 0.8
        x0 = L["x0"]
        # tag pill
        tf = 38 * s; tw = tlen(st["tag"], GB, tf) + 56 * s
        xa = x0 - (1 - ease((lt - 0.1) / 0.4)) * (tw + x0)
        if not self.compact:
            d.rounded_rectangle([xa, y, xa + tw, y + 70 * s], radius=12 * s, fill=RED)
            text(d, xa + 28 * s, y + 50 * s, st["tag"], GB, tf, WHITE)
        y += 100 * s
        # headline: lines slide in
        hs = L["hs"]; lh = hs * 1.32
        for j, line in enumerate(L["hl"]):
            a = ease((lt - 0.25 - 0.12 * j) / 0.45)
            if a > 0:
                text(d, x0 + (1 - a) * 120 * s, y + hs * 1.02, line, GB, hs, mix((30, 30, 60), WHITE, a), shadow=(int(3 * s), int(3 * s), (0, 0, 0)))
            y += lh
        a = ease((lt - 0.9) / 0.5)
        d.rectangle([x0, y + 10 * s, x0 + 240 * s * a, y + 22 * s], fill=YEL)
        y += 50 * s
        # facts
        fs = L["fs"]
        for j, lines in enumerate(L["facts"]):
            a = ease((lt - (1.6 + 2.6 * j)) / 0.5)
            if a <= 0: break
            yy = y + (1 - a) * 30 * s; col = mix((40, 40, 70), (240, 240, 245), a)
            cy = yy + fs * 0.62; r = 11 * s
            d.ellipse([x0 + 4 * s, cy - r, x0 + 4 * s + 2 * r, cy + r], fill=YEL)
            for line in lines:
                text(d, x0 + 46 * s, yy + fs * 1.0, line, GR, fs, col); yy += fs * 1.45
            y += len(lines) * fs * 1.45 + 22 * s

    def intro_frame(self, img, d, t):
        s, W = self.s, self.W
        a = ease(t / 0.8)
        cy_area = (self.top + self.bot) / 2
        if self.land:
            ld = 520 * s * (0.5 + 0.5 * a); lcx, lcy = W * 0.27, cy_area
            paste_logo(img, lcx, lcy, ld)
            x0 = int(W * 0.50); maxw = W - x0 - 80 * s; align = "l"; xt = x0
            y = cy_area - 200 * s
        else:
            ld = (460 if self.fmt == "9x16" else 300) * s * (0.5 + 0.5 * a)
            lcy = self.top + (300 if self.fmt == "9x16" else 180) * s
            paste_logo(img, W / 2, lcy, ld)
            maxw = W - 120 * s; align = "c"; xt = W / 2
            y = lcy + (300 if self.fmt == "9x16" else 190) * s
        hs = (96 if self.fmt == "9x16" else 78) * s
        lines = wrap(self.data["title"], GB, hs, maxw)
        for j, line in enumerate(lines):
            aa = ease((t - 0.5 - 0.15 * j) / 0.5)
            if aa > 0: text(d, xt, y + hs, line, GB, hs, mix((40, 20, 40), YEL if j == 0 else WHITE, aa), align=align, shadow=(int(4 * s), int(4 * s), (0, 0, 0)))
            y += hs * 1.3
        y += 30 * s
        aa = ease((t - 1.4) / 0.5)
        if aa > 0:
            msg = self.L["intro_pill"]
            f = 46 * s; w = tlen(msg, GBo, f) + 60 * s
            bx = xt - w / 2 if align == "c" else xt
            d.rounded_rectangle([bx, y, bx + w * aa, y + 80 * s], radius=40 * s, fill=RED)
            if aa > 0.9: text(d, bx + 30 * s, y + 56 * s, msg, GBo, f, WHITE)
    def outro_frame(self, img, d, lt):
        s, W = self.s, self.W
        a = ease(lt / 0.6); cy_area = (self.top + self.bot) / 2
        if self.land:
            paste_logo(img, W * 0.27, cy_area, 500 * s * (0.6 + 0.4 * a)); xt = W * 0.50; align = "l"; y = cy_area - 210 * s
        else:
            big = self.fmt == "9x16"
            lcy = self.top + (300 if big else 170) * s
            paste_logo(img, W / 2, lcy, (440 if big else 280) * s * (0.6 + 0.4 * a)); xt = W / 2; align = "c"
            y = lcy + (290 if big else 180) * s
        rows = [(self.L["outro1"], GBo, 50, WHITE), (self.L["outro2"], GB, 62 if self.land else 74, YEL)]
        for j, (msg, p, sz, col) in enumerate(rows):
            aa = ease((lt - 0.3 - 0.25 * j) / 0.5)
            sz = sz * s
            maxw = (W * 0.46) if self.land else W - 100 * s
            for line in wrap(msg, p, sz, maxw):
                if aa > 0: text(d, xt, y + sz, line, p, sz, mix((30, 30, 50), col, aa), align=align, shadow=(int(3 * s), int(3 * s), (0, 0, 0)))
                y += sz * 1.35
            y += 10 * s
        y += 30 * s
        aa = ease((lt - 1.0) / 0.5)
        if aa > 0:
            msg = self.L["buttons"]; f = 46 * s; w = tlen(msg, GB, f) + 80 * s
            bx = xt - w / 2 if align == "c" else xt
            d.rounded_rectangle([bx, y, bx + w, y + 90 * s], radius=45 * s, fill=mix((40, 40, 60), RED, aa))
            text(d, bx + 40 * s, y + 62 * s, msg, GB, f, WHITE)
            # bouncing arrow pointing down to the follow button / caption
            ax = bx + w / 2; ay = y + 120 * s + abs(math.sin(lt * 5)) * 22 * s; aw = 34 * s
            if ay + 60 * s < self.bot + 30 * s:
                d.polygon([(ax - aw, ay), (ax + aw, ay), (ax, ay + 44 * s)], fill=YEL)

    def frame(self, t):
        img = self.base.copy(); d = ImageDraw.Draw(img)
        n = len(self.stories); src = ""
        if t < self.intro:
            self.header(img, d, t, show_logo=False); self.intro_frame(img, d, t)
        elif t < self.intro + n * self.per:
            k = int((t - self.intro) // self.per); lt = t - self.intro - k * self.per
            self.header(img, d, t); self.story(img, d, k, lt); src = self.stories[k]["source"]
        else:
            self.header(img, d, t, show_logo=False); self.outro_frame(img, d, t - self.intro - n * self.per)
        self.footer(img, d, t, src)
        # red diagonal swipe at every scene change
        for b in [self.intro + k * self.per for k in range(n + 1)]:
            u = (t - b + 0.3) / 0.6
            if 0 <= u <= 1:
                W, H = self.W, self.H; x = -W * 0.6 + u * W * 2.2; w = W * 0.35
                d.polygon([(x, 0), (x + w, 0), (x + w - H * 0.3, H), (x - H * 0.3, H)], fill=RED)
                d.polygon([(x + w, 0), (x + w + 30 * self.s, 0), (x + w + 30 * self.s - H * 0.3, H), (x + w - H * 0.3, H)], fill=YEL)
        return img

    def render(self, out, music):
        N = int(round(self.total * FPS))
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{self.W}x{self.H}", "-r", str(FPS), "-i", "-",
                              "-i", music, "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "21",
                              "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
        for i in range(N): p.stdin.write(self.frame(i / FPS).tobytes())
        p.stdin.close(); p.wait()

    def cover(self, out):
        """Thumbnail: logo, title, date and the 5 short headlines."""
        s, W, H = self.s, self.W, self.H
        img = self.base.copy(); d = ImageDraw.Draw(img)
        self.header(img, d, 0.0); self.footer(img, d, 0.0, "")
        d.rectangle([0, H - self.fh, W, H - self.fh + int(6 * s)], fill=(0, 0, 0))
        if self.land: xt, maxw, y = 80 * s, W - 160 * s, self.top + 10 * s
        else: xt, maxw, y = 60 * s, W - 120 * s, self.top + 10 * s
        hs = {"9x16": 100, "4x5": 76, "1x1": 64, "16x9": 76}[self.fmt] * s
        for j, line in enumerate(wrap(self.data["title"], GB, hs, maxw)):
            text(d, xt, y + hs, line, GB, hs, YEL if j == 0 else WHITE, shadow=(int(4 * s), int(4 * s), (0, 0, 0))); y += hs * 1.28
        y += 24 * s
        fs = {"9x16": 54, "4x5": 42, "1x1": 36, "16x9": 44}[self.fmt] * s
        list_top = y
        gap = {"9x16": 40, "4x5": 20, "1x1": 12, "16x9": 16}[self.fmt] * s
        for st in self.stories:
            r = fs * 0.85; cy = y + r
            d.ellipse([xt, cy - r, xt + 2 * r, cy + r], fill=YEL)
            d.text((xt + r, cy), str(st["n"]), font=font(LB, r * 1.1), fill=RED, anchor="mm")
            text(d, xt + 2 * r + 24 * s, cy + fs * 0.36, st["short"], GBo, fs, WHITE); y += 2 * r + gap
        if self.fmt == "9x16":
            y += 30 * s; w = W - 120 * s
            d.rounded_rectangle([xt, y, xt + w, y + 110 * s], radius=55 * s, fill=RED)
            text(d, W / 2, y + 76 * s, self.L["watch"], GB, 54 * s, WHITE, align="c")
            y += 110 * s; room = self.bot + 20 * s - y
            dia = min(room * 0.8, 520 * s); paste_logo(img, W / 2, y + room / 2, dia)
        elif self.fmt == "4x5":
            room = self.bot + 20 * s - y; paste_logo(img, W / 2, y + room / 2, min(room * 0.85, 420 * s))
        else:
            dia = {"4x5": 300, "1x1": 250, "16x9": 400}[self.fmt] * s
            cy = (list_top + y) / 2
            paste_logo(img, W - 60 * s - dia / 2, cy, dia)
        img.save(out, "JPEG", quality=92)

if __name__ == "__main__":
    data = json.load(open(sys.argv[1]))
    fmts = sys.argv[2].split(",") if len(sys.argv) > 2 else list(FORMATS)
    os.makedirs(data["out_dir"], exist_ok=True)
    first = Reel(data, fmts[0])
    music = f"/tmp/top5_music_{data['slug']}.wav"
    if not os.path.exists(music):
        subprocess.run([sys.executable, "-I", os.path.join(HERE, "music.py"), music, str(first.total + 0.5), "7"], check=True)
    for f in fmts:
        r = first if f == fmts[0] else Reel(data, f)
        base = os.path.join(data["out_dir"], f"{data['slug']}-{f}")
        r.cover(base + "-cover.jpg")
        if os.environ.get("COVER_ONLY"): print("cover", base); continue
        r.render(base + ".mp4", music); print("ok", base + ".mp4")
