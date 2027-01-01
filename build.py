#!/usr/bin/env python3
"""Builds the site from content/ into the repo root.

Run: python3 -I build.py          (pages only)
     python3 -I build.py --og     (pages, then re-render the share images with headless Chrome)
     python3 -I build.py --releases     (fetch the Mac utilities' release notes with gh, then build the pages)
"""
import base64
import datetime
import hashlib
import html
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent
CONTENT = ROOT / "content"
SITE = json.loads((CONTENT / "apps.json").read_text())
CONTACT = SITE["contact"]
GITHUB = SITE["github"]
LINKEDIN = SITE["linkedin"]
APPS = SITE["apps"]
MAC = json.loads((CONTENT / "mac.json").read_text())
SITE_URL = "https://gfranks.github.io"
YEAR = 2026
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

ROLE = "Mobile technical lead · iOS & Android"
INTRO = ("I lead mobile teams and build apps end to end, from the first sketch to the App Store: "
         "Swift and SwiftUI, Kotlin and Compose, and the web and backend behind them.")

NOW = [("Mobile technical lead", "Wahoo Fitness", "https://www.wahoofitness.com"),
       ("Co-Founder", "C&F Solutions LLC", "/fieldfrog/")]

ROTATING = ["iPhone", "iPad", "Android", "the web"]

DEVICE_SIZE = {"framed": (538, 1100), "store": (506, 1100), "wide": (1100, 506)}

PAGES = [("privacy", "Privacy Policy"), ("terms", "Terms of Use"), ("support", "Support")]

REDIRECTS = {"pyllar": "fieldfrog"}

SKILLS = [
    ("Apple platforms", ["Swift", "Swift Concurrency", "SwiftUI", "UIKit", "AppKit", "SwiftData", "CloudKit", "Metal",
                         "Network framework", "CryptoKit", "Core Bluetooth", "HealthKit", "MapKit", "Swift Charts", "PencilKit",
                         "WidgetKit", "ActivityKit", "App Intents", "StoreKit", "Swift Testing", "Swift Package Manager",
                         "XcodeGen", "Instruments", "TestFlight"]),
    ("Android", ["Kotlin", "Java", "Jetpack Compose", "Material Design 3", "Coroutines & Flow", "Hilt / Dagger", "Room",
                 "Retrofit / OkHttp", "WorkManager", "Firebase", "Bluetooth LE", "Espresso & Compose UI tests",
                 "JUnit & MockK", "R8 / ProGuard", "Android Studio profilers", "Gradle", "Google Play releases"]),
    ("Web & backend", ["TypeScript", "Node.js", "Fastify", "Next.js", "React", "REST & OpenAPI", "PostgreSQL", "Drizzle",
                       "Redis", "Typesense", "Docker", "GitHub Actions", "AWS", "DigitalOcean", "Linux server ops"]),
    ("Product & leadership", ["Technical leadership", "Mentoring", "Architecture reviews", "Code review standards",
                              "Product design", "Cross-platform API design", "Platform parity", "Accessibility",
                              "Privacy-first design", "Release management", "App Store Optimization",
                              "AI features with the Claude API"]),
]

ARROW = '<svg class="ic" viewBox="0 0 16 16" aria-hidden="true"><path d="M5 11 11 5M6 5h5v5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'
NEXT = '<svg class="ic" viewBox="0 0 16 16" aria-hidden="true"><path d="M3 8h10M9 4l4 4-4 4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'
MAIL = '<svg class="ic logo" viewBox="0 0 16 16" aria-hidden="true"><rect x="1.5" y="3" width="13" height="10" rx="2" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="m2.5 4.5 5.5 4 5.5-4" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>'
GITHUB_LOGO = '<svg class="ic logo" viewBox="0 0 16 16" aria-hidden="true"><path fill="currentColor" d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0 0 16 8c0-4.42-3.58-8-8-8z"/></svg>'
LINKEDIN_LOGO = '<svg class="ic logo" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M20.45 20.45h-3.55v-5.57c0-1.33-.03-3.04-1.85-3.04-1.85 0-2.14 1.45-2.14 2.94v5.67H9.36V9h3.41v1.56h.05c.48-.9 1.64-1.85 3.37-1.85 3.6 0 4.27 2.37 4.27 5.46v6.28zM5.34 7.43a2.06 2.06 0 1 1 0-4.13 2.06 2.06 0 0 1 0 4.13zM7.12 20.45H3.56V9h3.56v11.45zM22.23 0H1.77C.79 0 0 .77 0 1.73v20.54C0 23.23.79 24 1.77 24h20.45c.98 0 1.78-.77 1.78-1.73V1.73C24 .77 23.2 0 22.22 0h.01z"/></svg>'
DOWNLOAD = '<svg class="ic" viewBox="0 0 16 16" aria-hidden="true"><path d="M8 2.5v7.5M4.5 7 8 10.5 11.5 7M3 13.5h10" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'
BACK = '<svg class="ic" viewBox="0 0 16 16" aria-hidden="true"><path d="M10 3 5 8l5 5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'

e = html.escape


def asset_version(name):
    return hashlib.sha256((ROOT / "assets" / name).read_bytes()).hexdigest()[:8]


def head(title, description, icon, extra_css, path, og_image, app_id=None, scripts=()):
    data_app = f' data-app="{app_id}"' if app_id else ""
    icon_type = "image/svg+xml" if icon.endswith(".svg") else "image/jpeg"
    if icon.endswith(".jpg"):
        touch = f'\n<link rel="apple-touch-icon" href="{icon}">'
    else:
        icon = f"{icon}?v={asset_version('favicon.svg')}"
        touch = (f'\n<link rel="icon" href="/favicon.ico?v={asset_version("../favicon.ico")}" sizes="48x48">'
                 f'\n<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png?v={asset_version("apple-touch-icon.png")}">')
    css = "".join(f'\n<link rel="stylesheet" href="/assets/{c}?v={asset_version(c)}">' for c in extra_css)
    js = "".join(f'\n<script src="/assets/{j}?v={asset_version(j)}" defer></script>' for j in scripts)
    image = f"{SITE_URL}/assets/og/{og_image}.jpg?v={asset_version(f'og/{og_image}.jpg')}"
    return f"""<!doctype html>
<html lang="en"{data_app}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<link rel="canonical" href="{SITE_URL}{path}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Garrett Franks">
<meta property="og:url" content="{SITE_URL}{path}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:image" content="{image}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{e(title)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{image}">
<link rel="icon" type="{icon_type}" href="{icon}">{touch}{css}{js}
</head>
"""


def footer():
    linkedin = f' · <a href="{e(LINKEDIN)}">LinkedIn</a>' if LINKEDIN else ""
    return f"""
  <footer>
    <p><a href="/">Garrett Franks</a> · <a href="mailto:{CONTACT}">{CONTACT}</a> · <a href="{GITHUB}">GitHub</a>{linkedin}</p>
    <p class="fine">© {YEAR} Garrett Franks</p>
  </footer>

</body>
</html>
"""


def primary_link(app, cls):
    if app["appStore"]:
        return f'<a class="{cls}" href="{e(app["appStore"])}">View on the App Store {ARROW}</a>'
    if app["website"]:
        host = app["website"].split("//", 1)[1]
        return f'<a class="{cls}" href="{e(app["website"])}">{e(host)} {ARROW}</a>'
    return ""
    return f'<span class="{cls} soon">Coming soon to the App Store</span>'


def chips(items):
    return '<ul class="chips">' + "".join(f"<li>{e(i)}</li>" for i in items) + "</ul>"


def profile_links():
    links = [f'<a class="cta primary" href="mailto:{CONTACT}">{MAIL} Email me</a>',
             f'<a class="cta" href="{GITHUB}">{GITHUB_LOGO} GitHub</a>']
    if LINKEDIN:
        links.append(f'<a class="cta" href="{e(LINKEDIN)}">{LINKEDIN_LOGO} LinkedIn</a>')
    return "".join(links)


def icon_src(a):
    return f"/assets/icons/{a}.jpg?v={asset_version(f'icons/{a}.jpg')}"


def device(app, screen, cls):
    path = f'devices/{app["id"]}/{screen["file"]}.webp'
    style = app.get("screenStyle", "framed")
    width, height = DEVICE_SIZE[style]
    return (f'<img class="{cls} device-{style}" src="/assets/{path}?v={asset_version(path)}" alt="{e(screen["alt"])}" '
            f'width="{width}" height="{height}" decoding="async">')


def rotator():
    on = ' class="on"'
    words = "".join(f'<span{on if i == 0 else ""}>{e(w)}</span>' for i, w in enumerate(ROTATING))
    spoken = ", ".join(ROTATING[:-1]) + " and " + ROTATING[-1]
    return f'<span class="rotator" aria-hidden="true">{words}</span><span class="sr-only">{e(spoken)}</span>'


def app_tile(app, i, big, count, wide=False):
    a = app["id"]
    screens = app["screens"]
    peek = device(app, screens[1], "peek rear") + device(app, screens[0], "peek front")
    size = " big" if big else (" wide" if wide or (i == count - 1 and count % 2 == 0) else "")
    return f"""
        <article class="tile rise tilt app-tile{size}" data-app="{a}" style="--i:{i}">
          <img class="tile-icon" src="{icon_src(a)}" alt="" width="512" height="512">
          <p class="kind">{e(app["kind"])} <span class="status">{e(app["status"])}</span></p>
          <h3><a class="tile-main" href="/{a}/">{e(app["name"])}<span class="sr-only">: see how it's built</span></a></h3>
          <p class="tagline">{e(app["tagline"])}</p>
          <p class="tile-links"><span class="cue" aria-hidden="true">See how it's built {NEXT}</span>{primary_link(app, "secondary")}</p>
          {peek}
        </article>"""


def home():
    work = [app for app in APPS if app.get("group") != "games"]
    featured = next((app for app in work if app.get("featured")), work[0])
    ordered = [featured] + [app for app in work if app is not featured]
    tiles = "".join(app_tile(app, i, app is featured, len(ordered)) for i, app in enumerate(ordered))
    games = [app for app in APPS if app.get("group") == "games"]
    game_tiles = "".join(app_tile(app, i, False, 0, wide=True) for i, app in enumerate(games))
    groups = "".join(f"""
        <div class="tile rise tilt{' skill-lead' if i < 2 else ''}" style="--i:{i}">
          <h3>{e(title)}</h3>
          {chips(items)}
        </div>""" for i, (title, items) in enumerate(SKILLS))

    utilities = "".join(mac_tile(tool, i) for i, tool in enumerate(MAC))
    on_store = sum(1 for app in APPS if app["appStore"])
    now = "".join(f'<li><span>{e(role)}</span> <a href="{e(url)}">{e(org)}</a></li>' for role, org, url in NOW)
    return head("Garrett Franks", f"{ROLE}. {INTRO}", "/assets/favicon.svg", ["base.css", "themes.css", "home.css", "mac.css"], "/",
                "home", scripts=["home.js"]) + f"""<body class="home">

  <div class="tint" aria-hidden="true"></div>
  <div class="aurora" aria-hidden="true"><span></span><span></span><span></span><span></span></div>

  <header class="intro">
    <p class="eyebrow">{ROLE}</p>
    <h1>Garrett Franks</h1>
    <p class="lead">I lead mobile teams and build apps end to end, from the first sketch to the App Store, for {rotator()}</p>
    <ul class="now" aria-label="Currently">{now}</ul>
    <div class="ctas">{profile_links()}</div>
    <dl class="stats">
      <div style="--i:0"><dt>{len(APPS)}</dt><dd>Products</dd></div>
      <div style="--i:1"><dt>{on_store}</dt><dd>On the App Store</dd></div>
      <div style="--i:2"><dt>4</dt><dd>Platforms</dd></div>
      <div style="--i:3"><dt>0</dt><dd>Trackers</dd></div>
    </dl>
  </header>

  <main>
    <section class="work" aria-labelledby="work-title">
      <h2 class="section-title" id="work-title">Selected work</h2>
      <div class="bento app-tiles">{tiles}
      </div>
    </section>

    <section class="work games-work" aria-labelledby="games-title">
      <h2 class="section-title" id="games-title">Games</h2>
      <div class="bento app-tiles">{game_tiles}
      </div>
    </section>

    <section class="work mac-work" aria-labelledby="mac-title">
      <h2 class="section-title" id="mac-title">Mac utilities</h2>
      <div class="bento app-tiles">{utilities}
      </div>
    </section>

    <section class="skills" aria-labelledby="skills-title">
      <h2 class="section-title" id="skills-title">What I work with</h2>
      <div class="bento">{groups}
      </div>
    </section>

    <section class="contact">
      <h2>Let's talk</h2>
      <p>Hiring a mobile lead, or curious how something here was built? Email me and I'll get back to you.</p>
      <div class="ctas">{profile_links()}</div>
    </section>
  </main>
""" + footer()


def app_hero(app, subtitle):
    a = app["id"]
    return f"""
  <div class="hero">
    <a class="back" href="/">{BACK} Garrett Franks</a>
    <a href="/{a}/"><img src="{icon_src(a)}" alt="{e(app["name"])} icon" width="512" height="512"></a>
    <h1>{e(app["name"])}</h1>
    <p>{e(subtitle)}</p>
  </div>
"""


def pillbar(app, current=None):
    if not app["legal"]:
        return ""
    current_attr = ' aria-current="page"'
    links = "".join(
        f'<a href="/{app["id"]}/{slug}/"{current_attr if slug == current else ""}>{title}</a>'
        for slug, title in PAGES)
    return f'\n  <nav class="pillbar">{links}</nav>\n'


def architecture(app):
    tiers = []
    for i, tier in enumerate(app.get("architecture", [])):
        nodes = "".join(f'<li><strong>{e(n["name"])}</strong><span>{e(n["detail"])}</span></li>' for n in tier["nodes"])
        flow = f'\n        <p class="flow rise" style="--i:{i}"><span>{e(tier["flow"])}</span></p>' if tier.get("flow") else ""
        cols = {1: 1, 2: 2, 3: 3, 4: 2}.get(len(tier["nodes"]), 3)
        tiers.append(f'\n        <div class="tier rise" style="--i:{i}"><h3>{e(tier["label"])}</h3><ul style="--cols:{cols}">{nodes}</ul></div>{flow}')
    if not tiers:
        return ""
    return f"""
    <section class="block" aria-labelledby="arch-title">
      <h2 class="block-title" id="arch-title">How it fits together</h2>
      <div class="arch">{"".join(tiers)}
      </div>
    </section>
"""


def built_spans(highlights, cols=3):
    """Column span per highlight tile: the first and the longest get two columns, and rows always fill."""
    spans, col = [], 0
    for i, text in enumerate(highlights):
        span = 2 if i == 0 or len(text) >= 200 else 1
        span = min(span, cols - col)
        spans.append(span)
        col = (col + span) % cols
    if col:
        spans[-1] += cols - col
    return spans


def app_page(app):
    a = app["id"]
    screens = app["screens"]
    status = "" if app["appStore"] else f'<span class="hero-status">{e(app["status"])}</span>'
    built = "".join(f"""
        <div class="tile rise tilt" style="--i:{i};--span:{span}"><span class="num" aria-hidden="true">{i + 1:02d}</span><p>{e(text)}</p></div>"""
                    for i, (text, span) in enumerate(zip(app["highlights"], built_spans(app["highlights"]))))
    shots = "".join(f"\n        {device(app, s, 'shot')}" for s in screens)
    tablet = ""
    if app.get("tabletScreens"):
        def pad(s):
            path = f'devices/{a}/ipad-{s["file"]}.webp'
            return (f'<img class="shot device-tablet" src="/assets/{path}?v={asset_version(path)}" alt="{e(s["alt"])}" '
                    f'width="1400" height="1050" decoding="async" loading="lazy">')
        pads = "".join(f"\n        {pad(s)}" for s in app["tabletScreens"])
        tablet = f"""
    <section class="block screens" aria-labelledby="ipad-title">
      <h2 class="block-title" id="ipad-title">On iPad</h2>
      <div class="gallery" tabindex="0" role="region" aria-label="{e(app["name"])} on iPad, scrolls sideways">{pads}
      </div>
    </section>
"""
    legal = ""
    if app["legal"]:
        links = "".join(f'\n      <a href="/{a}/{slug}/"><span>{title}</span>{ARROW}</a>' for slug, title in PAGES)
        legal = f'\n    <nav class="legal" aria-label="{e(app["name"])} policies">{links}\n    </nav>\n'
    return head(f'{app["name"]} — Garrett Franks', f'{app["name"]}: {app["tagline"]}', f"/assets/icons/{a}.jpg",
                ["base.css", "themes.css", "app.css"], f"/{a}/", a, a, scripts=["home.js"]) + f"""<body>

  <header class="app-hero">
    <a class="back" href="/">{BACK} Garrett Franks</a>
    <div class="hero-grid">
      <div class="hero-copy">
        <img class="hero-icon" src="{icon_src(a)}" alt="" width="512" height="512">
        <h1>{e(app["name"])}</h1>
        <p class="hero-kind">{e(app["kind"])} · {e(app["platforms"])}</p>
        <p class="hero-tagline">{e(app["tagline"])}</p>
        <div class="hero-actions">{primary_link(app, "hero-store")}{status}</div>
      </div>
      <div class="hero-phones">{device(app, screens[1], "phone rear")}{device(app, screens[0], "phone front")}</div>
    </div>
  </header>

  <main>
    <section class="block" aria-labelledby="about-title">
      <div class="bento overview">
        <div class="tile rise tilt about" style="--i:0"><h2 id="about-title">About</h2><p>{e(app["about"])}</p></div>
        <div class="tile rise tilt" style="--i:1"><p class="label">Status</p><p class="value">{e(app["status"])}</p>{primary_link(app, "tile-link")}</div>
        <div class="tile rise tilt" style="--i:2"><p class="label">Platforms</p><p class="value">{e(app["platforms"])}</p><p class="note">{e(app["kind"])}</p></div>
        <div class="tile rise tilt wide" style="--i:3"><p class="label">Built with</p>{chips(app["stack"])}</div>
      </div>
    </section>

    <section class="block" aria-labelledby="built-title">
      <h2 class="block-title" id="built-title">What I built</h2>
      <div class="bento built">{built}
      </div>
    </section>

    <section class="block screens" aria-labelledby="screens-title">
      <h2 class="block-title" id="screens-title">Screens</h2>
      <div class="gallery" tabindex="0" role="region" aria-label="{e(app["name"])} screens, scrolls sideways">{shots}
      </div>
    </section>
{tablet}{architecture(app)}{legal}
  </main>
""" + footer()


def panel(tool, file):
    screen = next(s for s in tool["screens"] if s["file"] == file)
    path = f'mac/{tool["id"]}/{file}.webp'
    width, height = screen["size"]
    return (f'<img class="panel" src="/assets/{path}?v={asset_version(path)}" alt="{e(screen["alt"])}" '
            f'width="{width}" height="{height}" decoding="async">')


def download_link(tool, cls):
    # GitHub redirects this to the newest release, so it never needs a rebuild.
    url = f'https://github.com/{tool["repo"]}/releases/latest/download/{tool["name"]}.zip'
    return f'<a class="{cls}" href="{url}">{DOWNLOAD} Download<span class="sr-only"> {e(tool["name"])}</span></a>'


def mac_tile(tool, i):
    a = tool["id"]
    return f"""
        <article class="tile wide rise tilt app-tile mac-tile" data-app="{a}" style="--i:{i}">
          <img class="tile-icon" src="{icon_src(a)}" alt="" width="512" height="512">
          <p class="kind">{e(tool["kind"])} <span class="status">Free</span></p>
          <h3><a class="tile-main" href="/{a}/">{e(tool["name"])}<span class="sr-only">: details and release notes</span></a></h3>
          <p class="tagline">{e(tool["tagline"])}</p>
          <p class="tile-links"><span class="cue" aria-hidden="true">Details {NEXT}</span>{download_link(tool, "secondary")}</p>
          {panel(tool, tool["panels"][0])}
        </article>"""


def markdown(text):
    """The little Markdown the release notes use: paragraphs, "- " lists, bold, code and links."""
    def inline(line):
        line = e(line, quote=True)
        line = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", line)
        line = re.sub(r"`(.+?)`", r"<code>\1</code>", line)
        return re.sub(r"\[(.+?)\]\((https://[^)\s]+)\)", r'<a href="\2">\1</a>', line)
    out = []
    for block in re.split(r"\n\s*\n", text.replace("\r", "").strip()):
        # Install steps have their own section on the page.
        if block.startswith("**Install**"):
            break
        if block.startswith("Needs an Apple Silicon Mac"):
            continue
        lines = block.split("\n")
        if all(line.startswith("- ") for line in lines):
            out.append("<ul>" + "".join(f"<li>{inline(line[2:])}</li>" for line in lines) + "</ul>")
        else:
            out.append(f'<p>{inline(" ".join(lines))}</p>')
    return "".join(out)


def releases(tool):
    return json.loads((CONTENT / "releases" / f'{tool["id"]}.json').read_text())


def long_date(iso):
    day = datetime.date.fromisoformat(iso)
    return f"{day:%B} {day.day}, {day.year}"


def fetch_releases():
    (CONTENT / "releases").mkdir(exist_ok=True)
    for tool in MAC:
        raw = subprocess.run(["gh", "api", f'repos/{tool["repo"]}/releases'], check=True, capture_output=True, text=True).stdout
        notes = [{"version": r["tag_name"].removeprefix("v"), "date": local_date(r["published_at"]), "notes": r["body"]}
                 for r in json.loads(raw) if not r["draft"] and not r["prerelease"]]
        path = CONTENT / "releases" / f'{tool["id"]}.json'
        path.write_text(json.dumps(notes, indent=2, ensure_ascii=False) + "\n")
        print(f'{tool["name"]}: {len(notes)} releases, latest {notes[0]["version"]}.')


def local_date(stamp):
    return datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone().date().isoformat()


def mac_page(tool):
    a, name = tool["id"], e(tool["name"])
    history = releases(tool)
    repo = f'https://github.com/{tool["repo"]}'
    built = "".join(f"""
        <div class="tile rise tilt" style="--i:{i};--span:{span}"><span class="num" aria-hidden="true">{i + 1:02d}</span><p>{e(text)}</p></div>"""
                    for i, (text, span) in enumerate(zip(tool["highlights"], built_spans(tool["highlights"]))))
    steps = [f"Download {name}, unzip it and move it to your Applications folder.",
             "Open it. macOS blocks it the first time, because the app isn't notarized by Apple.",
             "Go to <strong>System Settings → Privacy &amp; Security</strong>, scroll down and click <strong>Open Anyway</strong>."]
    install = "".join(f"<li>{step}</li>" for step in steps + tool["install"])
    keys = ""
    if tool.get("shortcuts"):
        rows = "".join(f'<tr><th scope="row">{e(k)}</th><td>{e(what)}</td></tr>' for k, what in tool["shortcuts"])
        keys = f"""
    <section class="block" aria-labelledby="keys-title">
      <h2 class="block-title" id="keys-title">Shortcuts</h2>
      <div class="tile rise"><table class="keys">{rows}</table></div>
    </section>
"""
    screens = ""
    if len(tool["screens"]) > 1:
        shots = "".join(f'\n        {panel(tool, s["file"])}' for s in tool["screens"])
        screens = f"""
    <section class="block screens" aria-labelledby="screens-title">
      <h2 class="block-title" id="screens-title">Screens</h2>
      <div class="gallery" tabindex="0" role="region" aria-label="{name} screens, scrolls sideways">{shots}
      </div>
    </section>
"""
    notes = "".join(f"""
        <article class="tile release rise" style="--i:{i}"><h3>Version {e(r["version"])}</h3><time datetime="{r["date"]}">{long_date(r["date"])}</time>{markdown(r["notes"])}</article>"""
                    for i, r in enumerate(history[:5]))
    return head(f'{tool["name"]} — Garrett Franks', f'{tool["name"]}: {tool["tagline"]}', f"/assets/icons/{a}.jpg",
                ["base.css", "themes.css", "app.css", "mac.css"], f"/{a}/", a, a, scripts=["home.js"]) + f"""<body>

  <header class="app-hero">
    <a class="back" href="/">{BACK} Garrett Franks</a>
    <div class="hero-grid">
      <div class="hero-copy">
        <img class="hero-icon" src="{icon_src(a)}" alt="" width="512" height="512">
        <h1>{name}</h1>
        <p class="hero-kind">{e(tool["kind"])} · Mac</p>
        <p class="hero-tagline">{e(tool["tagline"])}</p>
        <div class="hero-actions">{download_link(tool, "hero-store")}<a class="ghost" href="{repo}">{GITHUB_LOGO} Source</a></div>
        <p class="hero-needs">Free. Needs an Apple Silicon Mac on macOS 14 or later.</p>
      </div>
      <div class="hero-panels">{"".join(panel(tool, f) for f in tool["panels"])}</div>
    </div>
  </header>

  <main>
    <section class="block" aria-labelledby="about-title">
      <div class="bento overview">
        <div class="tile rise tilt about" style="--i:0"><h2 id="about-title">About</h2><p>{e(tool["about"])}</p></div>
        <div class="tile rise tilt" style="--i:1"><p class="label">Latest</p><p class="value">Version {e(history[0]["version"])}</p><a class="tile-link" href="#news">What's new {NEXT}</a></div>
        <div class="tile rise tilt" style="--i:2"><p class="label">License</p><p class="value">Free and open source</p><a class="tile-link" href="{repo}/blob/main/LICENSE">MIT license {ARROW}</a></div>
        <div class="tile rise tilt wide" style="--i:3"><p class="label">Built with</p>{chips(tool["stack"])}</div>
      </div>
    </section>

    <section class="block" aria-labelledby="install-title">
      <h2 class="block-title" id="install-title">Install</h2>
      <div class="tile rise"><ol class="steps">{install}</ol></div>
      <p class="mac-note">{e(tool["note"])}</p>
    </section>
{keys}{screens}
    <section class="block" aria-labelledby="built-title">
      <h2 class="block-title" id="built-title">What I built</h2>
      <div class="bento built">{built}
      </div>
    </section>

    <section class="block" id="news" aria-labelledby="news-title">
      <h2 class="block-title" id="news-title">What's new</h2>
      <div class="releases">{notes}
      </div>
      <a class="all-releases" href="{repo}/releases">All releases on GitHub {ARROW}</a>
    </section>
  </main>
""" + footer()


def legal_page(app, slug, title):
    a = app["id"]
    body = (CONTENT / a / f"{slug}.html").read_text().rstrip("\n")
    body = "\n".join(("      " + line) if line else "" for line in body.split("\n"))
    return head(f'{app["name"]} — {title}', f'{title} for {app["name"]}.', f"/assets/icons/{a}.jpg",
                ["legal.css", "themes.css"], f"/{a}/{slug}/", a, a) + \
        "<body>\n" + app_hero(app, title) + pillbar(app, slug) + f"""
  <main>
    <section class="card" id="{slug}">
      <h2>{title}</h2>
{body}
    </section>
  </main>
""" + footer()


def not_found():
    return head("Page not found — Garrett Franks", "Page not found.", "/assets/favicon.svg", ["base.css", "home.css"],
                "/404.html", "home") + """<body class="home">

  <div class="tint" aria-hidden="true"></div>
  <div class="aurora" aria-hidden="true"><span></span><span></span><span></span><span></span></div>

  <header class="intro">
    <p class="eyebrow">404</p>
    <h1>Not here</h1>
    <p class="lead">That page doesn't exist. Every app, with its privacy policy, terms and support, is on the home page.</p>
    <div class="ctas"><a class="cta primary" href="/">Back to Garrett Franks</a></div>
  </header>
""" + footer()


def redirect(target, name):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{e(name)} — Garrett Franks</title>
<meta name="robots" content="noindex">
<link rel="canonical" href="{SITE_URL}{target}">
<meta http-equiv="refresh" content="0; url={target}">
</head>
<body>
  <p><a href="{target}">{e(name)}</a></p>
</body>
</html>
"""


def og_home():
    icons = "".join(f'<img src="{ROOT}/assets/icons/{a["id"]}.jpg">' for a in APPS)
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
  html, body {{ margin: 0; width: 1200px; height: 630px; overflow: hidden; }}
  body {{ background: #0D0C10; color: #F4EFE6; font-family: -apple-system, "SF Pro Display", sans-serif; position: relative; }}
  .b {{ position: absolute; border-radius: 50%; filter: blur(90px); opacity: .5; }}
  .b1 {{ background: #C97952; width: 620px; height: 620px; left: -200px; top: -320px; }}
  .b2 {{ background: #C2304A; width: 640px; height: 640px; right: -220px; top: -340px; }}
  .b3 {{ background: #1E4596; width: 520px; height: 520px; right: 120px; bottom: -420px; opacity: .45; }}
  .wrap {{ position: absolute; inset: 0; padding: 84px 88px; display: flex; flex-direction: column; }}
  .eyebrow {{ font-size: 22px; font-weight: 650; letter-spacing: .14em; text-transform: uppercase; color: #A8A095; }}
  h1 {{ font-size: 132px; font-weight: 700; letter-spacing: -.055em; line-height: .92; margin: 22px 0 0; }}
  .lead {{ font-size: 34px; font-weight: 500; letter-spacing: -.015em; line-height: 1.3; color: #CFC7BA; margin-top: 26px; max-width: 900px; }}
  .row {{ margin-top: auto; display: flex; align-items: center; gap: 20px; }}
  .row img {{ width: 92px; height: 92px; border-radius: 21px; box-shadow: 0 14px 34px rgba(0,0,0,.5); }}
  .url {{ margin-left: auto; font-size: 26px; font-weight: 600; color: #A8A095; }}
</style></head><body>
  <div class="b b1"></div><div class="b b2"></div><div class="b b3"></div>
  <div class="wrap">
    <div class="eyebrow">{e(ROLE)}</div>
    <h1>Garrett Franks</h1>
    <div class="lead">I lead mobile teams and build apps end to end.</div>
    <div class="row">{icons}<span class="url">gfranks.github.io</span></div>
  </div>
</body></html>"""


OG_CARDS = {
    "arkive": ("linear-gradient(135deg, #7A4E2C 0%, #3B2116 52%, #1A0F0A 100%)", "#FBF4EA"),
    "fieldfrog": ("linear-gradient(135deg, #5BBE8A 0%, #2F7D4F 48%, #1C191B 100%)", "#F7F2E8"),
    "tyde": ("linear-gradient(135deg, #FF6B7A 0%, #8E2F52 48%, #14121F 100%)", "#FBEEF0"),
    "whispercourt": ("linear-gradient(135deg, #5A4129 0%, #2C2017 50%, #120E0B 100%)", "#EFE3C8"),
    "glimmerfen": ("linear-gradient(135deg, #7B4FD0 0%, #2B1B5E 48%, #0D0A1C 100%)", "#FFE7B0"),
    "doorpost": ("linear-gradient(135deg, #4F7DEB 0%, #2457D6 45%, #16233F 100%)", "#F4F7FF"),
    "candidly": ("linear-gradient(135deg, #22C3FF 0%, #3348F5 48%, #1A1050 100%)", "#EEF2FF"),
    "thump": ("linear-gradient(135deg, #FF9A3A 0%, #C4244F 48%, #2A1033 100%)", "#FFF1EC"),
    "windowhop": ("linear-gradient(135deg, #22C7E8 0%, #5A33D6 48%, #160D4A 100%)", "#F1EEFF"),
    "burrow": ("linear-gradient(135deg, #FF8A5C 0%, #A02C80 48%, #1B1B52 100%)", "#FDEFF6"),
}


def og_app(app):
    background, ink = OG_CARDS[app["id"]]
    icon = f'{ROOT}/assets/icons/{app["id"]}.jpg'
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
  html, body {{ margin: 0; width: 1200px; height: 630px; overflow: hidden; }}
  body {{ background: {background}; color: {ink}; font-family: -apple-system, "SF Pro Display", sans-serif; position: relative; }}
  body::after {{ content: ""; position: absolute; inset: 0; background: radial-gradient(110% 90% at 0% 0%, rgba(255,255,255,.18), transparent 55%); }}
  .wrap {{ position: absolute; inset: 0; z-index: 1; display: grid; grid-template-columns: 330px 1fr; gap: 64px; align-items: center; padding: 0 88px; }}
  .icon {{ position: relative; width: 330px; height: 330px; }}
  .icon img {{ position: absolute; inset: 0; width: 100%; height: 100%; border-radius: 74px; }}
  .icon .glow {{ filter: blur(40px) saturate(1.6); opacity: .75; transform: scale(1.08) translateY(14px); }}
  .icon .main {{ box-shadow: 0 24px 60px rgba(0,0,0,.45); }}
  .kind {{ font-size: 22px; font-weight: 700; letter-spacing: .14em; text-transform: uppercase; opacity: .8; }}
  h1 {{ font-size: 96px; font-weight: 700; letter-spacing: -.045em; line-height: .95; margin: 14px 0 22px; }}
  p {{ font-size: 34px; font-weight: 600; letter-spacing: -.015em; line-height: 1.25; margin: 0; }}
  .by {{ position: absolute; left: 88px; right: 88px; bottom: 44px; z-index: 1; font-size: 22px; font-weight: 600; opacity: .75; display: flex; justify-content: space-between; }}
</style></head><body>
  <div class="wrap">
    <div class="icon"><img class="glow" src="{icon}"><img class="main" src="{icon}"></div>
    <div><div class="kind">{e(app["kind"])}</div><h1>{e(app["name"])}</h1><p>{e(app["tagline"])}</p></div>
  </div>
  <div class="by"><span>Garrett Franks</span><span>gfranks.github.io/{app["id"]}</span></div>
</body></html>"""


def render_icons(tmp):
    """favicon.ico (16/32/48, rounded, transparent) and a full-bleed 180 px apple-touch-icon from assets/favicon.svg."""
    from PIL import Image
    svg = (ROOT / "assets" / "favicon.svg").read_text()
    for name, art in (("round", svg), ("square", svg.replace(' rx="15"', ""))):
        page = pathlib.Path(tmp) / f"icon-{name}.html"
        sized = art.replace("<svg ", '<svg width="512" height="512" ')
        page.write_text('<html><body style="margin:0;background:transparent">'
                        f'<div style="width:512px;height:512px">{sized}</div></body></html>')
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--default-background-color=00000000",
                        "--force-device-scale-factor=1", "--window-size=512,512",
                        f"--screenshot={pathlib.Path(tmp) / f'icon-{name}.png'}", page.as_uri()], check=True, capture_output=True)
    round_png = Image.open(pathlib.Path(tmp) / "icon-round.png").convert("RGBA")
    round_png.save(ROOT / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
    square = Image.open(pathlib.Path(tmp) / "icon-square.png").convert("RGB")
    square.resize((180, 180), Image.LANCZOS).save(ROOT / "assets" / "apple-touch-icon.png", optimize=True)


def render_og():
    out = ROOT / "assets" / "og"
    out.mkdir(parents=True, exist_ok=True)
    jobs = [("home", og_home())] + [(app["id"], og_app(app)) for app in APPS + MAC]
    with tempfile.TemporaryDirectory() as tmp:
        render_icons(tmp)
        for name, page in jobs:
            src = pathlib.Path(tmp) / f"{name}.html"
            src.write_text(page)
            png = pathlib.Path(tmp) / f"{name}.png"
            subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
                            "--force-device-scale-factor=1", "--window-size=1200,630",
                            f"--screenshot={png}", src.as_uri()],
                           check=True, capture_output=True)
            subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "86", str(png),
                            "--out", str(out / f"{name}.jpg")], check=True, capture_output=True)
    print(f"Rendered {len(jobs)} share images.")


MAILTO = re.compile(r'href="mailto:' + re.escape(CONTACT) + r'"(>' + re.escape(CONTACT) + r'</a>)?')
ENCODED = base64.b64encode(CONTACT[::-1].encode()).decode()
FALLBACK = CONTACT.replace("@", " (at) ").replace(".", " (dot) ")
UNHIDE = ('<script>for(const a of document.querySelectorAll("a[data-e]")){const m=atob(a.dataset.e).split("").reverse().join("");'
          'a.href="mailto:"+m;if(a.hasAttribute("data-show"))a.textContent=m}</script>')


def hide_email(text):
    # Scrapers read raw HTML; the address only exists once the inline script rebuilds the link.
    text = MAILTO.sub(lambda m: f'href="#" data-e="{ENCODED}"' + (f' data-show>{FALLBACK}</a>' if m.group(1) else ""), text)
    assert CONTACT not in text, "contact address left in plain text"
    if "data-e=" not in text:
        return text
    return text.replace("</body>", UNHIDE + "\n</body>")


def write(path, text):
    text = hide_email(text)
    path = ROOT / path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def main():
    if "--releases" in sys.argv:
        fetch_releases()
    if "--og" in sys.argv:
        render_og()
    write("index.html", home())
    write("404.html", not_found())
    for old, app_id in REDIRECTS.items():
        app = next(a for a in APPS if a["id"] == app_id)
        write(f"{old}/index.html", redirect(f"/{app_id}/", app["name"]))
    for app in APPS:
        write(f'{app["id"]}/index.html', app_page(app))
        if app["legal"]:
            for slug, title in PAGES:
                write(f'{app["id"]}/{slug}/index.html', legal_page(app, slug, title))
    for tool in MAC:
        write(f'{tool["id"]}/index.html', mac_page(tool))
    print(f"Built home, 404, {len(APPS)} apps and {len(MAC)} Mac utilities.")


if __name__ == "__main__":
    main()
