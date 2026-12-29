"""Refresh news discovery surfaces during the production build."""
import re
from html import escape as escape_html
import sys
from datetime import date, datetime, time
from email.utils import format_datetime
from zoneinfo import ZoneInfo
from xml.etree import ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from build_site import (
    SITE, NEWS_BEATS, CATEGORIES,
    build_category_pages, build_news_index, build_news_sitemap, scan_articles,
    update_homepage,
)

repo = str(ROOT)
articles = scan_articles(repo)
archive = Path(build_news_index(repo, articles))
list(build_category_pages(repo, articles))
update_homepage(repo, articles)
build_news_sitemap(repo, articles)
news_sitemap_urls = {
    entry.findtext("{*}loc") for entry in ET.parse(ROOT / "news-sitemap.xml").getroot()
}

sitemap = ROOT / "sitemap.xml"
xml = sitemap.read_text(encoding="utf-8")
listed = set(re.findall(r"<loc>([^<]+)</loc>", xml))
entries = []
for slug in NEWS_BEATS:
    url = f"{SITE}/news/{slug}/"
    if url not in listed:
        entries.append(f"  <url><loc>{url}</loc></url>\n")
        listed.add(url)
modified_dates = {}
feed_discovery = '  <link rel="alternate" type="application/rss+xml" title="The Pittsburgh Wire News" href="/news-rss.xml" />\n'
feed_limit = 60
feed_items = []
for article in articles:
    page = ROOT / "news" / article["slug"] / "index.html"
    html = page.read_text(encoding="utf-8")
    if html.count('<article class="article-body">') > 1:
        raise SystemExit(f"Duplicate article body in {page.relative_to(ROOT)}")
    canonical = re.search(r'<link\s+rel="canonical"\s+href="([^"]+)"', html)
    if canonical and 'name="robots" content="noindex' not in html:
        updated = html
        head = html.split("</head>", 1)[0]
        if 'property="og:title"' in head and 'property="og:url"' not in head:
            social_url = escape_html(canonical.group(1))
            updated = updated.replace("</head>", f'  <meta property="og:url" content="{social_url}" />\n</head>', 1)
        if 'property="og:title"' in head and 'property="og:image"' not in head:
            share_image = (
                f'  <meta property="og:image" content="{SITE}/images/news-share.png" />\n'
                '  <meta property="og:image:width" content="1200" />\n'
                '  <meta property="og:image:height" content="630" />\n'
                '  <meta property="og:image:alt" content="The Pittsburgh Wire masthead" />\n'
            )
            updated = updated.replace("</head>", share_image + "</head>", 1)
        if 'href="/news-rss.xml"' not in head:
            updated = updated.replace("</head>", feed_discovery + "</head>", 1)
        subscribe = '<li><a href="/news-rss.xml">Subscribe via RSS</a></li>'
        if subscribe not in html:
            updated = re.sub(
                r'<li><a href="/news/?">All Stories</a></li>',
                lambda match: match.group() + "\n            " + subscribe,
                updated,
                count=1,
            )
        beat_links = [
            f'<li><a href="/news/{slug}/">{escape(label)}</a></li>'
            for slug, (label, _, _, pattern) in NEWS_BEATS.items()
            if pattern.search(article["slug"]) and f'href="/news/{slug}/"' not in updated
        ]
        if beat_links:
            updated = updated.replace(
                subscribe, subscribe + "\n            " + "\n            ".join(beat_links), 1
            )
        if updated != html:
            page.write_text(updated, encoding="utf-8")
        if len(feed_items) < feed_limit or canonical.group(1) in news_sitemap_urls:
            feed_items.append((canonical.group(1), article))
        url = escape(canonical.group(1))
        modified = re.search(r'"dateModified"\s*:\s*"(\d{4}-\d{2}-\d{2})', html)
        lastmod = max(article["date"], modified.group(1)) if modified else article["date"]
        modified_dates[url] = lastmod
        if url not in listed:
            entries.append(f"  <url><loc>{url}</loc><lastmod>{lastmod}</lastmod></url>\n")
            listed.add(url)
# A new card changes the listing. An edit deep in the linked story may
# leave the listing untouched, so use the publication dates of linked stories.
publication_dates = {"/news/" + article["slug"]: article["date"] for article in articles}
for route in ["/", "/news/"] + [f"/news/{slug}/" for slug in (*CATEGORIES.values(), *NEWS_BEATS)]:
    page = ROOT / route.strip("/") / "index.html"
    links = re.findall(r'<a\s[^>]*href="(/news/[^"/?#]+)"', page.read_text(encoding="utf-8"))
    latest = max((publication_dates[link] for link in links if link in publication_dates), default=None)
    if latest:
        modified_dates[SITE + route] = latest

# These archive pages received new descriptions and links after the original publication days.
for route in ("/news/business/", "/news/real-estate/", "/news/neighborhoods/"):
    url = SITE + route
    modified_dates[url] = max(modified_dates.get(url, ""), "2026-12-29")

# Neighborhood guide edits carry their own reviewed date in page metadata.
for page in (ROOT / "neighborhoods").glob("*/index.html"):
    html = page.read_text(encoding="utf-8")
    canonical = re.search(r'<link\s+rel="canonical"\s+href="([^"]+)"', html)
    modified = re.search(r'<meta name="date-modified" content="(\d{4}-\d{2}-\d{2})"', html)
    if canonical and modified:
        url = escape(canonical.group(1))
        if url in listed:
            modified_dates[url] = max(modified_dates.get(url, ""), modified.group(1))


# Keep guide publication dates in the article and report revisions in the sitemap.
for page in (ROOT / "guides").glob("*/index.html"):
    html = page.read_text(encoding="utf-8")
    canonical = re.search(r'<link rel="canonical" href="([^"]+)"', html)
    modified = re.search(r'"dateModified"\s*:\s*"(\d{4}-\d{2}-\d{2})"', html)
    if canonical and modified and canonical.group(1) in listed:
        url = canonical.group(1)
        modified_dates[url] = max(modified_dates.get(url, ""), modified.group(1))

def refresh_lastmod(match):
    entry = match.group()
    location = re.search(r"<loc>([^<]+)</loc>", entry)
    if not location or location.group(1) not in modified_dates:
        return entry
    previous = re.search(r"<lastmod>([^<]+)</lastmod>", entry)
    updated = modified_dates[location.group(1)]
    if previous:
        return entry if previous.group(1) >= updated else entry.replace(previous.group(), f"<lastmod>{updated}</lastmod>", 1)
    return entry.replace("</loc>", f"</loc><lastmod>{updated}</lastmod>", 1)


xml = xml.replace("</urlset>", "".join(entries) + "</urlset>", 1)
xml = re.sub(r"<url>.*?</url>", refresh_lastmod, xml, flags=re.S)
sitemap.write_text(xml, encoding="utf-8")

rss = ET.Element("rss", version="2.0")
channel = ET.SubElement(rss, "channel")
site = "https://www.thepittsburghwire.com"
ET.SubElement(channel, "title").text = "The Pittsburgh Wire"
ET.SubElement(channel, "link").text = site + "/news/"
atom = "http://www.w3.org/2005/Atom"
ET.register_namespace("atom", atom)
ET.SubElement(channel, f"{{{atom}}}link", href=site + "/news-rss.xml", rel="self", type="application/rss+xml")
ET.SubElement(channel, "description").text = "Local news from Pittsburgh and Allegheny County."
ET.SubElement(channel, "language").text = "en-us"
seen = set()
for url, article in feed_items:
    if url in seen:
        continue
    seen.add(url)
    item = ET.SubElement(channel, "item")
    ET.SubElement(item, "title").text = article["title"]
    ET.SubElement(item, "link").text = url
    ET.SubElement(item, "guid", isPermaLink="true").text = url
    ET.SubElement(item, "description").text = article["desc"]
    published = date.fromisoformat(article["date"])
    # Articles store a Pittsburgh calendar date without an exact release time.
    local_midnight = datetime.combine(published, time.min, ZoneInfo("America/New_York"))
    ET.SubElement(item, "pubDate").text = format_datetime(local_midnight)
missing_feed_urls = news_sitemap_urls - seen
if missing_feed_urls:
    missing_urls = "\n".join(sorted(missing_feed_urls))
    raise SystemExit(f"Current news sitemap stories missing from RSS:\n{missing_urls}")
ET.ElementTree(rss).write(ROOT / "news-rss.xml", encoding="utf-8", xml_declaration=True)

archive_html = archive.read_text(encoding="utf-8")
archive_html = archive_html.replace(
    "</head>",
    feed_discovery + "</head>",
    1,
)
archive_html = archive_html.replace(
    '<p class="page-count">',
    '<p><a href="/news-rss.xml">Subscribe via RSS</a> · <a href="/guides/pittsburgh-resident-faq/">Resident FAQ and services</a> · <a href="/contact/#story-tips">Share a good-news tip</a></p>\n'
    '    <p>Public meeting signup: <a href="/guides/pittsburgh-resident-faq/#city-council">City Council</a> · '
    '<a href="/guides/pittsburgh-resident-faq/#county-council">County Council</a> · '
    '<a href="/guides/pittsburgh-resident-faq/#school-board">School board</a></p>\n    <p class="page-count">',
    1,
)
# Show the current seasonal guide ahead of the chronological archive.
local_date = datetime.now(ZoneInfo("America/New_York")).date()
december_guide = "free-things-to-do-pittsburgh-december-2026"
if date(2026, 11, 29) <= local_date <= date(2026, 12, 31) and any(
    article["slug"] == december_guide for article in articles
):
    archive_html = archive_html.replace(
        '<p class="page-count">',
        f'<p><a href="/news/{december_guide}">Free December events in Pittsburgh</a> · '
        f'<a href="/news/{december_guide}#december-volunteering">December volunteer opportunities</a></p>\n'
        '    <p class="page-count">',
        1,
    )
archive.write_text(archive_html, encoding="utf-8")

archive_urls = {
    SITE + href
    for href in re.findall(r'class="card-more" href="([^"]+)"', archive_html)
}
sitemap_urls = {
    entry.findtext("{*}loc") for entry in ET.parse(sitemap).getroot()
}
for surface, published_urls in (("news archive", archive_urls), ("main sitemap", sitemap_urls)):
    missing = news_sitemap_urls - published_urls
    if missing:
        missing_urls = "\n".join(sorted(missing))
        raise SystemExit(f"Current news sitemap stories missing from {surface}:\n{missing_urls}")

for slug in (*CATEGORIES.values(), *NEWS_BEATS):
    section_archive = ROOT / "news" / slug / "index.html"
    section_html = section_archive.read_text(encoding="utf-8")
    if 'href="/news-rss.xml"' not in section_html.split("</head>", 1)[0]:
        section_archive.write_text(
            section_html.replace("</head>", feed_discovery + "</head>", 1),
            encoding="utf-8",
        )
