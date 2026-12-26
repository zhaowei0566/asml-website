#!/usr/bin/env python3
"""Builds the ASML lab website.

Reads the lists in content/*.yml, fills the page layouts in templates/,
and writes the finished site to _site/.

    pip install -r requirements.txt
    python build.py            # build once
    python build.py --serve    # build and preview at http://localhost:8000
"""
import datetime
import functools
import http.server
import math
import re
import shutil
import sys
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader
from markupsafe import Markup, escape

ROOT = Path(__file__).resolve().parent
CONTENT, TEMPLATES, STATIC, OUT = (ROOT / d for d in ("content", "templates", "static", "_site"))
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
GROUPS = [("phd", "PhD students"), ("ms", "MS students"),
          ("researcher", "Researchers"), ("undergrad", "Undergraduate researchers")]
PAGES = [("index", "Home"), ("research", "Research"), ("people", "People"),
         ("publications", "Publications"), ("news", "News"), ("teaching", "Teaching"),
         ("facilities", "Facilities"), ("positions", "Join us")]
warnings = []


def load(name):
    path = CONTENT / f"{name}.yml"
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as err:
        sys.exit(f"\nThere is a formatting problem in content/{name}.yml:\n{err}\n"
                 "Tip: keep text inside \"double quotes\" and check the indentation.")


def need(item, fields, where):
    for field in fields:
        if not item.get(field):
            sys.exit(f"\ncontent/{where}: an entry is missing \"{field}\":\n  {item}")


# ---------- text helpers ----------

def inline(text):
    """Escape text, then allow [label](url) links and **bold**."""
    out = str(escape(text or ""))
    out = re.sub(r"\[([^\]]+)\]\((https?://[^\s)]+)\)", r'<a href="\2">\1</a>', out)
    out = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", out)
    return Markup(out)


def blocks(text):
    """Paragraphs separated by blank lines; lines starting with '- ' make a list."""
    html = []
    for chunk in re.split(r"\n\s*\n", (text or "").strip()):
        lines = [ln.strip() for ln in chunk.splitlines() if ln.strip()]
        if lines and all(ln.startswith("- ") for ln in lines):
            html.append("<ul>" + "".join(f"<li>{inline(ln[2:])}</li>" for ln in lines) + "</ul>")
        elif lines:
            html.append(f"<p>{inline(' '.join(lines))}</p>")
    return Markup("\n".join(html))


def month(value):
    """'2026-11' -> 'Nov 2026'."""
    m = re.fullmatch(r"(\d{4})-(\d{1,2})", str(value or "").strip())
    if not m or not 1 <= int(m.group(2)) <= 12:
        sys.exit(f'\nDates must look like "2026-11" (year-month). Found: {value!r}')
    return f"{MONTHS[int(m.group(2)) - 1]} {m.group(1)}"


def sort_key(value):
    y, m = str(value).split("-")
    return int(y) * 12 + int(m)


def initials(name):
    parts = [p for p in re.split(r"\s+", name) if p]
    return (parts[0][0] + parts[-1][0]).upper() if len(parts) > 1 else name[:2].upper()


def image(folder, filename):
    """Return the site path of an image, or '' (with a warning) if it is missing."""
    if not filename:
        return ""
    rel = Path("img") / folder / filename
    if not (STATIC / rel).is_file():
        warnings.append(f"image not found, skipped: static/{rel}")
        return ""
    return rel.as_posix()


def highlight(authors, names):
    out = str(escape(authors))
    for name in sorted(names, key=len, reverse=True):
        token = str(escape(name))
        out = re.sub(rf"(?<![\w>]){re.escape(token)}(?![\w<])", f"<strong>{token}</strong>", out, count=1)
        if "<strong>" in out:
            break
    return Markup(out)


# ---------- content ----------

def prepare():
    site = load("site")
    site["pi"]["photo_path"] = image("people", site["pi"].get("photo"))
    site["pi"]["initials"] = initials(site["pi"]["name"])

    news = load("news") or []
    for n in news:
        need(n, ["date", "text"], "news.yml")
        n["label"], n["key"], n["year"] = month(n["date"]), sort_key(n["date"]), str(n["date"])[:4]
        n["photo_path"] = image("news", n.get("photo"))
    news.sort(key=lambda n: -n["key"])
    news_years = group_by(news, "year")

    people = load("people") or []
    for p in people:
        need(p, ["name", "group", "role", "start"], "people.yml")
        if p["group"] not in dict(GROUPS):
            sys.exit(f"\ncontent/people.yml: {p['name']} has group \"{p['group']}\". "
                     f"Use one of: {', '.join(dict(GROUPS))}.")
        p["initials"] = initials(p["name"])
        p["photo_path"] = image("people", p.get("photo"))
        p["since"] = month(p["start"])
        p["years"] = f"{str(p['start'])[:4]}-{str(p['end'])[:4]}" if p.get("end") else ""
    current = [(label, [p for p in people if p["group"] == g and not p.get("end")]) for g, label in GROUPS]
    current = [(label, members) for label, members in current if members]
    alumni = sorted((p for p in people if p.get("end")), key=lambda p: -sort_key(p["end"]))

    pubs = load("publications")
    sections = []
    for key, label, prefix in [("journal_papers", "Journal papers", "J"),
                               ("conference_papers", "Conference papers", "C"),
                               ("book_chapters", "Book chapters", "B")]:
        items = pubs.get(key) or []
        for i, item in enumerate(items):
            need(item, ["authors", "title", "venue", "year"], "publications.yml")
            item["tag"] = f"{prefix}{len(items) - i}"
            item["authors_html"] = highlight(item["authors"], site.get("highlight_authors", []))
            item["link"] = f"https://doi.org/{item['doi']}" if item.get("doi") else item.get("url", "")
        sections.append({"id": key.replace("_", "-"), "label": label, "count": len(items),
                         "years": group_by(items, "year")})

    positions = load("positions") or []
    research = load("research") or []
    for area in research:
        for project in area.get("projects", []):
            project["photo_path"] = image("research", project.get("photo"))

    teaching = load("teaching") or []
    return dict(
        site=site, news=news, news_years=news_years, current=current, alumni=alumni,
        member_count=sum(len(m) for _, m in current), sections=sections,
        positions=positions, open_positions=[p for p in positions if p.get("open")],
        research=research, facilities=load("facilities") or [],
        courses=[(label, [c for c in teaching if c.get("level") == lvl])
                 for lvl, label in [("undergraduate", "Undergraduate"), ("graduate", "Graduate")]],
        recent_journal=(pubs.get("journal_papers") or [])[:4],
        year=datetime.date.today().year, tow_svg=tow_figure(),
    )


def group_by(items, field):
    groups = []
    for item in items:
        value = str(item[field])
        if not groups or groups[-1][0] != value:
            groups.append((value, []))
        groups[-1][1].append(item)
    return groups


def tow_figure(t0=0.0, t1=45.0, w=520, h=300, tow=13.5, coverage="overlaps"):
    """A tow-steered ply <T0|T1> drawn tow by tow. Each tow is a band of constant
    width laid along the reference path (fiber angle varies linearly from T0 at the
    plate center to T1 at the edges). Courses are shifted copies of one another, so
    neighbouring tows cannot stay flush everywhere:
      coverage="gaps"     tows touch at the plate edges and leave gaps at the center
      coverage="overlaps" tows touch at the center and overlap toward the edges
    "tow" is the tow width in drawing units (the plate is w x h)."""
    half, pad, steps = w / 2, 30, 120
    xs = [-pad + i * (w + 2 * pad) / steps for i in range(steps + 1)]
    angle = lambda x: math.radians(t0 + (t1 - t0) * min(abs(x - half) / half, 1.0))
    ys, y = [], 0.0
    for i, x in enumerate(xs):
        if i:
            y += math.tan(angle((xs[i - 1] + x) / 2)) * (x - xs[i - 1])
        ys.append(y)
    mid = (ys[0] + ys[-1]) / 2
    widest = max(math.cos(math.radians(t0)), math.cos(math.radians(t1)))
    narrowest = min(math.cos(math.radians(t0)), math.cos(math.radians(t1)))
    shift = tow / (narrowest if coverage == "gaps" else widest)
    count = int((h + (ys[-1] - ys[0])) / shift) + 2
    bands = []
    for k in range(count):
        off = (k - (count - 1) / 2) * shift
        top, bottom = [], []
        for x, yy in zip(xs, ys):
            th = angle(x)
            cx, cy = x, h / 2 - (yy - mid) + off          # SVG y points down
            nx, ny = math.sin(th) * tow / 2, math.cos(th) * tow / 2
            top.append(f"{cx - nx:.1f},{cy - ny:.1f}")
            bottom.append(f"{cx + nx:.1f},{cy + ny:.1f}")
        cls = ' class="ref"' if k == count // 2 else ""
        bands.append(f'<polygon{cls} points="{" ".join(top + bottom[::-1])}"/>')
    return Markup(
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="Tow-steered composite ply drawn tow by tow">'
        f'<defs><clipPath id="plate"><rect x="1" y="1" width="{w - 2}" height="{h - 2}"/></clipPath></defs>'
        f'<g clip-path="url(#plate)" class="tows">{"".join(bands)}</g>'
        f'<rect class="edge" x="1" y="1" width="{w - 2}" height="{h - 2}"/></svg>')


# ---------- build ----------

def build():
    data = prepare()
    env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=True,
                      trim_blocks=True, lstrip_blocks=True)
    env.filters.update(inline=inline, blocks=blocks)
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(STATIC, OUT, ignore=shutil.ignore_patterns("README*", ".gitkeep"))
    nav = [(f"{slug}.html", label, slug) for slug, label in PAGES]
    for slug, label in PAGES:
        html = env.get_template(f"{slug}.html").render(page=slug, page_label=label, nav=nav, **data)
        (OUT / f"{slug}.html").write_text(html, encoding="utf-8")
    (OUT / ".nojekyll").write_text("")
    for w in dict.fromkeys(warnings):
        print("Note:", w)
    print(f"Built {len(PAGES)} pages in {OUT.name}/ : {len(data['news'])} news items, "
          f"{data['member_count']} current members, {len(data['alumni'])} alumni, "
          f"{sum(s['count'] for s in data['sections'])} publications.")


if __name__ == "__main__":
    build()
    if "--serve" in sys.argv:
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(OUT))
        print("Preview at http://localhost:8000  (Ctrl+C to stop)")
        http.server.ThreadingHTTPServer(("localhost", 8000), handler).serve_forever()
