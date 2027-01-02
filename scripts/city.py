"""Refresh from the public calendar or reproduce a saved calendar without a network call."""

import argparse
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
import json
from math import sqrt
from random import Random
import re
from urllib.request import Request, urlopen
from drawing import ROOT, BLUE, MINT, ICE, box, dot, line, group, txt, write

IST = timezone(timedelta(hours=5, minutes=30))


def phase_at(now):
    t = now.astimezone(IST).time()
    minutes = t.hour * 60 + t.minute
    if 330 <= minutes < 420:
        return "dawn"
    if 420 <= minutes < 1080:
        return "day"
    if 1080 <= minutes < 1140:
        return "dusk"
    return "night"


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}
        self.counts = {}
        self.tooltip = None

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == "td" and "data-date" in fields:
            self.days[fields["id"]] = fields["data-date"]
        if tag == "tool-tip":
            self.tooltip = fields.get("for")

    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.tooltip = None

    def handle_data(self, value):
        if self.tooltip:
            match = re.match(r"(No|[\d,]+) contributions? on ", value.strip())
            if match:
                self.counts[self.tooltip] = (
                    0 if match[1] == "No" else int(match[1].replace(",", ""))
                )


def read_data(args):
    saved = ROOT / "scripts/calendar.json"
    if args.offline:
        days = json.loads(saved.read_text())
    else:
        if args.source:
            html = args.source.read().decode("utf8")
        else:
            req = Request(
                "https://github.com/users/Jainil7227/contributions",
                headers={"User-Agent": "Jainil7227-profile"},
            )
            with urlopen(req, timeout=25) as response:
                html = response.read().decode("utf8")
        parser = Calendar()
        parser.feed(html)
        days = {d: parser.counts[key] for key, d in parser.days.items()}
    dates = sorted(date.fromisoformat(d) for d in days)
    if not 365 <= len(days) <= 372 or (dates[-1] - dates[0]).days + 1 != len(days):
        raise ValueError("Incomplete calendar. Previous city retained.")
    if (
        not args.source
        and not args.offline
        and abs((datetime.now(IST).date() - dates[-1]).days) > 2
    ):
        raise ValueError("Calendar date is stale")
    if not args.offline:
        saved.with_suffix(".tmp").write_text(json.dumps(days, sort_keys=True, indent=2) + "\n")
        saved.with_suffix(".tmp").replace(saved)
    months = defaultdict(list)
    for d, n in sorted(days.items()):
        months[d[:7]].append(n)
    print(
        dates[0],
        dates[-1],
        sum(days.values()),
        "contributions",
        sum(n > 0 for n in days.values()),
        "active days",
    )
    return dates, months


# Sky, horizon, distant hills, glass, shadow side, window, water, active day.
PALETTES = {
    "dawn": (
        "#4c659e",
        "#ffc8a0",
        "#766f92",
        "#495a84",
        "#293b60",
        "#8b98b8",
        "#415881",
        "#ffe8aa",
    ),
    "day": ("#4196db", "#d4f0ff", "#77a4b6", "#5891b0", "#315d83", "#97cbe0", "#267dac", "#fff0a3"),
    "dusk": (
        "#323775",
        "#fe9269",
        "#685479",
        "#39436a",
        "#202946",
        "#737497",
        "#30375f",
        "#ffda86",
    ),
    "night": (
        "#050f2b",
        "#315894",
        "#1c3460",
        "#1e3961",
        "#0c1c39",
        "#35608f",
        "#0c2344",
        "#ffdc8d",
    ),
}
MOTION = """
.train{animation:cross 19s linear infinite;animation-delay:-9s}
.car{animation:cross 11s linear infinite;animation-delay:-4s}
.cloud{animation:drift 26s ease-in-out infinite alternate}
.ripple{animation:drift 7s ease-in-out infinite alternate}
@keyframes cross{from{transform:translateX(-445px)}to{transform:translateX(1110px)}}
@keyframes drift{to{transform:translateX(48px)}}
"""


def tower(index, month, values, width, palette, rng):
    _, _, _, glass, side, pane, _, warm = palette
    total = sum(values)
    active = sum(n > 0 for n in values)
    if not total:
        return ""
    h = round(35 + 135 * sqrt(total / (total + 25)))
    face = width - 14
    facade = glass if index % 2 else side
    result = f'<g data-month="{month}" data-contributions="{total}"><title>{month} · {total} contributions · {active} active days</title>'
    result += box(0, -h, face, h + 74, 1, facade)
    result += f'<path d="M{face} {-h}l12 7V74h-12Z" fill="{side}"/>'
    result += line(f"M0 {-h}h{face}v{h}", pane, 1.5)
    if index % 3 == 0:
        result += box(7, -h - 9, face - 14, 9, 1, side) + line(f"M19 {-h-9}v-18", pane, 2)
        result += dot(19, -h - 28, 2.3, "#ff9686", 'class="pulse"')
    elif index % 3 == 1:
        result += f'<path d="M0 {-h}l{face} -14v14Z" fill="{glass}" stroke="{pane}"/>'
    else:
        result += box(4, -h - 5, face - 8, 4, 1, pane)
    cols = 5 if index % 2 else 4
    rows = (h - 11) // 10
    # Keep the gold windows above the foreground gate.
    available = (
        max(active, (rows - 6) * cols) if 425 < 21 + index * (width + 6) < 600 else rows * cols
    )
    slots = set(rng.sample(range(available), active))
    step = (face - 7) / cols
    for r in range(rows + 7):
        for c in range(cols):
            lit = r * cols + c in slots
            x = 4 + c * step
            y = -h + 7 + 10 * r
            if lit:
                result += dot(x + 3, y + 3, 7, warm, 'opacity=".14" class="pulse"')
            attr = 'class="active-day"' if lit else 'opacity=".63"'
            result += box(
                round(x, 1), y, round(step - 2, 1), 5, 0.6, warm if lit else pane, attr=attr
            )
        if r % 4 == 0 and index % 2:
            result += line(f"M0 {-h+14+10*r}h{face}", side, 2)
    return result + "</g>"


def rail():
    train = ""
    for i in range(4):
        x = i * 99
        train += box(x, 0, 98, 27, 6, "#c9e4f7", "#456689")
        train += box(x, 18, 98, 5, 1, "#4d79ce")
        for j in range(6):
            train += box(x + 6 + j * 15, 5, 11, 9, 2, "#163456")
            train += box(x + 7 + j * 15, 6, 9, 5, 1, "#ffdfa5" if j % 3 else "#83bddd")
        train += box(x + 22, 4, 11, 22, 1, "#48739a") + box(x + 24, 6, 7, 10, 0, "#94b2c9")
        train += dot(x + 15, 27, 3, "#08182d") + dot(x + 80, 27, 3, "#08182d")
    train += '<path d="M391 0q16 2 27 21l-4 6h-23Z" fill="#c4ddf4"/><path d="M397 4l10 3 6 9h-16Z" fill="#153557"/>'
    train += dot(414, 21, 3, "#fff9ca")
    return '<g class="train">' + train + "</g>"


def landscape(phase, months):
    rng = Random(7227)
    palette = PALETTES[phase]
    sky, horizon, hill, glass, side, pane, water, warm = palette
    art = f"""<defs><linearGradient id="sky" x2="0" y2="1"><stop stop-color="{sky}"/><stop offset="1" stop-color="{horizon}"/></linearGradient>
    <linearGradient id="river" x2="0" y2="1"><stop stop-color="{water}"/><stop offset="1" stop-color="{sky}"/></linearGradient></defs>"""
    art += box(0, 0, 1080, 332, 0, "url(#sky)")
    if phase in ("night", "dusk"):
        for i in range(82):
            art += dot(
                rng.randrange(1080),
                rng.randrange(170),
                rng.choice([0.8, 1, 1.5]),
                "#d3eeff",
                'class="pulse"' if i % 3 else "",
            )
    orb_x, orb_y = {"dawn": (218, 119), "day": (420, 59), "dusk": (777, 117), "night": (880, 62)}[
        phase
    ]
    orb = "#d6ecff" if phase == "night" else "#fff4c9"
    for r in [57, 46, 37]:
        art += dot(orb_x, orb_y, r, orb, 'opacity=".085"')
    art += dot(orb_x, orb_y, 29, orb)
    if phase == "night":
        art += dot(869, 53, 5, "#bacfec") + dot(884, 74, 7, "#c4dbef")
    art += '<g class="cloud" fill="#fff" opacity=".16">'
    for x, y in [(74, 85), (511, 53), (872, 142), (232, 36)]:
        art += f'<path d="M{x} {y}q12 -12 31 -9q21 -34 49 -8q19 -3 26 10l47 7Z"/>'
    art += "</g>"
    art += f'<path d="M0 185l83 -50 46 12 59 -11 117 47 119 -64 75 4 103 60 80 -20 53 12 147 -61 89 17 109 -41V324H0Z" fill="{hill}" opacity=".55"/>'
    art += f'<path d="M0 159l35 -22 26 5 57 38 169 41 205 -58 42 14 69 4 97 -57 100 53 79 -22 117 15 84 -64V350H0Z" fill="{hill}"/>'
    rng = Random(222)
    for x in range(-20, 1080, 21):
        height = rng.randrange(38, 130)
        art += box(x, 306 - height, 23, height, 1, side, attr='opacity=".53"')
        for j in range(7):
            art += box(x + rng.randrange(2, 19), 306 - rng.randrange(4, height), 3, 3, 0, pane)
    space = 1034 / len(months)
    for i, (month, days) in enumerate(months.items()):
        art += group(
            round(21 + i * space), 215, tower(i, month, days, int(space) - 6, palette, rng)
        )
    # Two hilltop radio masts and a stepped fort gate along the river.
    for x, y in [(21, 91), (1041, 52)]:
        art += line(f"M{x-8} {y+66}l8 -66 8 66m-14 -14l11 -14 -9 -12 6 -10", side, 2)
        art += dot(x, y, 3, "#ff9e8d", 'class="pulse"')
    gate = box(0, 17, 140, 58, 1, "#925f52")
    gate += box(28, 4, 84, 24, 1, "#bf8665")
    gate += '<path d="M17 6L43 -6H97L123 6Z M40 -7L70 -18L100 -7Z" fill="#5f3e41"/>'
    gate += line("M70 -17v-26", "#432c38", 2)
    gate += '<path d="M71 -44l22 5 -7 3 8 6 -23 -3Z" fill="#ff9861"/>'
    for x in [36, 51, 66, 81, 96]:
        gate += box(x, 9, 8, 12, 3, "#503241")
        gate += box(x + 2, 12, 4, 8, 1, warm)
    for x in [0, 114]:
        gate += box(x, 11, 26, 62, 5, "#c38968")
        for j in range(4):
            gate += box(x + 7 * j, 7, 5, 9, 1, "#c38968")
        gate += line(f"M{x} 21h26m-26 4h26", "#764843", 2)
    gate += '<path d="M49 71V44Q70 18 91 44V71Z" fill="#492e37" stroke="#e7ac79" stroke-width="4"/>'
    art += group(455, 166, gate)
    # A low riverside neighbourhood gives quiet months a foreground.
    for x in range(-10, 1080, 43):
        y = rng.randint(239, 273)
        art += box(x, y, 45, 315 - y, 0, side) + box(x, y, 45, 4, 0, glass)
        for k in range(4):
            art += box(x + 4 + 10 * k, y + 9, 6, 13, 1, pane)
        if x % 3 == 0:
            art += dot(x + 14, 267, 16, "#155065") + dot(x + 30, 271, 13, "#16475b")
    art += box(0, 310, 1080, 118, 0, "url(#river)")
    for i in range(85):
        x = rng.randrange(1080)
        y = rng.randrange(345, 423)
        art += box(
            x,
            y,
            rng.randrange(6, 67),
            rng.choice([1, 2, 3]),
            1,
            rng.choice([pane, glass, BLUE]),
            attr='class="ripple" opacity=".46"',
        )
    for x in range(-10, 1150, 128):
        art += f'<path d="M{x} 300v76h16v-13q4-47 56-47t56 47v13h16v-76Z" fill="#09182f"/>'
        art += box(x - 5, 369, 24, 9, 1, "#0c213c")
        art += line(f"M{x+16} 363q4 -47 56 -47t56 47", "#46678b", 2)
        for k in range(6):
            art += box(
                x + 45 + rng.randrange(-10, 10),
                348 + k * 9,
                rng.randrange(8, 31),
                2,
                1,
                warm,
                attr='class="pulse" opacity=".54"',
            )
    art += box(0, 281, 1080, 26, 0, "#152d48")
    art += line("M0 292H1080", "#7493aa", 1, 'stroke-dasharray="15 16"')
    car = (
        box(0, 284, 37, 10, 3, "#5eb8c4")
        + box(6, 279, 21, 7, 3, "#99d9de")
        + dot(7, 294, 4, side)
        + dot(28, 294, 4, side)
        + dot(37, 289, 2, warm)
    )
    art += '<g class="car">' + car + "</g>"
    for x in range(50, 1120, 128):
        art += line(f"M{x} 298v-22l7 -5h9", "#1a354e", 3)
        art += dot(x + 15, 272, 4, warm) + dot(x + 15, 272, 12, warm, 'opacity=".16"')
    art += box(0, 298, 1080, 8, 0, "#436281") + box(0, 305, 1080, 4, 0, "#8ca4bb")
    art += group(0, 217, rail())
    art += box(0, 247, 1080, 9, 0, "#132b4c") + box(0, 247, 1080, 3, 0, "#8ca8c7")
    for x in range(30, 1120, 152):
        art += line(f"M{x} 254l13 11v15m0 -15l13 -11", "#253e57", 7)
    return (
        '<clipPath id="view"><rect width="1080" height="428"/></clipPath><g clip-path="url(#view)">'
        + art
        + "</g>"
    )


def render(phase, dates, months):
    scene = landscape(phase, months)
    total = sum(map(sum, months.values()))
    active = sum(n > 0 for days in months.values() for n in days)
    period = f"{dates[0]:%d %b %Y} – {dates[-1]:%d %b %Y}"
    for mobile in (False, True):
        w = 640 if mobile else 1080
        y = 157 if mobile else 121
        bottom = y + round(428 * w / 1080)
        h = bottom + (134 if mobile else 105)
        art = box(0, 0, w, h, 0, "#0a1930")
        art += txt(35, 65, "Commit City", 48 if mobile else 54, 700, ICE, spacing=-2)
        art += txt(37, 104, "PUNE  /  " + phase.upper() + "  ·  IST", 20, 500, MINT, "mono")
        art += txt(
            w - 32, 63, f"{total} contributions", 24 if mobile else 33, 700, BLUE, align="end"
        )
        art += txt(w - 32, 101, f"{active} active days", 22, 500, ICE, align="end")
        if mobile:
            art += txt(36, 137, period, 21, 500, "#b9cfe7")
        art += group(0, y, scene, w / 1080)
        if mobile:
            art += txt(33, bottom + 39, "Monthly activity sets tower height.", 25, 600)
            art += txt(33, bottom + 76, "One gold window per active day.", 24, 500, "#bed3ea")
            art += txt(
                33, bottom + 109, "Quiet months leave a gap in the skyline.", 22, 500, "#bed3ea"
            )
        else:
            art += txt(36, bottom + 41, "Monthly activity sets tower height.", 25, 650)
            art += txt(
                36,
                bottom + 76,
                "One gold window per active day. Quiet months leave a gap.",
                21,
                500,
                "#c4d5e9",
            )
            art += txt(1045, bottom + 43, period, 22, 600, BLUE, align="end")
            art += txt(1045, bottom + 75, "Oldest to newest →", 19, 500, "#c4d5e9", align="end")
        write(
            "city-" + phase + ("-mobile" if mobile else ""),
            w,
            h,
            f"Pune at {phase} · {period} · {total} contributions",
            art,
            MOTION,
        )


def select_phase(phase, dates, months):
    readme = ROOT / "README.md"
    current = readme.read_text(encoding="utf8")
    updated, n = re.subn(
        r'(src(?:set)?=")assets/city-(day|night|dawn|dusk)(?=-mobile\.svg|\.svg)',
        rf"\1assets/city-{phase}",
        current,
    )
    if n != 2:
        raise ValueError("Expected both desktop and mobile city images")
    total = sum(map(sum, months.values()))
    active = sum(n > 0 for values in months.values() for n in values)
    summary = (
        f"Commit City — Pune, India, {phase}. {total:,} contributions on {active} active days "
        f"from {dates[0]:%d %b %Y} to {dates[-1]:%d %b %Y}. Monthly totals set tower height. "
        "One gold window per active day, oldest month on the left."
    )
    updated, count = re.subn('alt="Commit City [^"]*"', f'alt="{summary}"', updated)
    if count != 1:
        raise ValueError("City description missing")
    if current != updated:
        readme.write_text(updated, encoding="utf8", newline="\n")
    print("Pune", phase)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    sources = parser.add_mutually_exclusive_group()
    sources.add_argument("--source", type=argparse.FileType("rb"))
    sources.add_argument("--offline", action="store_true")
    parser.add_argument("--phase", choices=PALETTES)
    args = parser.parse_args()
    dates, months = read_data(args)
    for key in PALETTES:
        render(key, dates, months)
    select_phase(args.phase or phase_at(datetime.now(IST)), dates, months)
