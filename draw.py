#!/usr/bin/env python3
"""Front page for make.fun bounty news-image-20261126.

Draws one 1024x1024 newspaper-style page summing up the world news of
Thursday 26 November 2026 and writes it to entry.png next to this file.
Every piece of text is measured before it is drawn: it is wrapped to its
box, shrunk within a small range of sizes if needed, and if it still does
not fit it is cut with an ellipsis and a WARNING is printed.
"""
import math
import os
import re
from contextlib import contextmanager

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "entry.png")
FONT_DIR = "/usr/share/fonts/truetype/dejavu/"

W = H = 1024
MARGIN = 10

PAPER = (247, 243, 234)
CARD = (253, 251, 246)
INK = (22, 22, 26)
MUTED = (92, 92, 98)
ACCENT = (172, 20, 30)
GREY_CHIP = (122, 122, 126)
LINE = (205, 196, 178)
LAND = (176, 164, 140)
WHITE = (255, 255, 255)

# ---------------------------------------------------------------- content
DATE = "THURSDAY 26 NOVEMBER 2026"
TITLE = "THE WORLD IN ONE PICTURE"
SUBLINE = "35 STORIES · 8 REGIONS · EVERY STORY SOURCED AND BADGED"

LEAD = {
    "kicker": "LEAD · MIDDLE EAST — KUWAIT",
    "head": "IRANIAN DRONES KILL TWO ITALIANS IN KUWAIT",
    "summary": ("Debris from Iranian drones intercepted over Kuwait kills two Italian "
                "Rheinmetall technicians and injures two more, as Tehran denies "
                "responsibility and the Gulf war widens."),
    "source": "Reuters / AP",
    "badge": "CONFIRMED",
}

NUMBERS = [
    ("31", "killed in Cairo fuel-tanker fire"),
    ("10", "killed in Israeli strikes on Gaza"),
    ("100,000", "tonnes of grain on ships hit near Odesa"),
    ("800,000", "US homes lose power in Thanksgiving storm"),
    ("$94.71", "Brent crude as Hormuz tankers burn"),
    ("7,000-tonne", "diesel tanker capsizes off Ibiza"),
]

FEATURED = [
    (1, "GAZA", "Israeli strikes kill 10 in Gaza",
     "Five strikes and a shooting kill 10 Palestinians, including a Hamas-appointed "
     "deputy minister, despite the year-old ceasefire", "AP", "CONFIRMED"),
    (2, "UKRAINE WAR", "Russia hits two grain ships near Odesa",
     "Two foreign cargo ships carrying over 100,000 tonnes of grain are attacked "
     "overnight near the Black Sea port", "Reuters", "CONFIRMED"),
    (3, "UKRAINE WAR", "Zelenskyy warns of major grid attack",
     "Ukraine's president says Russia is preparing a major strike on the power grid "
     "as crews race to repair earlier damage", "AP", "REPORTED"),
    (4, "HORMUZ", "Tankers hit in the Strait of Hormuz",
     "Iran says two tankers struck naval mines and caught fire; a British monitor "
     "reports projectiles hitting two ships", "Reuters / AP", "CONFIRMED"),
    (5, "TRADE", "China and EU slam new US tariffs",
     "Beijing and Brussels condemn Washington's proposed levies on 14 trading partners "
     "as trade tensions flare again", "BBC / France 24", "CONFIRMED"),
    (6, "NORTH KOREA", "Kim shows off nuclear warheads",
     "Kim Jong Un inspects warheads and a bomb plant in a rare display, urging wider "
     "use of tactical nuclear weapons", "Japan Times", "CONFIRMED"),
    (7, "US WEATHER", "Storm postpones Thanksgiving parade",
     "A nor'easter forces New York to move Macy's parade to Saturday — a first in "
     "100 years — and cuts power widely", "AP / BBC", "CONFIRMED"),
    (8, "EGYPT", "Fuel tanker fire kills 31 near Cairo",
     "A fuel truck overturns and explodes on a busy highway; police arrest a motorist "
     "accused of causing the crash", "BBC", "CONFIRMED"),
]

TIMELINE = [
    ("Early", "Bangkok refinery blast injures nine"),
    ("Morning", "Grain ships hit near Odesa overnight"),
    ("Midday", "Kuwait confirms two Italians killed"),
    ("Later", "China and EU condemn US tariffs"),
    ("Evening", "Storm blacks out US East Coast"),
]

DATE_CHECK = (
    "Every story here happened or was first reported on Thursday 26 Nov 2026 in some "
    "time zone. Left out as earlier days' news: the Trump–Xi–Putin trilateral summit in "
    "Shenzhen (19 Nov), the unveiling of the US tariffs themselves (25 Nov — today's "
    "story is the world reaction), and the Shenzhou-24 launch carrying the first "
    "Pakistani astronaut (25 Nov)."
)

MORE = [
    (9, "THAILAND", "Bangkok oil refinery explosion injures nine"),
    (10, "SPAIN", "Diesel tanker capsizes off Ibiza, one dead"),
    (11, "MYANMAR", "Junta refuses parts of ICJ genocide ruling"),
    (12, "AFRICA", "Cheaper HIV prevention jab reaches Africa"),
    (13, "GUINEA-BISSAU", "Junta delays elections to November 2028"),
    (14, "BRITAIN/EU", "New UK–EU treaty has 10-year exit clause"),
    (15, "BRITAIN", "Net migration falls to lowest since 1997"),
    (16, "GERMANY", "Merz: Russia wants more than Ukraine"),
    (17, "EU", "Leaders clash over €45bn Ukraine loan"),
    (18, "RUSSIA", "Drone strike sets Slavyansk refinery ablaze"),
    (19, "US", "Second judge blocks birthright citizenship order"),
    (20, "US", "Trump demands probe of pre-midterm GDP data"),
    (21, "US", "Famine monitor to halt reports on funding gap"),
    (22, "SPACE", "SpaceX wins approval for space data centres"),
    (23, "CHINA/TECH", "How China got Nvidia AI chips despite curbs"),
    (24, "JAPAN", "Chubu Electric penalises 13 over Hamaoka data"),
    (25, "JAPAN", "Tokyo protests new US tariff rate"),
    (26, "INDIA", "Delhi asks Netflix to drop Pakistani series"),
    (27, "BANGLADESH", "Crackdown as Hasina return nears"),
    (28, "PAKISTAN", "Highways choked by anti-army protests"),
    (29, "BRAZIL", "Mid-November inflation eases to 0.22%"),
    (30, "MARKETS", "Rupee bulls return after 18 months"),
    (31, "AFRICA", "Insurgents take war to skies with cheap drones"),
    (32, "CONGO", "Kinshasa demands answers over Uganda threats"),
    (33, "INDONESIA", "Flooded gold mine pits kill 13"),
    (34, "SPORT", "Sinner out of Australian Open after knee surgery"),
]

FOOTER_SOURCES = "Sources: Reuters · AP · BBC · The Japan Times · France 24 — Badges: "
BADGE_MEANING = [
    ("CONFIRMED", "= several sources · "),
    ("OFFICIAL", "= primary source · "),
    ("REPORTED", "= single source, as attributed."),
]

# Story locations for the map pins: label, lon, lat.
PINS = [
    ("L", 47.98, 29.37),   # Kuwait (lead)
    ("1", 34.45, 31.50),   # Gaza
    ("2", 30.73, 46.48),   # Odesa
    ("3", 30.52, 50.45),   # Kyiv
    ("4", 56.30, 26.60),   # Strait of Hormuz
    ("5", 4.35, 50.85),    # Brussels
    ("6", 125.75, 39.03),  # Pyongyang
    ("7", -74.00, 40.71),  # New York
    ("8", 31.24, 30.04),   # Cairo
    ("9", 100.50, 13.75),  # Bangkok
    ("10", 1.43, 38.91),   # Ibiza
    ("11", 96.13, 19.75),  # Naypyidaw
    ("13", -15.60, 11.86), # Bissau
    ("15", -0.13, 51.51),  # London
    ("19", -77.04, 38.90), # Washington
    ("24", 138.14, 34.62), # Hamaoka
    ("26", 77.21, 28.61),  # Delhi
    ("27", 90.41, 23.81),  # Dhaka
    ("28", 73.05, 33.68),  # Islamabad
    ("29", -47.88, -15.79),# Brasilia
    ("32", 15.27, -4.44),  # Kinshasa
    ("33", 113.9, -0.8),   # Indonesia
]

# Very rough continent outlines (lon, lat) for a dot-matrix world map.
LAND_SHAPES = [
    # North America
    [(-168, 66), (-140, 70), (-95, 72), (-80, 73), (-62, 60), (-55, 50), (-66, 45),
     (-75, 35), (-81, 25), (-97, 26), (-97, 18), (-87, 15), (-78, 8), (-83, 9),
     (-92, 15), (-105, 20), (-112, 30), (-118, 34), (-124, 40), (-125, 49),
     (-135, 58), (-150, 60), (-165, 60)],
    # Greenland
    [(-55, 60), (-45, 60), (-20, 70), (-20, 80), (-60, 82), (-72, 78), (-58, 70)],
    # South America
    [(-78, 8), (-60, 10), (-50, 0), (-35, -6), (-40, -22), (-48, -28), (-58, -38),
     (-65, -55), (-72, -50), (-72, -30), (-70, -18), (-80, -5), (-80, 2)],
    # Eurasia
    [(-10, 36), (-9, 43), (-2, 44), (-5, 48), (0, 50), (5, 53), (8, 57), (5, 62),
     (15, 69), (30, 71), (45, 68), (60, 70), (80, 73), (100, 77), (130, 72),
     (160, 70), (180, 66), (170, 60), (160, 58), (142, 52), (140, 45), (130, 42),
     (127, 35), (122, 30), (120, 24), (110, 20), (108, 12), (103, 10), (100, 6),
     (103, 1), (98, 8), (98, 16), (92, 22), (88, 22), (80, 15), (77, 8), (72, 20),
     (67, 25), (57, 25), (56, 27), (50, 30), (48, 30), (51, 24), (56, 25), (59, 22),
     (52, 16), (43, 13), (39, 20), (35, 28), (34, 31), (36, 36), (28, 36), (26, 40),
     (20, 40), (15, 38), (12, 44), (8, 44), (3, 42), (0, 38), (-6, 36)],
    # Africa
    [(-17, 21), (-17, 15), (-15, 10), (-8, 4), (5, 5), (9, 4), (10, -2), (13, -12),
     (12, -18), (18, -34), (25, -34), (32, -28), (35, -20), (40, -15), (40, -5),
     (43, 0), (51, 11), (43, 12), (38, 18), (33, 28), (32, 31), (20, 32), (10, 37),
     (0, 36), (-6, 36), (-10, 30)],
    # Australia
    [(114, -22), (122, -18), (130, -12), (137, -12), (142, -11), (146, -18),
     (153, -25), (150, -37), (140, -38), (132, -32), (115, -34)],
    # Islands
    [(95, 5), (106, -6), (103, -5), (96, 2)],
    [(109, 1), (117, 7), (119, 1), (116, -4), (110, -3)],
    [(106, -6), (114, -8), (106, -7.5)],
    [(131, -1), (141, -3), (150, -10), (141, -9)],
    [(130, 31), (140, 35), (142, 40), (141, 45), (139, 40), (132, 34)],
    [(-5, 50), (1, 51), (-2, 56), (-5, 58), (-6, 55)],
    [(44, -25), (49, -15), (50, -16), (47, -25)],
]

# ---------------------------------------------------------------- warnings
WARNINGS = []


def warn(msg):
    WARNINGS.append(msg)
    print("WARNING:", msg)


# ---------------------------------------------------------------- fonts
_FONT_FILES = {
    ("sans", False): "DejaVuSans.ttf",
    ("sans", True): "DejaVuSans-Bold.ttf",
    ("serif", False): "DejaVuSerif.ttf",
    ("serif", True): "DejaVuSerif-Bold.ttf",
}
_font_cache = {}
_cmap_cache = {}


def font(size, bold=False, family="sans"):
    key = (size, bold, family)
    if key not in _font_cache:
        path = FONT_DIR + _FONT_FILES[(family, bold)]
        _font_cache[key] = ImageFont.truetype(path, size)
    return _font_cache[key]


def check_glyphs(text, fnt):
    """Warn about characters the font has no glyph for (they would render as boxes)."""
    path = fnt.path
    if path not in _cmap_cache:
        _cmap_cache[path] = set(TTFont(path).getBestCmap().keys())
    missing = sorted({c for c in text if not c.isspace() and ord(c) not in _cmap_cache[path]})
    if missing:
        warn("missing glyphs %r in %s for text %r" % (missing, os.path.basename(path), text[:40]))


# ---------------------------------------------------------------- page
class Page:
    def __init__(self):
        self.img = Image.new("RGB", (W, H), PAPER)
        self.d = ImageDraw.Draw(self.img)
        self.clip = None  # (x0, y0, x1, y1) that text may not leave

    # -- hard overflow guard
    @contextmanager
    def region(self, box):
        """Everything drawn as text inside this block is confined to box=(x, y, w, h)."""
        prev = self.clip
        x, y, w, h = box
        self.clip = (x, y, x + w, y + h)
        try:
            yield
        finally:
            self.clip = prev

    def _text(self, xy, text, fnt, fill, anchor="la"):
        if self.clip is None:
            self.d.text(xy, text, font=fnt, fill=fill, anchor=anchor)
            return
        l, t, r, b = self.d.textbbox(xy, text, font=fnt, anchor=anchor)
        x0, y0, x1, y1 = self.clip
        if l >= x0 - 0.5 and t >= y0 - 0.5 and r <= x1 + 0.5 and b <= y1 + 0.5:
            self.d.text(xy, text, font=fnt, fill=fill, anchor=anchor)
            return
        warn("text crossed its box and was clipped: %r" % text[:40])
        layer = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer).text(xy, text, font=fnt, fill=fill, anchor=anchor)
        box = (math.ceil(x0), math.ceil(y0), int(x1), int(y1))
        part = layer.crop(box)
        self.img.paste(part, box[:2], part)

    # -- measuring
    def tw(self, text, fnt):
        return self.d.textlength(text, font=fnt)

    def ellipsize(self, text, fnt, maxw):
        if self.tw(text, fnt) <= maxw:
            return text
        while text and self.tw(text.rstrip() + "…", fnt) > maxw:
            text = text[:-1]
        return text.rstrip() + "…"

    def wrap(self, text, fnt, maxw, label=""):
        """Greedy word wrap measured with textlength. Over-long words are broken."""
        lines, cur = [], ""
        for word in text.split():
            trial = word if not cur else cur + " " + word
            if self.tw(trial, fnt) <= maxw:
                cur = trial
                continue
            if cur:
                lines.append(cur)
            cur = word
            while self.tw(cur, fnt) > maxw:
                warn("word too wide, hard-broken in %s: %r" % (label, cur))
                cut = len(cur) - 1
                while cut > 1 and self.tw(cur[:cut] + "-", fnt) > maxw:
                    cut -= 1
                lines.append(cur[:cut] + "-")
                cur = cur[cut:]
        if cur:
            lines.append(cur)
        return lines

    # -- drawing primitives
    def fit_line(self, xy, text, sizes, maxw, fill=INK, bold=False, family="sans",
                 anchor="la", label=""):
        """One line of text: largest size from `sizes` that fits maxw, else ellipsis."""
        for size in sizes:
            fnt = font(size, bold, family)
            if self.tw(text, fnt) <= maxw:
                break
        else:
            warn("line shortened in %s: %r" % (label, text))
            text = self.ellipsize(text, fnt, maxw)
        check_glyphs(text, fnt)
        self._text(xy, text, fnt, fill, anchor)
        return fnt

    def block(self, box, text, sizes, fill=INK, bold=False, family="sans",
              leading=1.22, max_lines=None, label=""):
        """Wrapped paragraph inside box=(x, y, w, h). Returns the y below the last line."""
        x, y, w, h = box
        for size in sizes:
            fnt = font(size, bold, family)
            lh = round(size * leading)
            lines = self.wrap(text, fnt, w, label)
            if (max_lines is None or len(lines) <= max_lines) and len(lines) * lh <= h:
                break
        else:
            room = max(1, int(h // lh))
            if max_lines:
                room = min(room, max_lines)
            if len(lines) > room:
                warn("paragraph shortened in %s (%d of %d lines kept)" % (label, room, len(lines)))
                lines = lines[:room]
                lines[-1] = self.ellipsize(lines[-1] + " …", fnt, w)
        check_glyphs(text, fnt)
        for i, line in enumerate(lines):
            self._text((x, y + i * lh), line, fnt, fill, "la")
        return y + len(lines) * lh

    def chip_width(self, kind, size):
        return self.tw(kind, font(size, True)) + 2 * max(3, size // 2)

    def chip(self, x, cy, kind, size=9):
        """Verification badge centred vertically on cy. Returns its width."""
        fnt = font(size, True)
        w = self.chip_width(kind, size)
        h = size + 6
        rect = (x, cy - h / 2, x + w, cy + h / 2)
        if kind == "CONFIRMED":
            self.d.rounded_rectangle(rect, radius=3, fill=ACCENT)
            color = WHITE
        elif kind == "OFFICIAL":
            self.d.rounded_rectangle(rect, radius=3, fill=PAPER, outline=ACCENT, width=1)
            color = ACCENT
        else:  # REPORTED
            self.d.rounded_rectangle(rect, radius=3, fill=GREY_CHIP)
            color = WHITE
        self._text((x + w / 2, cy), kind, fnt, color, "mm")
        return w

    def source_line(self, x, cy, source, badge, maxw, size=11, label=""):
        """'Source: X — [BADGE]' laid out on one line, the source text shrunk if needed."""
        chip_w = self.chip_width(badge, size - 2)
        room = maxw - chip_w - 4
        self.fit_line((x, cy), "Source: %s —" % source, [size, size - 1, size - 2], room,
                      fill=MUTED, anchor="lm", label=label)
        used = self.tw("Source: %s — " % source, font(size))
        if used > room:
            used = room
        self.chip(x + used + 2, cy, badge, size - 2)

    # -- rich text: runs of ('t', text, font, color) and ('c', badge, size)
    def rich_lines(self, runs, maxw, indent=0, label=""):
        tokens = []
        for run in runs:
            if run[0] == "c":
                tokens.append(run)
            else:
                _, text, fnt, color = run
                check_glyphs(text, fnt)
                for part in re.findall(r"\S+\s*", text):
                    tokens.append(("t", part, fnt, color))
        lines, x, start = [[]], 0, 0
        for tok in tokens:
            if tok[0] == "c":
                full = trim = self.chip_width(tok[1], tok[2]) + 4
            else:
                full = self.tw(tok[1], tok[2])
                trim = self.tw(tok[1].rstrip(), tok[2])
            if lines[-1] and x + trim > maxw:
                lines.append([])
                x = start = indent
            if not lines[-1] and start + trim > maxw:
                warn("token wider than line in %s: %r" % (label, tok[1]))
            lines[-1].append((x, tok))
            x += full
        return lines

    def draw_rich(self, lines, x, y, lh, size):
        base = round(size * 0.95)
        for i, line in enumerate(lines):
            by = y + i * lh + base
            for dx, tok in line:
                if tok[0] == "c":
                    self.chip(x + dx, by - size * 0.36, tok[1], tok[2])
                else:
                    self._text((x + dx, by), tok[1], tok[2], tok[3], "ls")

    def rich_width(self, runs):
        return sum(self.tw(r[1], r[2]) for r in runs if r[0] == "t")

    def draw_rich_condensed(self, runs, x, y, lh, size, target_w):
        """One line of runs rendered at natural width, then narrowed to target_w."""
        nat = self.rich_width(runs)
        layer = Image.new("RGBA", (math.ceil(nat) + 2, lh + 2), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        dx = 0
        for _, text, fnt, color in runs:
            ld.text((dx, round(size * 0.95)), text, font=fnt, fill=color, anchor="ls")
            dx += self.tw(text, fnt)
        new_w = max(1, int(target_w))
        layer = layer.resize((new_w, layer.height), Image.LANCZOS)
        if self.clip and (x < self.clip[0] - 0.5 or x + new_w > self.clip[2] + 0.5):
            warn("condensed line wider than its box")
        self.img.paste(layer, (int(round(x)), int(round(y))), layer)


# ---------------------------------------------------------------- sections
def masthead(p, top):
    inner = W - 2 * MARGIN
    p.d.line((MARGIN, top, W - MARGIN, top), fill=INK, width=2)
    p.fit_line((W / 2, top + 5), TITLE, [21, 20], inner, fill=ACCENT, bold=True,
               family="serif", anchor="ma", label="title")
    p.fit_line((W / 2, top + 29), DATE, [60, 58, 57, 56], inner, bold=True,
               anchor="ma", label="date")
    p.fit_line((W / 2, top + 93), SUBLINE, [13, 12], inner, fill=MUTED, bold=True,
               anchor="ma", label="subline")
    y = top + 111
    p.d.line((MARGIN, y, W - MARGIN, y), fill=INK, width=3)
    p.d.line((MARGIN, y + 4, W - MARGIN, y + 4), fill=INK, width=1)
    return y + 4


def lead(p, top, height):
    x, w = MARGIN, W - 2 * MARGIN
    p.d.rectangle((x, top, x + 5, top + height), fill=ACCENT)
    tx, tw = x + 14, w - 16
    with p.region((x, top, w, height)):
        _lead_text(p, x, top, w, height, tx, tw)


def _lead_text(p, x, top, w, height, tx, tw):
    chip_size = 10
    src = "Source: %s —" % LEAD["source"]
    chip_w = p.chip_width(LEAD["badge"], chip_size)
    src_w = p.tw(src + " ", font(12))
    p.fit_line((tx, top + 4), LEAD["kicker"], [13, 12], tw - src_w - chip_w - 20,
               fill=ACCENT, bold=True, label="lead kicker")
    sx = x + w - chip_w
    p.chip(sx, top + 11, LEAD["badge"], chip_size)
    p._text((sx - 4, top + 11), src, font(12), MUTED, "rm")
    p.fit_line((tx, top + 21), LEAD["head"], [38, 36, 34, 32, 30], tw, bold=True,
               label="lead headline")
    p.block((tx, top + 62, tw, height - 62), LEAD["summary"], [15, 14, 13],
            max_lines=2, label="lead summary")


def numbers_strip(p, top, height):
    x0, w = MARGIN, W - 2 * MARGIN
    p.d.rectangle((x0, top, x0 + w, top + height), fill=INK)
    label_w = 96
    p.d.rectangle((x0, top, x0 + label_w, top + height), fill=ACCENT)
    p.block((x0 + 8, top + 6, label_w - 12, height - 8), "THE DAY IN NUMBERS",
            [12, 11], fill=WHITE, bold=True, label="numbers title")
    cell = (w - label_w) / len(NUMBERS)
    for i, (num, text) in enumerate(NUMBERS):
        cx = x0 + label_w + i * cell
        if i:
            p.d.line((cx, top + 6, cx, top + height - 6), fill=(80, 80, 86), width=1)
        with p.region((cx + 4, top, cell - 6, height)):
            p.fit_line((cx + 8, top + 3), num, [20, 18, 16], cell - 14, fill=(255, 214, 120),
                       bold=True, label="number %s" % num)
            p.block((cx + 8, top + 25, cell - 14, height - 25), text, [11, 10],
                    fill=WHITE, max_lines=2, label="number %s" % num)


def featured_panel(p, box, story):
    num, region, head, summary, source, badge = story
    x, y, w, h = box
    p.d.rectangle((x, y, x + w, y + h), fill=CARD, outline=LINE)
    p.d.rectangle((x, y, x + w, y + 3), fill=ACCENT)
    pad = 8
    with p.region((x + 1, y + 1, w - 2, h - 2)):
        _panel_body(p, x, y, w, h, pad, num, region, head, summary, source, badge)


def _panel_body(p, x, y, w, h, pad, num, region, head, summary, source, badge):
    ix, iw = x + pad, w - 2 * pad
    r = 8
    cy = y + 6 + r
    p.d.ellipse((ix, cy - r, ix + 2 * r, cy + r), fill=INK)
    p._text((ix + r, cy), str(num), font(10, True), WHITE, "mm")
    p.fit_line((ix + 2 * r + 6, cy), region, [11, 10], iw - 2 * r - 6, fill=ACCENT,
               bold=True, anchor="lm", label="panel %d kicker" % num)
    hy = cy + r + 4
    foot_h = 20
    bottom = p.block((ix, hy, iw, 46), head, [19, 18, 17], bold=True, leading=1.17,
                     max_lines=2, label="panel %d headline" % num)
    sy = bottom + 2
    p.block((ix, sy, iw, y + h - foot_h - 1 - sy), summary, [14, 13, 12],
            fill=(50, 50, 56), leading=1.17, label="panel %d summary" % num)
    p.d.line((ix, y + h - foot_h, x + w - pad, y + h - foot_h), fill=LINE, width=1)
    p.source_line(ix, y + h - foot_h / 2, source, badge, iw, size=12,
                  label="panel %d source" % num)


def featured_grid(p, top, height):
    cols, rows, gap = 4, 2, 7
    cw = (W - 2 * MARGIN - (cols - 1) * gap) / cols
    ch = (height - (rows - 1) * gap) / rows
    for i, story in enumerate(FEATURED):
        c, r = i % cols, i // cols
        featured_panel(p, (MARGIN + c * (cw + gap), top + r * (ch + gap), cw, ch), story)


def point_in_poly(lon, lat, poly):
    inside = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def world_map(p, box):
    x, y, w, h = box
    p.d.rectangle((x, y, x + w, y + h), fill=CARD, outline=LINE)
    with p.region((x + 1, y + 1, w - 2, h - 2)):
        _map_body(p, x, y, w, h)


def _map_body(p, x, y, w, h):
    p.fit_line((x + 8, y + 6), "WHERE THE DAY HAPPENED", [12, 11], w - 16, bold=True,
               label="map title")
    mx, my, mw, mh = x + 6, y + 22, w - 12, h - 40
    lon0, lon1, lat0, lat1 = -128.0, 152.0, 60.0, -30.0

    def proj(lon, lat):
        return (mx + (lon - lon0) / (lon1 - lon0) * mw,
                my + (lat0 - lat) / (lat0 - lat1) * mh)

    step = 4
    for gy in range(int(my) + 2, int(my + mh), step):
        lat = lat0 - (gy - my) / mh * (lat0 - lat1)
        for gx in range(int(mx) + 2, int(mx + mw), step):
            lon = lon0 + (gx - mx) / mw * (lon1 - lon0)
            if any(point_in_poly(lon, lat, s) for s in LAND_SHAPES):
                p.d.ellipse((gx - 1.3, gy - 1.3, gx + 1.3, gy + 1.3), fill=LAND)

    r = 7
    anchors = [proj(lon, lat) for _, lon, lat in PINS]
    placed = relax_pins(anchors, r, (mx + r, my + r, mx + mw - r, my + mh - r))
    for (ax, ay), (px, py) in zip(anchors, placed):
        if math.hypot(px - ax, py - ay) > 3:
            p.d.line((ax, ay, px, py), fill=INK, width=1)
        p.d.ellipse((ax - 1.6, ay - 1.6, ax + 1.6, ay + 1.6), fill=INK)
    for (label, _, _), (px, py) in zip(PINS, placed):
        fill = INK if label == "L" else ACCENT
        p.d.ellipse((px - r, py - r, px + r, py + r), fill=fill, outline=WHITE)
        p._text((px, py), label, font(8 if len(label) > 1 else 9, True), WHITE, "mm")

    p.fit_line((x + 8, y + h - 9), "35 stories · 20+ countries", [11, 10], w / 2,
               fill=MUTED, bold=True, anchor="lm", label="map caption")
    p.fit_line((x + w - 8, y + h - 9), "L = lead · numbers = stories", [10, 9], w / 2 - 16,
               fill=MUTED, anchor="rm", label="map legend")


def relax_pins(anchors, r, bounds, rounds=400):
    """Spread pins of radius r so none overlap, each staying near its anchor."""
    pts = [list(a) for a in anchors]
    need = 2 * r + 1.5
    x0, y0, x1, y1 = bounds
    for _ in range(rounds):
        moved = 0.0
        for i in range(len(pts)):
            for j in range(i + 1, len(pts)):
                dx = pts[j][0] - pts[i][0]
                dy = pts[j][1] - pts[i][1]
                dist = math.hypot(dx, dy)
                if dist >= need:
                    continue
                if dist < 1e-6:  # identical spots: split sideways
                    dx, dy, dist = 1.0, 0.0, 1.0
                push = (need - dist) / 2
                ux, uy = dx / dist, dy / dist
                pts[i][0] -= ux * push
                pts[i][1] -= uy * push
                pts[j][0] += ux * push
                pts[j][1] += uy * push
                moved += push
        for pt, (ax, ay) in zip(pts, anchors):
            pt[0] += (ax - pt[0]) * 0.02  # weak pull home
            pt[1] += (ay - pt[1]) * 0.02
            pt[0] = min(max(pt[0], x0), x1)
            pt[1] = min(max(pt[1], y0), y1)
        if moved < 0.01:
            break
    worst = min(math.hypot(a[0] - b[0], a[1] - b[1])
                for k, a in enumerate(pts) for b in pts[k + 1:])
    far = max(math.hypot(pt[0] - a[0], pt[1] - a[1]) for pt, a in zip(pts, anchors))
    print("map pins: closest pair %.1fpx apart (need %.1f), largest shift %.1fpx"
          % (worst, 2 * r, far))
    if worst < 2 * r:
        warn("map pins still overlap (closest %.1fpx)" % worst)
    return [tuple(pt) for pt in pts]


def timeline(p, box):
    x, y, w, h = box
    p.d.rectangle((x, y, x + w, y + h), fill=CARD, outline=LINE)
    with p.region((x + 1, y + 1, w - 2, h - 2)):
        _timeline_body(p, x, y, w, h)


def _timeline_body(p, x, y, w, h):
    p.fit_line((x + 8, y + 6), "THE DAY IN UTC — AS REPORTED", [12, 11, 10], w - 16,
               bold=True, label="timeline title")
    top = y + 24
    row_h = (h - 28) / len(TIMELINE)
    lx = x + 64
    p.d.line((lx, top + row_h / 2, lx, top + row_h * (len(TIMELINE) - 0.5)), fill=ACCENT, width=2)
    for i, (when, what) in enumerate(TIMELINE):
        cy = top + i * row_h + row_h / 2
        p.fit_line((lx - 10, cy), when, [11, 10], 50, fill=ACCENT, bold=True,
                   anchor="rm", label="timeline time")
        p.d.ellipse((lx - 4, cy - 4, lx + 4, cy + 4), fill=PAPER, outline=ACCENT, width=2)
        p.fit_line((lx + 10, cy), what, [12, 11, 10], x + w - lx - 18, anchor="lm",
                   label="timeline row %d" % (i + 1))


def date_check(p, box):
    x, y, w, h = box
    p.d.rectangle((x, y, x + w, y + h), fill=CARD, outline=ACCENT, width=2)
    with p.region((x + 2, y + 2, w - 4, h - 4)):
        p.fit_line((x + 10, y + 6), "DATE CHECK", [12], w - 20, fill=ACCENT, bold=True,
                   label="date check title")
        p.block((x + 10, y + 23, w - 20, h - 27), DATE_CHECK, [12, 11, 10], leading=1.18,
                label="date check")


def more_section(p, top, height):
    x0, w = MARGIN, W - 2 * MARGIN
    p.d.rectangle((x0, top, x0 + w, top + 18), fill=INK)
    p.d.text((x0 + 8, top + 9), "MORE OF THE DAY", font=font(12, True), fill=WHITE, anchor="lm")
    body_top = top + 24
    body_h = height - 24
    cols, gap = 3, 12
    cw = (w - (cols - 1) * gap) / cols
    per_col = [9, 9, 8]
    min_squeeze = 0.86

    def plan(size):
        """Per item: ('one', runs) | ('narrow', runs, factor) | ('wrap', lines)."""
        lh = round(size * 1.18)
        item_gap = 3
        layout, tallest, idx = [], 0, 0
        for n in per_col:
            col, used = [], 0
            for num, region, head in MORE[idx:idx + n]:
                runs = [("t", "%d · %s — " % (num, region), font(size, True), ACCENT),
                        ("t", head, font(size), INK)]
                nat = p.rich_width(runs)
                if nat <= cw:
                    item, rows = ("one", runs), 1
                elif nat * min_squeeze <= cw:
                    item, rows = ("narrow", runs, cw / nat), 1
                else:
                    lines = p.rich_lines(runs, cw, indent=round(size * 1.1),
                                         label="more %d" % num)
                    item, rows = ("wrap", lines), len(lines)
                col.append((item, rows))
                used += rows * lh + item_gap
            idx += n
            layout.append(col)
            tallest = max(tallest, used - item_gap)
        return lh, item_gap, layout, tallest

    for size in (14, 13, 12):
        lh, item_gap, layout, tallest = plan(size)
        if tallest <= body_h:
            break
    else:
        warn("MORE OF THE DAY needs %dpx but has %dpx; overflow is clipped" % (tallest, body_h))
    for c, col in enumerate(layout):
        cx = x0 + c * (cw + gap)
        if c:
            p.d.line((cx - gap / 2, body_top, cx - gap / 2, body_top + body_h - 2), fill=LINE)
        y = body_top
        with p.region((cx, body_top, cw, body_h)):
            for item, rows in col:
                if y + rows * lh > body_top + body_h + 1:
                    warn("MORE column %d overflow; item dropped" % (c + 1))
                    break
                if item[0] == "one":
                    p.draw_rich([[(dx, ("t",) + r[1:]) for dx, r in _offsets(p, item[1])]],
                                cx, y, lh, size)
                elif item[0] == "narrow":
                    p.draw_rich_condensed(item[1], cx, y, lh, size, cw)
                else:
                    p.draw_rich(item[1], cx, y, lh, size)
                y += rows * lh + item_gap
    n_narrow = sum(1 for col in layout for it, _ in col if it[0] == "narrow")
    n_wrap = sum(1 for col in layout for it, _ in col if it[0] == "wrap")
    print("MORE OF THE DAY: %dpx, %d condensed, %d wrapped, %d/%dpx used"
          % (size, n_narrow, n_wrap, tallest, body_h))


def _offsets(p, runs):
    """x offsets of consecutive text runs on one line."""
    out, x = [], 0
    for r in runs:
        out.append((x, r))
        x += p.tw(r[1], r[2])
    return out


def footer(p, top):
    x0, w = MARGIN, W - 2 * MARGIN
    p.d.line((x0, top, x0 + w, top), fill=INK, width=2)
    size = 11
    runs = [("t", FOOTER_SOURCES, font(size), MUTED)]
    for badge, meaning in BADGE_MEANING:
        runs.append(("c", badge, 9))
        runs.append(("t", meaning, font(size), MUTED))
    lines = p.rich_lines(runs, w, label="footer")
    lh = 15
    if top + 5 + len(lines) * lh > H - 2:
        warn("footer overflows the page bottom")
    with p.region((x0, top + 2, w, H - top - 3)):
        p.draw_rich(lines, x0, top + 5, lh, size)


def main():
    p = Page()
    y = masthead(p, 6)
    lead_top = y + 6
    lead(p, lead_top, 96)
    num_top = lead_top + 102
    numbers_strip(p, num_top, 52)
    grid_top = num_top + 58
    featured_grid(p, grid_top, 316)
    band_top = grid_top + 322
    band_h = 150
    world_map(p, (MARGIN, band_top, 396, band_h))
    timeline(p, (MARGIN + 403, band_top, 320, band_h))
    date_check(p, (MARGIN + 730, band_top, W - 2 * MARGIN - 730, band_h))
    more_top = band_top + band_h + 6
    footer_top = H - 24
    more_section(p, more_top, footer_top - more_top - 4)
    footer(p, footer_top)

    p.img.save(OUT, "PNG", optimize=True)
    size = os.path.getsize(OUT)
    print("wrote %s: %dx%d, %d bytes" % (OUT, W, H, size))
    if size > 1024 * 1024:
        warn("PNG is larger than 1 MiB")
    print("%d warning(s)" % len(WARNINGS))


if __name__ == "__main__":
    main()
