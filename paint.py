#!/usr/bin/env python3
"""Repaints the profile of a GitHub user after Monet's "Impression, Sunrise".

Every stroke of light on the water is one day of the past year. Standard library only.

    GITHUB_TOKEN=... python3 paint.py 20ch
    python3 paint.py 20ch --data year.json     # offline, same shape as fetch() returns
"""
import base64
import datetime as dt
import json
import math
import os
import pathlib
import random
import sys
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
ART = HERE / "art"
W, H, HORIZON = 800, 430, 196

THEMES = {
    "day": {
        "sky": [["#e2703a", "#ee9254", "#d9835f", "#f0a970"], ["#c98f8c", "#b98a9c", "#d8a08c", "#a98aa6"],
                ["#8f86a6", "#9a90ae", "#7f7f9f", "#a89bb2"]],
        "under": ("#dd8c66", "#9c8ca8", "#7d8ea6"),
        "water": ["#8497ad", "#94a6b7", "#9c9bb6", "#788aa3", "#a7b3bf"],
        "deep": "#66799a", "land": ["#5f6486", "#6d6f90", "#575b7c"],
        "light": ["#f3c19b", "#f79a5b", "#f86a33", "#e8321b"],
        "orb": "#ee3420", "glow": "#ff8a4a", "ink": "#23222f", "sign": "#2a2536",
        "paper": "#fbf8f2", "edge": "#e4ddd0", "text": "#25222b", "soft": "#6f6875", "hot": "#d8391f",
    },
    "night": {
        "sky": [["#0b0e1f", "#0f1227", "#151735", "#0c1330"], ["#191b3d", "#211f49", "#1a2147", "#2a2552"],
                ["#232a55", "#2c2d5c", "#1d2549", "#37336a"]],
        "under": ("#0b0d1d", "#1c1c42", "#10182f"),
        "water": ["#17223f", "#1c2a4c", "#232a52", "#121b34", "#2a3561"],
        "deep": "#0d142a", "land": ["#0a0d1c", "#0d1124", "#11152b"],
        "light": ["#5a6bb0", "#8fa2ea", "#c6d2ff", "#ffffff"],
        "orb": "#f4f3ff", "glow": "#8f9cff", "ink": "#05060d", "sign": "#aab4e6",
        "paper": "#0d0f1a", "edge": "#252a42", "text": "#f1f0fa", "soft": "#9a9db8", "hot": "#a9b7ff",
    },
}
PAINT = {"Rust": "#e0632e", "Python": "#3f78b5", "Shell": "#6fae4a", "C": "#8b8b93", "Swift": "#f0913a",
         "TypeScript": "#3a7bd0", "JavaScript": "#e8c93f", "HTML": "#dc5a3a", "CSS": "#7a55b8", "Lua": "#3b4fa8"}
SPARE = ["#b5627f", "#4f9d96", "#c4a14a", "#7b6fb0"]


def font(name, file):
    data = base64.b64encode((HERE / "fonts" / file).read_bytes()).decode()
    return f"@font-face{{font-family:{name};src:url(data:font/woff2;base64,{data}) format('woff2')}}"


def fetch(login, token):
    query = """query($l:String!){user(login:$l){
      contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount contributionLevel}}}}
      repositories(first:100,ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false){nodes{
        languages(first:20){edges{size node{name}}}}}}}"""
    request = urllib.request.Request(
        "https://api.github.com/graphql", json.dumps({"query": query, "variables": {"l": login}}).encode(),
        {"Authorization": f"Bearer {token}", "User-Agent": "profile-painter"})
    with urllib.request.urlopen(request, timeout=30) as reply:
        answer = json.load(reply)
    if answer.get("errors"):
        raise SystemExit(answer["errors"])
    user = answer["data"]["user"]
    levels = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
    days = [[d["date"], d["contributionCount"], levels.index(d["contributionLevel"])]
            for w in user["contributionsCollection"]["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    sizes = {}
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            sizes[edge["node"]["name"]] = sizes.get(edge["node"]["name"], 0) + edge["size"]
    return {"days": days, "languages": sizes}


def dab(rng, x, y, length, lift=2.0, tilt=0.0):
    """One brush mark as path data, centred on x and y."""
    half = length / 2
    return (f"M{x - half:.0f} {y - tilt * half + rng.uniform(-.6, .6):.1f}"
            f"q{half:.0f} {rng.uniform(-lift, lift):.1f} {length:.0f} {2 * tilt * half:.1f}")


def layer(marks):
    """Merge marks that share a colour and a width, to keep the file small."""
    groups = {}
    for colour, width, opacity, path in marks:
        groups.setdefault((colour, width, opacity), []).append(path)
    return "".join(f'<path stroke="{c}" stroke-width="{w}" opacity="{o}" d="{"".join(p)}"/>'
                   for (c, w, o), p in groups.items())


def painting(days, theme, name):
    t, rng, out = THEMES[theme], random.Random(1872), []
    night = theme == "night"
    sun_x, sun_y = 548, 104

    out.append(f'<rect width="{W}" height="{H}" fill="url(#under)"/>')
    for _ in range(3):  # Sky, from the top band to the haze above the harbour.
        marks = []
        for _ in range(190):
            y = rng.uniform(-4, HORIZON + 4)
            band = min(2, max(0, int(y / HORIZON * 3 + rng.uniform(-.55, .55))))
            marks.append((rng.choice(t["sky"][band]), rng.choice([4, 7, 11]), .5,
                          dab(rng, rng.uniform(-10, W + 10), y, rng.uniform(26, 92), 5, rng.uniform(-.24, .05))))
        out.append(f'<g>{layer(marks)}</g>')

    if night:
        stars = "".join(f'<circle class="star" style="animation-delay:{rng.uniform(-6, 0):.1f}s" cx="{rng.uniform(20, 780):.0f}"'
                        f' cy="{rng.uniform(12, 120):.0f}" r="{rng.choice([.9, 1.2, 1.7])}"/>' for _ in range(34))
        out.append(f'<g fill="#fff">{stars}</g>')
    out.append(f'<circle class="glow" cx="{sun_x}" cy="{sun_y}" r="120" fill="url(#glow)"/>')

    marks = []  # The harbour: masts, cranes and smoke, barely there.
    for centre, spread, tall in ((92, 80, 86), (250, 60, 50), (690, 90, 62)):
        for _ in range(17):
            x = rng.gauss(centre, spread / 2)
            top = HORIZON - rng.uniform(.2, 1) * tall
            marks.append((rng.choice(t["land"]), rng.choice([1.6, 3, 5]), .5,
                          f"M{x:.0f} {HORIZON + 2}Q{x + rng.uniform(-4, 4):.0f} {(top + HORIZON) / 2:.0f} {x + rng.uniform(-6, 6):.0f} {top:.0f}"))
    for _ in range(80):
        marks.append((rng.choice(t["land"]), rng.choice([3, 5, 8]), .42,
                      dab(rng, rng.uniform(0, W), HORIZON - abs(rng.gauss(0, 8)), rng.uniform(24, 80), 2)))
    out.append(f'<g>{layer(marks)}</g>')

    if night:  # The moon of Nox, with its notch.
        r = 27
        out.append(f'<path fill="{t["orb"]}" d="M{sun_x - 11} {sun_y - 24.6:.1f}A{r} {r} 0 1 0 {sun_x + 11} {sun_y - 24.6:.1f}'
                   f'q-2 1 -2 4v1q0 4 -4 4h-10q-4 0 -4 -4v-1q0 -3 -2 -4z"/>')
    else:
        out.append(f'<circle cx="{sun_x}" cy="{sun_y}" r="19" fill="{t["orb"]}"/>'
                   f'<path stroke="#ff6a45" stroke-width="5" opacity=".7" d="M{sun_x - 9} {sun_y - 6}q8 -5 16 -1"/>')

    out.append(f'<rect y="{HORIZON}" width="{W}" height="{H - HORIZON}" fill="url(#sea)"/>')
    marks = []
    for _ in range(420):  # Quiet water under the year.
        depth = rng.random() ** .8
        marks.append((rng.choice(t["water"] + [t["deep"]]), rng.choice([2, 3, 5]) + round(depth * 3), .5,
                      dab(rng, rng.uniform(-10, W + 10), HORIZON + 4 + depth * (H - HORIZON), 18 + depth * 46, 2)))
    out.append(f'<g>{layer(marks)}</g>')

    for i in range(15):  # The sun's own path on the water.
        depth = i / 14
        half = 9 + 17 * depth + rng.uniform(-4, 6)
        out.append(f'<path class="path" style="animation-delay:{-i * .37:.2f}s" stroke="{t["orb"]}" stroke-width="{2.4 + 3.4 * depth:.1f}"'
                   f' opacity="{.8 - .45 * depth:.2f}" d="{dab(rng, sun_x + rng.uniform(-7, 7), HORIZON + 9 + 216 * depth ** 1.15, half * 2, 3)}"/>')

    first = dt.date.fromisoformat(days[0][0])
    offset = (first.weekday() + 1) % 7
    weeks = (len(days) + offset - 1) // 7 + 1
    step = (W - 24) / weeks
    columns = {}
    for n, (date, _, level) in enumerate(days):
        week, row = divmod(n + offset, 7)
        own = random.Random(date)  # A day keeps its brush mark from one night to the next.
        depth = row / 6
        x = 12 + step * (week + .5) + own.uniform(-3, 3)
        y = HORIZON + 16 + 186 * depth ** 1.2 + own.uniform(-4, 4)
        length = step * (1.0 + .5 * depth) + level * 2.4
        if level:
            colour, width, opacity = t["light"][level - 1], round(2.6 + 3 * depth + level * .5, 1), .95
        else:
            colour, width, opacity = own.choice(t["water"]), round(2 + 2.6 * depth, 1), .6
        columns.setdefault(week, []).append((colour, width, opacity, dab(own, x, y, length, 2.4)))
        if level > 1:  # A second bristle, a little lighter.
            columns[week].append((t["light"][max(0, level - 2)], 1.4, .9, dab(own, x + 2, y - width * .35, length * .7, 1.4)))
    for week, marks in columns.items():
        out.append(f'<g class="week" style="animation-delay:{.25 + week * .045:.2f}s,{-(week * 7 % 50) / 10}s">{layer(marks)}</g>')

    def boat(x, y, s, people, delay):
        folk = "".join(f'<path stroke="{t["ink"]}" stroke-width="{4.6 if i else 5.4}" d="M{px} -2q1 -9 {lean} -{tall}"/>'
                       f'<circle cx="{px + lean}" cy="-{tall + 5}" r="3.4" fill="{t["ink"]}"/>'
                       for i, (px, lean, tall) in enumerate(people))
        shade = "".join(f'<path stroke="{t["ink"]}" stroke-width="{3.4 - i * .7:.1f}" opacity="{.5 - i * .13:.2f}" d="M{-26 + i * 7} {13 + i * 8}q{22 - i * 5} 3 {44 - i * 11} 0"/>' for i in range(3))
        return (f'<g transform="translate({x} {y}) scale({s})"><g class="boat" style="animation-delay:{delay}s">{shade}'
                f'<path fill="{t["ink"]}" d="M-40 -4q38 7 78 -2q-6 13 -20 14h-38q-14 -1 -20 -12z"/>{folk}'
                f'<path stroke="{t["ink"]}" stroke-width="1.8" d="M4 -14L34 10"/></g></g>')
    out.append(boat(214, 262, .62, [(-8, 1, 12), (8, 2, 10)], -3))
    out.append(boat(372, 326, 1.12, [(-4, 1, 20), (18, 3, 12)], 0))

    year = days[-1][0][2:4]
    out.append(f'<text x="30" y="{H - 24}" font-family="sign" font-size="38" fill="{t["sign"]}" transform="rotate(-3 30 {H - 24})">{name}. {year}</text>')

    lit = sum(1 for d in days if d[1])
    sky, sea = t["under"][0], t["under"][2]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="A harbour at {'night' if night else 'sunrise'}. {lit} strokes of light on the water, one per day with contributions in the past year.">
<style>{font("sign", "sign.woff2")}
.week{{animation:lay .9s ease-out backwards,sway 7s ease-in-out infinite}}
.path{{animation:shine 4.5s ease-in-out infinite}}
.glow{{transform-origin:{sun_x}px {sun_y}px;animation:breathe 8s ease-in-out infinite}}
.boat{{animation:bob 6s ease-in-out infinite}}
.star{{animation:shine 6s ease-in-out infinite}}
@keyframes lay{{from{{opacity:0}}}}
@keyframes sway{{50%{{transform:translate(2.5px,1.2px)}}}}
@keyframes shine{{50%{{opacity:.35}}}}
@keyframes breathe{{50%{{transform:scale(1.14);opacity:.8}}}}
@keyframes bob{{50%{{transform:translateY(2.5px) rotate(-1.1deg)}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<defs><clipPath id="c"><rect width="{W}" height="{H}" rx="14"/></clipPath>
<linearGradient id="under" x2="0" y2="1"><stop stop-color="{sky}"/><stop offset=".45" stop-color="{t['under'][1]}"/></linearGradient>
<linearGradient id="sea" x2="0" y2="1"><stop stop-color="{t['under'][1]}"/><stop offset=".3" stop-color="{sea}"/></linearGradient>
<radialGradient id="glow"><stop stop-color="{t['glow']}" stop-opacity=".62"/><stop offset="1" stop-color="{t['glow']}" stop-opacity="0"/></radialGradient></defs>
<g clip-path="url(#c)" fill="none" stroke-linecap="round">{"".join(out)}</g></svg>
"""


def numbers(days):
    """Totals, longest run and best day. A quiet today does not matter to any of them."""
    longest = run = 0
    for _, count, _ in days:
        run = run + 1 if count else 0
        longest = max(longest, run)
    best = max(days, key=lambda d: (d[1], d[0]))
    return sum(d[1] for d in days), sum(1 for d in days if d[1]), longest, best


def label(days, languages, theme, name):
    """The card on the wall next to the painting."""
    t, height = THEMES[theme], 372
    total, lit, longest, best = numbers(days)
    when = dt.date.fromisoformat(best[0])
    cells = [(f"{total:,}", "contributions"), (str(lit), "days with light"),
             (str(longest), "days in a row"), (str(best[1]), f"on {when:%b} {when.day}, a record")]
    span = f"{days[0][0][:4]}–{days[-1][0][:4]}"
    out = [f'<rect x=".75" y=".75" width="{W - 1.5}" height="{height - 1.5}" rx="14" fill="{t["paper"]}" stroke="{t["edge"]}" stroke-width="1.5"/>',
           f'<text x="40" y="62" class="s" font-size="38" fill="{t["text"]}">{name}</text>',
           f'<text x="40" y="98" class="i" font-size="27" fill="{t["soft"]}">Impression, 365 days. Code on water, {span}</text>']
    for i, (big, small) in enumerate(cells):
        x = 40 + i * 186
        out.append(f'<text x="{x}" y="188" class="s" font-size="68" fill="{t["hot"] if i == 0 else t["text"]}">{big}</text>'
                   f'<text x="{x}" y="219" class="i" font-size="25" fill="{t["soft"]}">{small}</text>')
    whole = sum(languages.values()) or 1
    ranked = [(n, s / whole) for n, s in sorted(languages.items(), key=lambda p: -p[1]) if s / whole >= .01][:4]
    rng, x = random.Random(1874), 40
    room = 720 - 10 * max(0, len(ranked) - 1)
    weight = sum(math.sqrt(s) for _, s in ranked) or 1
    for i, (lang, share) in enumerate(ranked):  # Paint squeezed on a palette, one dab per language.
        wide = 150 + (room - 150 * len(ranked)) * math.sqrt(share) / weight
        colour = PAINT.get(lang, SPARE[i % 4])
        strokes = "".join(f'<path d="M{x + 9 + rng.uniform(0, 5):.0f} {268 + k * 7 + rng.uniform(-1, 1):.1f}q{wide / 2:.0f} {rng.uniform(-5, 5):.1f} {wide - 20 - rng.uniform(0, 10):.0f} {rng.uniform(-2, 2):.1f}"'
                          f' stroke-width="{rng.uniform(8, 11):.1f}" opacity="{rng.uniform(.72, .98):.2f}"/>' for k in range(4))
        part = f"{share * 100:.0f}%"
        out.append(f'<g class="dab" style="animation-delay:{.3 + i * .18:.2f}s" stroke="{colour}" fill="none" stroke-linecap="round">{strokes}</g>'
                   f'<text x="{x + 4}" y="331" class="i" font-size="25" fill="{t["text"]}">{lang} <tspan fill="{t["soft"]}">{part}</tspan></text>')
        x += wide + 10
    spoken = f"{total} contributions in the past year, {lit} active days, {longest} days in a row at best, {best[1]} on the busiest day. " + ", ".join(f"{n} {s * 100:.1f}%" for n, s in ranked)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height}" role="img" aria-label="{spoken}">
<style>{font("roman", "serif.woff2")}{font("ital", "italic.woff2")}
.s{{font-family:roman,Georgia,serif}}.i{{font-family:ital,Georgia,serif}}
.dab{{animation:in .8s ease-out backwards}}@keyframes in{{from{{opacity:0;transform:translateX(-14px)}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
{"".join(out)}</svg>
"""


def nox():
    """The Nox card. The notch opens once and stays open."""
    logo = base64.b64encode((ART / "nox-logo.png").read_bytes()).decode()
    rng = random.Random(7)
    sky = layer([(rng.choice(["#171a33", "#1f1d42", "#12172e", "#2a2653", "#0f1530"]), rng.choice([9, 14, 20]), .55,
                  dab(rng, rng.uniform(0, W), rng.uniform(0, 300), rng.uniform(70, 190), 8, rng.uniform(-.2, .05))) for _ in range(150)])
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} 300" role="img" aria-label="Nox, a tiny native notch companion for your Mac. Built in Rust.">
<style>{font("roman", "serif.woff2")}{font("ital", "italic.woff2")}
.s{{font-family:roman,Georgia,serif}}.i{{font-family:ital,Georgia,serif}}
.notch{{transform-origin:400px 0;animation:open .9s cubic-bezier(.2,1.25,.35,1) .9s backwards}}
.in{{animation:in .5s ease-out 1.45s backwards}}
@keyframes open{{from{{transform:scale(.3,.17)}}}}@keyframes in{{from{{opacity:0;transform:translateY(-8px)}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<defs><clipPath id="c"><rect width="{W}" height="300" rx="14"/></clipPath></defs>
<g clip-path="url(#c)"><rect width="{W}" height="300" fill="#14162c"/><g fill="none" stroke-linecap="round">{sky}</g>
<path class="notch" d="M76 0h648q-16 0 -16 16v178q0 34 -34 34H126q-34 0 -34 -34V16q0 -16 -16 -16z" fill="#000"/>
<g class="in"><image x="124" y="36" width="156" height="156" href="data:image/png;base64,{logo}"/>
<text x="312" y="108" class="s" font-size="76" fill="#fff">Nox</text>
<text x="314" y="148" class="i" font-size="29" fill="#b9bdd8">A tiny notch companion</text>
<text x="314" y="181" class="i" font-size="29" fill="#b9bdd8">for your Mac, in Rust</text></g>
<text x="400" y="272" text-anchor="middle" class="i" font-size="26" fill="#d6d9f2">Now on show</text></g></svg>
"""


def main():
    login = sys.argv[1]
    if "--data" in sys.argv:
        year = json.loads(pathlib.Path(sys.argv[sys.argv.index("--data") + 1]).read_text())
    else:
        year = fetch(login, os.environ["GITHUB_TOKEN"])
    name = os.environ.get("PAINTER", login)
    ART.mkdir(exist_ok=True)
    for theme in THEMES:
        (ART / f"impression-{theme}.svg").write_text(painting(year["days"], theme, name))
        (ART / f"label-{theme}.svg").write_text(label(year["days"], year["languages"], theme, name))
    (ART / "nox.svg").write_text(nox())
    print(*numbers(year["days"]))


if __name__ == "__main__":
    main()
