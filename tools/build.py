#!/usr/bin/env python3
"""Build the articles section of sukiyang.com.

Reads   content/articles.json          (one entry per essay)
        content/articles/<slug>.html   (the essay body, as an HTML fragment)
Writes  articles/index.html            (a block per topic: newest titles, the rest behind "more")
        articles/<slug>/index.html     (one reading page per essay)

Usage:  python3 tools/build.py [--out DIR]
Only essays whose "status" is "live" are published. An essay with no body
file is listed on the index with a link to its Medium address.

View counts: "views" in content/articles.json holds the GoatCounter site code
and "min_shown". With a code set, each reading page counts its visits and
shows the number beside the date once it reaches min_shown; below that the
page shows nothing. With no code, pages carry no counter at all.
"""
import argparse
import datetime
import hashlib
import html
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://sukiyang.com"
SHOWN = 5  # titles shown per topic before the "more" link

HEAD = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>{title}</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="{description}">
  <link rel="canonical" href="{canonical}">
  <meta property="og:title" content="{og_title}">
  <meta property="og:description" content="{description}">
  <meta property="og:type" content="{og_type}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:image" content="{site}/og.jpg">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="preload" href="/assets/fonts/newsreader-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="stylesheet" href="/assets/site.css?v={css_v}">
</head>
<body>
<div class="wrap" id="top">

  <header class="top">
    <a class="brand serif" href="/">Suki Yang</a>
    <nav aria-label="Site">
      <a href="/articles/"{articles_current}>Articles</a>
      <a href="/#about">About</a>
      <a href="/#elsewhere">Elsewhere</a>
      <a href="/#contact">Contact</a>
      <a class="lang" href="/cn/" lang="zh-CN" hreflang="zh-CN">中文</a>
    </nav>
  </header>
"""

FOOT = """
  <footer class="foot">
    <span>© {year} Suki Yang</span>
    <span>New York</span>
  </footer>

</div>
{scripts}</body>
</html>
"""


def asset_version(name):
    # An asset's address changes whenever its content does, so a browser
    # never pairs a new page with an old cached copy.
    with open(os.path.join(ROOT, "assets", name), "rb") as f:
        return hashlib.sha1(f.read()).hexdigest()[:8]


CSS_V = asset_version("site.css")


def view_counter(data, path):
    """The view-count markup for one reading page: (span for the date line, scripts).

    Both are empty unless content/articles.json names a GoatCounter site.
    count.js records the visit; views.js reads the page's total and shows it
    only when it has reached min_shown.
    """
    views = data.get("views") or {}
    code = (views.get("goatcounter") or "").strip()
    if not code:
        return "", ""
    base = f"https://{code}.goatcounter.com"
    span = '<span id="views" hidden></span>'
    # The path is fixed here so a visit is always recorded under the page's own
    # address, whatever is tacked on after it (?v=3, ?utm_source=...).
    settings = esc(json.dumps({"path": path}))
    scripts = (
        f'<script data-goatcounter="{esc(base)}/count" data-goatcounter-settings="{settings}"'
        f' async src="/assets/count.js?v={asset_version("count.js")}"></script>\n'
        f'<script defer src="/assets/views.js?v={asset_version("views.js")}" data-counter="{esc(base)}/counter/"'
        f' data-path="{esc(path)}" data-min="{int(views.get("min_shown", 50))}"></script>\n'
    )
    return span, scripts


def esc(s):
    return html.escape(s, quote=True)


def long_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def load():
    with open(os.path.join(ROOT, "content", "articles.json"), encoding="utf-8") as f:
        data = json.load(f)
    # Only essays marked "live" go on the site; "hold" and "later" stay in the
    # list as a record but are not published.
    data["articles"] = [a for a in data["articles"] if a.get("status", "live") == "live"]
    for a in data["articles"]:
        path = os.path.join(ROOT, "content", "articles", a["slug"] + ".html")
        a["body"] = open(path, encoding="utf-8").read() if os.path.exists(path) else None
        a["href"] = f"/articles/{a['slug']}/" if a["body"] else a.get("medium", "#")
    return data


def sort_key(a):
    # Newest first: by date when known, then by chapter number.
    return (a.get("date") or "", a.get("chapter") or 0)


def build_index(data, out):
    arts = data["articles"]
    parts = [HEAD.format(
        title="Articles | Suki Yang",
        og_title="Articles by Suki Yang",
        og_type="website",
        description=esc(data["index_description"]),
        canonical=f"{SITE}/articles/",
        site=SITE,
        css_v=CSS_V,
        articles_current=' aria-current="page"',
    )]
    parts.append('\n  <main>\n    <section class="page-head">\n')
    parts.append('      <h1 class="serif">Articles</h1>\n')
    parts.append(f'      <p class="lead">{esc(data["index_intro"])}</p>\n')
    used = [t for t in data["topics"] if any(a["topic"] == t["id"] for a in arts)]
    parts.append('    </section>\n')
    by_slug = {a["slug"]: a for a in arts}
    picks = [(by_slug[p["slug"]], p["intro"]) for p in data.get("start_here", []) if p["slug"] in by_slug]
    if picks:
        parts.append('\n    <section class="start" aria-labelledby="start-here">\n')
        parts.append('      <h2 class="serif" id="start-here">Start here</h2>\n      <div class="start-grid">\n')
        for a, intro in picks:
            parts.append(f'        <a class="start-item" href="{esc(a["href"])}"><span class="t">{esc(a["title"])}</span><span class="d">{esc(intro)}</span></a>\n')
        parts.append('      </div>\n    </section>\n')
    parts.append('\n    <div class="topic-grid">\n')
    for t in used:
        group = sorted((a for a in arts if a["topic"] == t["id"]), key=sort_key, reverse=True)
        first, rest = group[:SHOWN], group[SHOWN:]
        parts.append(f'      <section class="topic" id="{t["id"]}">\n')
        parts.append(f'        <h2 class="serif">{esc(t["name"])}</h2>\n')
        parts.append('        <ul class="titles">\n')
        for a in first:
            parts.append(f'          <li><a href="{esc(a["href"])}">{esc(a["title"])}</a></li>\n')
        parts.append('        </ul>\n')
        if rest:
            parts.append(f'        <details class="more">\n          <summary>{len(rest)} more</summary>\n')
            parts.append('          <ul class="titles">\n')
            for a in rest:
                parts.append(f'            <li><a href="{esc(a["href"])}">{esc(a["title"])}</a></li>\n')
            parts.append('          </ul>\n        </details>\n')
        parts.append('      </section>\n')
    parts.append('    </div>\n')
    parts.append('  </main>\n')
    parts.append(FOOT.format(year=datetime.date.today().year, scripts=""))
    os.makedirs(os.path.join(out, "articles"), exist_ok=True)
    with open(os.path.join(out, "articles", "index.html"), "w", encoding="utf-8") as f:
        f.write("".join(parts))


def build_articles(data, out):
    moved = sorted((a for a in data["articles"] if a["body"]), key=sort_key)
    topics = {t["id"]: t["name"] for t in data["topics"]}
    for i, a in enumerate(moved):
        prev_a = moved[i - 1] if i > 0 else None
        next_a = moved[i + 1] if i + 1 < len(moved) else None
        meta = []
        if a.get("chapter"):
            meta.append(f"Chapter {a['chapter']}")
        if a.get("date"):
            meta.append(long_date(a["date"]))
        parts = [HEAD.format(
            title=f"{esc(a['title'])} | Suki Yang",
            og_title=esc(a["title"]),
            og_type="article",
            description=esc(a.get("description") or f"{a['title']}, an essay by Suki Yang."),
            canonical=f"{SITE}/articles/{a['slug']}/",
            site=SITE,
        css_v=CSS_V,
            articles_current="",
        )]
        parts.append('\n  <main>\n    <article class="post">\n')
        parts.append(f'      <a class="back" href="/articles/#{a["topic"]}">Articles, {esc(topics[a["topic"]])}</a>\n')
        parts.append(f'      <h1 class="serif">{esc(a["title"])}</h1>\n')
        views_span, scripts = view_counter(data, f"/articles/{a['slug']}/")
        if meta or views_span:
            parts.append(f'      <p class="post-meta">{" · ".join(meta)}{views_span}</p>\n')
        parts.append('      <div class="prose">\n')
        parts.append(a["body"].strip() + "\n")
        parts.append('      </div>\n')
        parts.append('      <nav class="post-nav" aria-label="More articles">\n')
        if prev_a:
            parts.append(f'        <a class="prev" href="/articles/{prev_a["slug"]}/"><span>Previous</span>{esc(prev_a["title"])}</a>\n')
        if next_a:
            parts.append(f'        <a class="next" href="/articles/{next_a["slug"]}/"><span>Next</span>{esc(next_a["title"])}</a>\n')
        parts.append('        <a class="all" href="/articles/"><span>Everything</span>All articles</a>\n')
        parts.append('      </nav>\n    </article>\n  </main>\n')
        parts.append(FOOT.format(year=datetime.date.today().year, scripts=scripts))
        d = os.path.join(out, "articles", a["slug"])
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write("".join(parts))
    return len(moved)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=ROOT)
    args = ap.parse_args()
    data = load()
    build_index(data, args.out)
    n = build_articles(data, args.out)
    print(f"index: {len(data['articles'])} essays listed, {n} reading pages written")


if __name__ == "__main__":
    main()
