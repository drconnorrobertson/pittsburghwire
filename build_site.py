#!/usr/bin/env python3
"""
build_site.py -- The Pittsburgh Wire site builder

Scans /news/ for published articles and regenerates every derived page:

    index.html            homepage dynamic sections (ticker, lead, 3-col, belt,
                          people, "More from The Wire")
    news/index.html       the full archive -- text-only story cards
    news/<category>/      one index per section (business, real-estate,
                          development, people, neighborhoods)
    best/index.html       "Best of Pittsburgh" hub
    sitemap.xml           every page on the site

The site is text-only by design: no hero photos, no card thumbnails, no stock
imagery anywhere. Do not reintroduce <img> tags into generated output.

Usage:
    python3 build_site.py                 # run from repo root
    python3 build_site.py /path/to/repo
"""

import re
import os
import sys
import html as html_mod
from collections import OrderedDict
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

SITE = "https://www.thepittsburghwire.com"

MONTH_NAMES = {
    "01": "January", "02": "February", "03": "March", "04": "April",
    "05": "May", "06": "June", "07": "July", "08": "August",
    "09": "September", "10": "October", "11": "November", "12": "December",
}
MONTH_NUMS = {v: k for k, v in MONTH_NAMES.items()}

# canonical sections -> url slug
CATEGORIES = OrderedDict([
    ("Business", "business"),
    ("Real Estate", "real-estate"),
    ("Development", "development"),
    ("People", "people"),
    ("Neighborhoods", "neighborhoods"),
])
NEWS_BEATS = {
    "resident-resources": (
        "Resident Resources", "Pittsburgh Resident Resources and Local Help",
        "Find Pittsburgh-area assistance, food distributions, volunteer opportunities, and public programs with practical steps for residents.",
        re.compile(r"(?:^|-)(?:pittsburgh-electronics-recycling-tv-computer-drop-off-january|national-aviary-internship|per-scholas|fall-grants-food|ellies-pet-pantry|home-child-care-course|library-of-things|library-community-support|winter-coat-giveaway|grable-foundation-youth-grants|first-time-homebuyer-down-payment-assistance|housing-opportunity-fund-2027|pittsburgh-foundation-scholarships|pittsburgh-promise-scholarship|pittsburgh-youth-hockey-beginners|pittsburgh-hillman-academy|free-tax-prep-volunteer-reviewers|spay-neuter-program|snow-angels|winter-shelter|food-bank-distributions|toy-donations-volunteers|one-day-walk-to-remember|repair-cafe|water-bill-help|rental-assistance|property-tax-rent-rebate|allegheny-counts|paid-parental-leave|housing-opportunity-fund|emergency-solutions-grant)(?:-|$)"),
    ),
    "arts-culture": (
        "Arts and Culture", "Pittsburgh Arts and Culture News",
        "Follow Pittsburgh’s public art projects, calls for artists, exhibitions, performances, and festivals. Find local artists and ways to take part.",
        re.compile(r"(?:^|-)(?:pittsburgh-puzzle-swaps-january-2027-penn-hills-gibsonia|pittsburgh-airport-t-rex-door-8-carnegie-museum-january|enrico-biscotti-bread-pizza-classes-strip-district-january|andy-warhol-museum-teen-dj|pittsburgh-clo-academy|pittsburgh-center-for-creative-reuse|assemble-six-inch|rivers-of-steel-museum-archives-fellowship-pittsburgh-december|union-project-pittsburgh-pottery-sale-application-january|let-freedom-sing-pittsburgh-mlk-day-kelly-strayhorn-january|old-allegheny-county-jail-museum-pittsburgh-visits-january|pittsburgh-allegheny-county-dog-license-2027-prices-renewal-ja|north-hills-community-outreach-pantry-dates-allison-park-millvale-january|pittsburgh-library-yarn-swaps-knitting-crochet-january|pittsburgh-csa-pickup-days-who-cooks-for-you-farm-january|pittsburgh-school-break-january-18-20-camps-frick-scholarship|pittsburgh-polar-plunge-2027-special-olympics-spring-s|free-homework-help-pittsburgh-wilkinsburg-library-tutoring-january|pittsburgh-flag-football-schenley-park-2027-registration-dead|pittsburgh-symphony-schooltime-free-heinz-hall-bus-funding|pittsburgh-pennsylvania-outdoor-corps-park-crew|pitt-young-writers-institute-2027-pittsburgh-registration-extende|bikepgh-pittsburgh-outreach-jobs-2027-pay-january-4-applic|pittsburgh-crate-coffee-cooking-class-january-16-2027-gree|garfield-out-of-body-irma-freeman-center-sarver-january-16|pittsburgh-united-way-january-grants-2027-food-falk-allegheny-c|pittsburgh-free-job-prep-school-oakland-january-2027-pcsi-ince|pittsburgh-concert-society-young-artist-auditions|noon-years-eve-pittsburgh-kids-free-parties-december-31|pittsburgh-zoo-teen-docent-volunteer-application-january|phipps-winter-lights-orchids-pittsburgh-january|prt-readyfare-connectcard-pittsburgh-december-31-switch|carnegie-museum-free-science|glass-center-scholarships|opera-partenope|tina-williams-brewer|jerry-pinkney-watercolors|pittsburgh-ballet-theatre|westmoreland-museum|arts-landing|fourth-river|first-night-pittsburgh|panama-exhibition-latin-american-cultural-center|new-hazlett-theater-community-supported-art|millvale-music-festival|nafasi-on-centre|sweetwater-hart-family|artist-application-deadlines|three-rivers-arts-festival|sharpsburg-borough-bicentennial|handmade-arcade|courthouse-holiday-concerts|children[s]?-(?:museum|theater)|folk-festival|movie-theaters|museums-rainy-day|kamin-science-center|music-lessons|pittsburgh-glass-center-free-community-day|east-liberty-free-cathedral-concerts|pittsburgh-free-winter-bird-walks|stacks-library-music|record-shops|rad-pass|cultural-district|concert-venue|arts-showcase|art-showcase|i-voted-sticker-contest|public-art|percent-for-art|festival-of-trees|carnegie-celebrates-the-season|arts-2026|monster-pumpkins-festival|holiday-market)(?:-|$)"),
    ),
    "parks": (
        "Parks and Trails", "Pittsburgh Parks and Trails News",
        "Find Pittsburgh-area park improvements, playgrounds, trails, accessibility projects, youth recreation, and volunteer opportunities.",
        re.compile(r"(?:^|-)(?:boyce-park-snow-tubing-skiing-hours-prices-winter-2026|grow-pittsburgh-garden-primer|pittsburgh-botanic-garden-january-family-programs|girls-rock-hockey-free-clinics-north-south-park-january|park-ice-skating-holiday|phipps-native-plant-conference|eagles-landing-riverfront-park|south-side-park-orchard-volunteer|greenways-volunteer-stewardship|frick-environmental-center|playground-improvements|park-(?:renovation|pathway|improvements)|baxter-park|lewis-park|fort-pitt-park|wabash-park|trolley-trail|pruning-workshop|tree-tender-course|leslie-park|mckinley-park|north-park-(?:holiday|latodami)|north-south-park-holiday-skating|free-youth-volleyball|citisports-winter-futsal|west-end-bridge-connectors|heritage-trail|millvale-trail|gardens-park-spaces)(?:-|$)"),
    ),
    "transit": (
        "Transit and Roads", "Pittsburgh Transit and Transportation News",
        "Pittsburgh Regional Transit, bus and light rail changes, bridges, and road closures across the Pittsburgh area.",
        re.compile(r"(?:^|-)(?:prt|regional-transit|bus-line-refresh|28x-bus|transit-district|traffic-calming|avenue-safety-project|light-rail|bridge|lane-restrictions|road-closure)(?:-|$)"),
    ),
    "schools": (
        "Schools", "Pittsburgh Schools and Education News",
        "Follow Pittsburgh Public Schools budgets, school changes, enrollment deadlines, and district calendars.",
        re.compile(r"(?:^|-)(?:pittsburgh-science-workshop-penn-hills-library-january-february|pittsburgh-promise-scholarship|pittsburgh-hillman-academy|greater-pittsburgh-regional-first-robotics|carnegie-mellon-sams|public-schools|school-board|school-district|pittsburgh-foundation-scholarships|pittsburgh-foundation-trade-school-scholarship|literacy-pittsburgh-tutor-training-beechview-shaler-oakland|millvale-free-guitar-classes-etna-ukulele-january|pittsburgh-chess-club-january-open-house-beginner-classes|pittsburgh-governors-school-sciences-carnegie-mellon-january|pittsburgh-marathon-free-kickoff-training-run-walk-january-9|breakthrough-pittsburgh|i-voted-sticker-contest|courthouse-holiday-concerts)(?:-|$)"),
    ),
    "government": (
        "Local Government", "Pittsburgh and Allegheny County Government News",
        "Follow local budgets, public hearings, legislation, and decisions at Pittsburgh City Council and Allegheny County Council.",
        re.compile(r"(?:^|-)(?:city-council|county-council|county-property|county-2027-budget|budget-hearings?|housing-opportunity-fund|rezoning-hearing|zoning-hearing|renaming-hearing|quarter-finances)(?:-|$)"),
    ),
}
CATEGORY_BLURB = {
    "Business": "Companies, funding rounds, expansions, and the deals moving "
                "Pittsburgh's economy forward.",
    "Real Estate": "Transactions, market shifts, and the buildings changing "
                   "hands across the region.",
    "Development": "Construction, infrastructure, and the projects reshaping "
                   "Pittsburgh's skyline and streets.",
    "People": "The founders, builders, chefs, and civic leaders behind "
              "Pittsburgh's momentum.",
    "Neighborhoods": "Find Pittsburgh neighborhood news by place, from free concerts at local libraries "
                     "to park improvements, new shops and city services.",
}
CATEGORY_SEARCH_TITLE = {
    "Business": "Pittsburgh Business News",
    "Real Estate": "Pittsburgh Real Estate News",
    "Development": "Pittsburgh Development News",
    "People": "Pittsburgh People and Community",
    "Neighborhoods": "Pittsburgh Neighborhood News",
}

# normalise the labels that appear in the wild
CATEGORY_ALIASES = {
    "development &bull; people": "Development",
    "development • people": "Development",
    "people &amp; community": "People",
    "people & community": "People",
    "community": "Neighborhoods",
    "dining": "Business",
    "technology": "Business",
    "healthcare": "Business",
    "hospitality": "Business",
    "arts": "Neighborhoods",
    "culture": "Neighborhoods",
}


# ---------------------------------------------------------------------------
# SHARED CHROME  (identical markup on every generated page)
# ---------------------------------------------------------------------------
def topbar():
    return """  <div class="topbar">
    <span class="topbar-date" data-today>Pittsburgh, Pennsylvania</span>
    <div class="topbar-links">
      <a href="/news/">News</a>
      <a href="/neighborhoods">Neighborhoods</a>
      <a href="/best/">Best Of</a>
      <a href="/weekly">Weekly</a>
      <a href="/about">About</a>
      <a href="/directory" class="topbar-sister">&#9670; Business Directory</a>
    </div>
  </div>"""


MASTHEAD = """  <header class="masthead">
    <p class="masthead-tagline">Pittsburgh Business &bull; Real Estate &bull; Development &bull; People</p>
    <a href="/"><div class="masthead-title">The Pittsburgh Wire</div></a>
    <p class="masthead-tagline">Good News, Only. Always Forward.</p>
  </header>"""

NAV_LINKS = [
    ("/", "Home"),
    ("/news/", "News"),
    ("/news/business/", "Business"),
    ("/news/real-estate/", "Real Estate"),
    ("/news/development/", "Development"),
    ("/news/people/", "People"),
    ("/neighborhoods", "Neighborhoods"),
    ("/directory", "Directory"),
    ("/best/", "Best Of"),
    ("/about", "About"),
]


def nav(active=None):
    out = ['  <nav class="nav">', '    <div class="nav-inner">']
    for href, label in NAV_LINKS:
        cls = ' class="active"' if href == active else ''
        out.append(f'      <a href="{href}"{cls}>{label}</a>')
    out += ['    </div>', '  </nav>']
    return "\n".join(out)


FOOTER = """  <footer class="site-footer">
    <div class="site-footer-inner">
      <div class="site-footer-masthead"><a href="/">The Pittsburgh Wire</a></div>
      <p class="site-footer-tagline">Good News, Only. Always Forward.</p>
      <div class="site-footer-cols">
        <div class="site-footer-col">
          <p class="site-footer-col-head">About</p>
          <p>An independent digital publication covering Pittsburgh business, real estate, economic development, and the people building the city. We publish good news only.</p>
        </div>
        <div class="site-footer-col">
          <p class="site-footer-col-head">Coverage</p>
          <ul>
            <li><a href="/news/">All Stories</a></li>
            <li><a href="/news/business/">Business</a></li>
            <li><a href="/news/real-estate/">Real Estate</a></li>
            <li><a href="/news/development/">Development</a></li>
            <li><a href="/news/people/">People</a></li>
            <li><a href="/news/neighborhoods/">Neighborhoods</a></li>
          </ul>
        </div>
        <div class="site-footer-col">
          <p class="site-footer-col-head">Explore</p>
          <ul>
            <li><a href="/directory">Business Directory</a></li>
            <li><a href="/best/">Best of Pittsburgh</a></li>
            <li><a href="/neighborhoods">Neighborhoods</a></li>
            <li><a href="/weekly">The Weekly</a></li>
            <li><a href="/author">Our Team</a></li>
          </ul>
        </div>
        <div class="site-footer-col">
          <p class="site-footer-col-head">Contact</p>
          <ul>
            <li><a href="/contact">Contact Us</a></li>
            <li><a href="mailto:tips@pittsburghwire.com">Submit a Tip</a></li>
            <li><a href="/about">About The Wire</a></li>
            <li><a href="/privacy">Privacy Policy</a></li>
          </ul>
        </div>
      </div>
      <p class="site-footer-copy">&copy; 2026 The Pittsburgh Wire. All rights reserved. Pittsburgh, Pennsylvania.</p>
    </div>
  </footer>"""


# ---------------------------------------------------------------------------
# LISTING PAGE STYLESHEET  (shared by /news/, category pages, /best/)
# ---------------------------------------------------------------------------
LISTING_CSS = """    :root{--ink:#0f0e0c;--paper:#f5f0e8;--cream:#ede8dc;--rule:#c8bfad;--accent:#b5001f;--smoke:#6b6355;--light-smoke:#a09585}
    *,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
    html{scroll-behavior:smooth}
    body{background:var(--paper);color:var(--ink);font-family:'Source Serif 4',Georgia,serif;font-size:17px;line-height:1.7;-webkit-font-smoothing:antialiased}
    a{color:inherit;text-decoration:none}
    .topbar{background:var(--ink);color:var(--paper);padding:7px 28px;display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;font-family:'Barlow Condensed',sans-serif;font-size:11px;letter-spacing:2px;text-transform:uppercase}
    .topbar-date{color:var(--light-smoke)}
    .topbar-links{display:flex;gap:18px;flex-wrap:wrap}
    .topbar-links a{color:#aaa;transition:color .15s}
    .topbar-links a:hover{color:var(--paper)}
    .topbar-sister{color:#d8a53c;border:1px solid #8a6a00;padding:2px 10px}
    .masthead{border-bottom:4px double var(--ink);padding:24px 28px 16px;text-align:center}
    .masthead-title{font-family:'Playfair Display',Georgia,serif;font-size:clamp(32px,6vw,72px);font-weight:900;line-height:.92;letter-spacing:-2px;color:var(--ink);margin:12px 0 8px}
    .masthead-tagline{font-family:'Barlow Condensed',sans-serif;font-size:11px;font-weight:600;letter-spacing:4px;text-transform:uppercase;color:var(--smoke)}
    .nav{background:var(--ink);position:relative}
    .nav-inner{max-width:1400px;margin:0 auto;display:flex;justify-content:center;flex-wrap:wrap}
    .nav a{font-family:'Barlow Condensed',sans-serif;font-size:12px;font-weight:700;letter-spacing:3px;text-transform:uppercase;color:var(--paper);padding:11px 18px;display:block;border-right:1px solid #2a2a2a;transition:background .15s}
    .nav a:first-child{border-left:1px solid #2a2a2a}
    .nav a:hover{background:var(--accent)}
    .nav a.active{background:var(--accent)}
    .breadcrumb{max-width:1200px;margin:0 auto;padding:16px 28px 0;font-family:'Barlow Condensed',sans-serif;font-size:11px;letter-spacing:2px;text-transform:uppercase;color:var(--light-smoke);display:flex;gap:10px;align-items:center;flex-wrap:wrap}
    .breadcrumb a:hover{color:var(--accent)}
    .page-head{max-width:1200px;margin:0 auto;padding:24px 28px 28px;border-bottom:4px double var(--rule)}
    .page-eyebrow{font-family:'Barlow Condensed',sans-serif;font-size:11px;font-weight:700;letter-spacing:4px;text-transform:uppercase;color:var(--accent);display:inline-block;border-bottom:2px solid var(--accent);padding-bottom:4px;margin-bottom:16px}
    .page-title{font-family:'Playfair Display',Georgia,serif;font-size:clamp(30px,5vw,54px);font-weight:900;line-height:1.05;letter-spacing:-1px;margin-bottom:14px}
    .page-deck{font-size:18px;font-style:italic;color:var(--smoke);max-width:680px;line-height:1.6}
    .page-count{font-family:'Barlow Condensed',sans-serif;font-size:12px;letter-spacing:2px;text-transform:uppercase;color:var(--light-smoke);margin-top:16px}
    .cat-bar{max-width:1200px;margin:0 auto;padding:20px 28px;display:flex;gap:10px;flex-wrap:wrap;border-bottom:1px solid var(--rule)}
    .cat-chip{font-family:'Barlow Condensed',sans-serif;font-size:11px;font-weight:700;letter-spacing:2px;text-transform:uppercase;padding:7px 16px;border:1px solid var(--rule);color:var(--smoke);background:var(--cream);transition:background .15s,color .15s,border-color .15s}
    .cat-chip:hover{background:var(--ink);color:var(--paper);border-color:var(--ink)}
    .cat-chip.active{background:var(--accent);border-color:var(--accent);color:#fff}
    .archive{max-width:1200px;margin:0 auto;padding:40px 28px 64px}
    .month-head{font-family:'Barlow Condensed',sans-serif;font-size:11px;font-weight:700;letter-spacing:4px;text-transform:uppercase;color:var(--ink);display:flex;align-items:center;gap:14px;margin:44px 0 22px}
    .month-head:first-child{margin-top:0}
    .month-head::after{content:'';flex:1;height:1px;background:var(--rule)}
    .card-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(320px,100%),1fr));gap:1px;background:var(--rule);border:1px solid var(--rule)}
    .story-card{background:var(--paper);padding:26px 28px 24px;display:flex;flex-direction:column;gap:10px;transition:background .15s}
    .story-card:hover{background:var(--cream)}
    .card-label{font-family:'Barlow Condensed',sans-serif;font-size:10px;font-weight:700;letter-spacing:2px;text-transform:uppercase;color:var(--accent)}
    .card-headline{font-family:'Playfair Display',Georgia,serif;font-size:21px;font-weight:700;line-height:1.25;letter-spacing:-.2px}
    .card-headline a:hover{color:var(--accent)}
    .card-date{font-family:'Barlow Condensed',sans-serif;font-size:11px;letter-spacing:1px;text-transform:uppercase;color:var(--light-smoke)}
    .card-excerpt{font-size:15px;line-height:1.65;color:var(--smoke);flex:1}
    .card-more{font-family:'Barlow Condensed',sans-serif;font-size:11px;font-weight:700;letter-spacing:2px;text-transform:uppercase;color:var(--accent);margin-top:4px}
    .card-more:hover{text-decoration:underline}
    .empty-note{padding:48px 0;font-style:italic;color:var(--smoke)}
    .footer{background:var(--ink);color:var(--paper);padding:48px 28px 28px}
    .footer-inner{max-width:1400px;margin:0 auto}
    .footer-masthead{font-family:'Playfair Display',Georgia,serif;font-size:clamp(28px,5vw,42px);font-weight:900;letter-spacing:-1px;margin-bottom:6px}
    .footer-tagline{font-family:'Barlow Condensed',sans-serif;font-size:11px;letter-spacing:4px;text-transform:uppercase;color:#666;margin-bottom:24px;padding-bottom:20px;border-bottom:1px solid #222}
    .footer-cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:32px;margin-bottom:32px}
    .footer-col-head{font-family:'Barlow Condensed',sans-serif;font-size:11px;font-weight:700;letter-spacing:3px;text-transform:uppercase;color:var(--paper);margin-bottom:12px}
    .footer-col p{font-size:14px;line-height:1.7;color:#8a8a8a}
    .footer-links-list{list-style:none}
    .footer-links-list li{margin-bottom:7px}
    .footer-links-list a{font-size:14px;color:#8a8a8a;transition:color .15s}
    .footer-links-list a:hover{color:var(--paper)}
    .footer-copy{font-family:'Barlow Condensed',sans-serif;font-size:11px;letter-spacing:1px;color:#444;padding-top:20px;border-top:1px solid #222}
    @media(max-width:768px){
      .topbar{padding:7px 16px}
      .topbar-links{display:none}
      .masthead{padding:16px 16px 12px}
      .breadcrumb,.page-head,.cat-bar,.archive{padding-left:16px;padding-right:16px}
      .archive{padding-top:28px}
      .story-card{padding:22px 18px}
      .footer{padding:36px 16px 24px}
    }"""


def page_shell(title, description, canonical, body, active_nav=None):
    """Wrap generated body markup in the shared document shell."""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title}</title>
  <meta name="description" content="{description}" />
  <meta name="robots" content="index, follow" />
  <link rel="canonical" href="{canonical}" />
  <meta property="og:title" content="{title}" />
  <meta property="og:description" content="{description}" />
  <meta property="og:type" content="website" />
  <meta property="og:url" content="{canonical}" />
  <meta name="twitter:card" content="summary" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@700;900&family=Source+Serif+4:ital,wght@0,400;0,600;1,400&family=Barlow+Condensed:wght@500;600;700&display=swap" rel="stylesheet" />
  <style>
{LISTING_CSS}
  </style>
  <link rel="stylesheet" href="/css/site.css" />
  <link rel="stylesheet" href="/css/mobile.css" />
  <script src="/js/mobile-nav.js" defer></script>
  <script src="/js/site.js" defer></script>
</head>
<body>
{topbar()}
{MASTHEAD}
{nav(active_nav)}
{body}
{FOOTER}
</body>
</html>
"""


# ---------------------------------------------------------------------------
# ARTICLE SCANNER
# ---------------------------------------------------------------------------
def clean(text):
    """Collapse whitespace and unescape stray entities for re-escaping."""
    return re.sub(r'\s+', ' ', html_mod.unescape(text or '')).strip()


def normalize_category(raw):
    raw = clean(raw)
    key = raw.lower()
    if key in CATEGORY_ALIASES:
        return CATEGORY_ALIASES[key]
    for cat in CATEGORIES:
        if key == cat.lower():
            return cat
    return "Business"


def scan_articles(repo):
    news_dir = os.path.join(repo, "news")
    import json
    redirects = json.load(open(os.path.join(repo, 'scripts/story-consolidation.json')))
    redirected_slugs = {u.strip('/').split('/')[-1] for u in redirects}
    reserved = {*CATEGORIES.values(), *NEWS_BEATS}  # generated section indexes
    articles = []
    for slug in sorted(os.listdir(news_dir)):
        if slug in reserved or slug in redirected_slugs or slug.startswith("."):
            continue
        fpath = os.path.join(news_dir, slug, "index.html")
        if not os.path.isfile(fpath):
            continue
        c = open(fpath, encoding="utf-8", errors="ignore").read()
        if re.search(r'<meta\s+name="robots"\s+content="[^"]*noindex', c, re.I):
            continue

        # date
        m = (re.search(r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})', c)
             or re.search(r'article:published_time"\s+content="(\d{4}-\d{2}-\d{2})', c)
             or re.search(r'content="(\d{4}-\d{2}-\d{2})', c))
        if m:
            date = m.group(1)
        else:
            m2 = re.search(r'(January|February|March|April|May|June|July|August|'
                           r'September|October|November|December)\s+(\d+),\s+(\d{4})', c)
            if not m2:
                print("  ! no date, skipping:", slug)
                continue
            date = f"{m2.group(3)}-{MONTH_NUMS[m2.group(1)]}-{int(m2.group(2)):02d}"

        tm = re.search(r'<title>([^|<]+)', c)
        title = clean(tm.group(1)) if tm else slug.replace("-", " ").title()

        dm = re.search(r'name="description"\s+content="([^"]*)"', c)
        desc = clean(dm.group(1)) if dm else ""

        cm = (re.search(r'class="article-section-label"[^>]*>([^<]+)<', c)
              or re.search(r'class="article-section"[^>]*>([^<]+)<', c)
              or re.search(r'class="story-label"[^>]*>([^<]+)<', c))
        cat = normalize_category(cm.group(1) if cm else "")

        bm = (re.search(r'class="article-byline"[^>]*>\s*By\s*(?:<a[^>]*>)?([^<]+)', c)
              or re.search(r'By\s+<span>([^<]+)', c))
        byline = clean(bm.group(1)) if bm else "The Pittsburgh Wire Staff"

        y, mo, d = date.split("-")
        articles.append({
            "slug": slug, "date": date, "title": title, "desc": desc,
            "cat": cat, "byline": byline,
            "display_date": f"{MONTH_NAMES[mo]} {int(d)}, {y}",
            "month_key": f"{y}-{mo}",
            "month_label": f"{MONTH_NAMES[mo]} {y}",
        })
    articles.sort(key=lambda a: (a["date"], a["slug"]), reverse=True)
    return articles


# ---------------------------------------------------------------------------
# CARD / LISTING BUILDERS
# ---------------------------------------------------------------------------
def esc(s):
    return html_mod.escape(s or "", quote=True)


def excerpt(a, limit=165):
    text = a["desc"]
    if len(text) > limit:
        text = text[:limit].rsplit(" ", 1)[0].rstrip(",.;:") + "&hellip;"
        return text
    return esc(text)


def story_card(a):
    return f"""          <article class="story-card">
            <span class="card-label">{esc(a["cat"])}</span>
            <h2 class="card-headline"><a href="/news/{a["slug"]}">{esc(a["title"])}</a></h2>
            <p class="card-date">{a["display_date"]}</p>
            <p class="card-excerpt">{excerpt(a)}</p>
            <a class="card-more" href="/news/{a["slug"]}">Read More &rarr;</a>
          </article>"""


def cat_bar(active_slug=None):
    chips = ['      <a class="cat-chip%s" href="/news/">All Stories</a>'
             % ('' if active_slug else ' active')]
    for label, slug in CATEGORIES.items():
        cls = ' active' if slug == active_slug else ''
        chips.append(f'      <a class="cat-chip{cls}" href="/news/{slug}/">{label}</a>')
    for slug, (label, _, _, _) in NEWS_BEATS.items():
        cls = ' active' if slug == active_slug else ''
        chips.append(f'      <a class="cat-chip{cls}" href="/news/{slug}/">{label}</a>')
    return '    <div class="cat-bar">\n' + "\n".join(chips) + '\n    </div>'


def grouped_archive(articles):
    """Cards grouped under month headings, newest month first."""
    if not articles:
        return '      <p class="empty-note">No stories filed yet. Check back soon.</p>'
    out = []
    current = None
    for a in articles:
        if a["month_key"] != current:
            if current is not None:
                out.append("        </div>")
            current = a["month_key"]
            out.append(f'        <h2 class="month-head">{a["month_label"]}</h2>')
            out.append('        <div class="card-grid">')
        out.append(story_card(a))
    out.append("        </div>")
    return "\n".join(out)


def flat_archive(articles):
    if not articles:
        return '      <p class="empty-note">No stories filed yet. Check back soon.</p>'
    return ('        <div class="card-grid">\n'
            + "\n".join(story_card(a) for a in articles)
            + "\n        </div>")


# ---------------------------------------------------------------------------
# PAGE BUILDERS
# ---------------------------------------------------------------------------
def build_news_index(repo, articles):
    body = f"""  <div class="breadcrumb">
    <a href="/">Home</a>
    <span>/</span>
    <span>News</span>
  </div>

  <div class="page-head">
    <span class="page-eyebrow">The Archive</span>
    <h1 class="page-title">Pittsburgh News Archive</h1>
    <p class="page-deck">Every story The Pittsburgh Wire has published &mdash; business, real estate, development, people, and neighborhoods. Newest first.</p>
    <p class="page-count">{len(articles)} stories &bull; updated {articles[0]["display_date"] if articles else ""}</p>
  </div>

{cat_bar(None)}

  <main class="archive">
{grouped_archive(articles)}
  </main>"""
    out = page_shell(
        "Pittsburgh News Archive | The Pittsburgh Wire",
        "Browse every story from The Pittsburgh Wire: Pittsburgh business, real estate, "
        "development, people, and neighborhood news, newest first.",
        f"{SITE}/news/", body, active_nav="/news/")
    path = os.path.join(repo, "news", "index.html")
    open(path, "w", encoding="utf-8").write(out)
    return path


def build_category_pages(repo, articles, today=None):
    today = today or datetime.now(ZoneInfo("America/New_York")).date()
    grant_label = ("Active Allegheny grant applications: submit by 4 p.m. December 4"
                   if today <= date(2026, 12, 4) else "Read about the 2026 Active Allegheny grant round")
    magnet_label = ("Check the January 8 magnet school application deadline"
                    if today <= date(2027, 1, 8) else "Read about the 2027–28 magnet application round")
    made = []
    sections = [
        (label, slug, CATEGORY_SEARCH_TITLE[label], CATEGORY_BLURB[label],
         [a for a in articles if a["cat"] == label])
        for label, slug in CATEGORIES.items()
    ]
    sections.extend(
        (label, slug, title, blurb, [a for a in articles if pattern.search(a["slug"])])
        for slug, (label, title, blurb, pattern) in NEWS_BEATS.items()
    )
    for label, slug, title, blurb, subset in sections:
        reader_resources = ""
        if slug == "government":
            reader_resources = f"""
    <section aria-labelledby="government-resources">
      <h2 id="government-resources">Get involved and find local help</h2>
      <ul>
        <li><a href="/guides/watch-pittsburgh-city-council-meetings#public-comment">Speak at a City Council hearing or send written comments</a></li>
        <li><a href="/news/active-allegheny-walking-biking-grant-december-4-2026">{grant_label}</a></li>
        <li><a href="/guides/pittsburgh-resident-faq/">Find Pittsburgh resident services and resources</a></li>
      </ul>
    </section>"""
        elif slug == "transit":
            reader_resources = f"""
    <section aria-labelledby="transit-resources">
      <h2 id="transit-resources">Plan a trip or improve a local route</h2>
      <ul>
        <li><a href="/news/pittsburgh-prt-sunday-bus-routes-weekend-schedule">Look up PRT bus trips by route for Friday, Saturday and Sunday</a></li>
        <li><a href="/news/pittsburgh-airport-28x-bus-new-terminal">Ride the 28X bus to Pittsburgh International Airport</a></li>
        <li><a href="/guides/pittsburgh-snow-plow-map/">Check Pittsburgh’s snow plow map</a></li>
        <li><a href="/news/active-allegheny-walking-biking-grant-december-4-2026">{grant_label}</a></li>
      </ul>
    </section>"""
        elif slug == "arts-culture":
            reader_resources = """
    <section aria-labelledby="arts-resources">
      <h2 id="arts-resources">Find something to see or do</h2>
      <ul>
        <li><a href="/best/things-to-do/this-weekend/">Plan a Pittsburgh weekend</a></li>
        <li><a href="/news/pittsburgh-rad-pass-library-card-tickets-guide">Find cultural tickets through RAD Pass with a library card</a></li>
        <li><a href="/news/pittsburgh-museums-rainy-day-five-options">Compare five museums for an indoor outing</a></li>
        <li><a href="/contact">Share a local arts or culture story with The Wire</a></li>
      </ul>
    </section>"""
        elif slug == "parks":
            reader_resources = """
    <section aria-labelledby="park-resources">
      <h2 id="park-resources">Follow park projects and give feedback</h2>
      <p>Use the city’s project map to find a park near you. An Open listing invites public feedback. The map also accepts general feedback about park sites, including those without an open project.</p>
      <ul>
        <li><a href="/parks/">Find Pittsburgh parks by neighborhood and amenity</a></li>
        <li><a href="https://engage.pittsburghpa.gov/park-playground-improvements">Find Pittsburgh park and playground projects</a></li>
        <li><a href="/news/frick-environmental-center-accessibility-upgrades-pittsburgh">Review Frick Environmental Center’s accessibility plans and survey</a></li>
      </ul>
    </section>"""
        elif slug == "schools":
            reader_resources = f"""
    <section aria-labelledby="school-resources">
      <h2 id="school-resources">Plan for the school year</h2>
      <ul>
        <li><a href="/news/pittsburgh-public-schools-magnet-lottery-january-8-2027">{magnet_label}</a></li>
        <li><a href="/guides/pittsburgh-resident-faq/#school-assignment">Find the assigned public school for an address</a></li>
        <li><a href="/guides/pittsburgh-resident-faq/#school-board">Find school board hearing and comment instructions</a></li>
        <li><a href="/news/pittsburgh-public-schools-winter-break-2026-2027">Check winter break and return dates</a></li>
        <li><a href="https://www.readingreadypittsburgh.org/dpil">Check eligibility for free books for children under five</a></li>
      </ul>
    </section>"""
        elif slug == "resident-resources":
            reader_resources = """
    <section aria-labelledby="resident-resources">
      <h2 id="resident-resources">Find the right local service</h2>
      <h3>Start with the location and the type of help</h3>
      <p>For a nonemergency issue at an address inside Pittsburgh, City 311 can help route the request. Start with the exact location and what you need the city to look at. If the issue is outside Pittsburgh, check the municipality that serves the address. The City publishes a ten-digit number for callers outside city limits who need to reach Pittsburgh’s 311 office. That number still reaches Pittsburgh’s service desk.</p>
      <p>Use the service that matches the problem. A missed city trash pickup, a damaged public staircase or a street tree that needs evaluation can start with the City’s service request process. For an immediate emergency, use 911. If your question is about groceries, rent or other household help, start with the relevant resource below and ask the provider which intake it uses.</p>
      <h3>Get help finding and applying for local services</h3>
      <p>Allegheny County library staff can help you request free assistance from a Community Support Specialist. Use the program to look for local resources, ask about referrals or get help with an application. Check your branch for the current ways to connect by appointment, phone, video or email. <a href="/news/allegheny-library-community-support-december-2026">How to ask for library community support</a></p>
      <h3>Find education funding for students and youth programs</h3>
      <p>Students looking for individual awards can compare eligibility and deadlines in the <a href="/news/pittsburgh-foundation-scholarships-2027-applications">Pittsburgh Foundation scholarship guide</a>. Schools and nonprofits planning youth programs can use the <a href="/news/grable-foundation-youth-grants-2027">Grable Foundation grant guide</a> to check inquiry dates and proposal requirements.</p>
      <h3>How to send and track a City 311 request</h3>
      <p>Within Pittsburgh, dial 311. The City lists 412-255-2621 for callers outside Pittsburgh and regular live operator hours of 8 a.m. to 6 p.m., Monday through Friday. The contact page also links to the online request form and lists an email address and app. Use the online options if you are filing outside the published phone hours. <a href="https://www.pittsburghpa.gov/Resident-Services/311/Contacting-311">Official Pittsburgh 311 contact options</a></p>
      <p>Include the street address or nearest intersection, which side of the street it is on, and what you observed. For a street tree, describe the tree’s position relative to a driveway or corner. For a missed pickup, include the date, the material and where you set it out. Describe the problem from a safe location and keep any photos focused on the issue. If you want a response, give contact information the city can use.</p>
      <p>The City says it emails a Ticket Number when you provide a valid email address. A representative will also provide a Service Request ID if the submission generates a service request. Save both if you receive both. If you follow up, give the city the identifiers it sent, the original location and any change since you reported it. The request number helps staff find the item. It does not give a date for the work. <a href="https://www.pittsburghpa.gov/Resident-Services/311">City 311 request and tracking guidance</a></p>
      <p>For a blocked or damaged street inlet, the <a href="/news/pittsburgh-catch-basin-replacement-2027-storm-drains">Pittsburgh catch-basin guide</a> explains which details to give the city or Pittsburgh Water and how to follow the 2027 replacement project.</p>
      <h3>Use the guide for the service you need</h3>
      <p>For trash or recycling, look up your collection day and check whether a holiday changed it before reporting a missed pickup. If your concern is a bus stop or a detour, start with Pittsburgh Regional Transit’s route and service alerts. If you need rental assistance or help finding food, use the dedicated guides below for the documents, contacts and geographic coverage that apply. Keep city service requests separate from applications for household help so each one reaches the office handling it.</p>
      <h3>Trash, recycling and things that need a special drop-off</h3>
      <p>Start with the collection calendar for your address. A recycling week and a normal trash day are different facts, and holiday changes can move a scheduled collection to another day. Check which material was due and whether you share a collection point with another address. If the service is municipal and the pickup appears to have been missed, use 311 and describe when and where you set the material out. <a href="/guides/pittsburgh-trash-recycling-schedule/">Pittsburgh trash and recycling schedule guide</a></p>
      <p>For electronics, batteries or another item that needs separate handling, check the city’s disposal resources before loading it into your vehicle. Confirm the current accepted list and whether the location requires an appointment. If a business and a City drop-off share the same address, check which operator accepts the material. That can prevent a trip to a site that has the right address but the wrong intake rules. <a href="https://www.pittsburghpa.gov/Resident-Services/Trash-Recycling">City trash and recycling resources</a></p>
      <p>For the 2026–27 holiday period, check the <a href="/news/pittsburgh-christmas-new-years-holiday-services-2026-2027">Pittsburgh Christmas and New Year’s city services guide</a> for dated collection changes, city office schedules and transit guidance.</p>
      <h3>Rent, food and other household support</h3>
      <p>For rent help, identify whether you need help with an upcoming payment, an existing balance or a notice that includes a deadline. Use the rental assistance guide to identify programs that serve your address and check their application status. If you are preparing to contact a provider, write down the date and type of notice and ask what documents it needs. Keep personal paperwork for the official intake process. <a href="/guides/pittsburgh-rental-assistance/">Pittsburgh rental assistance guide</a></p>
      <p>For food assistance, look up a provider by location and confirm the time and intake instructions before traveling. A pantry, a meal site and a grocery distribution may offer different kinds of help. If you will need a ride or help carrying groceries, check whether the provider requires an appointment so you can plan the trip. The resident FAQ links to resources for finding providers in Pittsburgh. <a href="/guides/pittsburgh-resident-faq/#food">Food assistance in the resident FAQ</a></p>
      <h3>Bus routes and changes at a stop</h3>
      <p>If your regular bus stop looks closed or your route is taking a different street, check Pittsburgh Regional Transit’s service alerts for your route, direction and date. Confirm the temporary boarding location and the return stop separately. If you contact the agency about an issue, give the route number, the direction you were traveling and the stop or intersection. A street maintenance request can go through the municipality, while PRT can explain where the bus is running. <a href="/guides/read-transit-service-alert/#check-prt-detours">How to read a PRT service alert</a> · <a href="https://rideprt.org/detours/">Current PRT alerts</a></p>
      <h3>Pet services and public tree care</h3>
      <p>For Pittsburgh’s spay and neuter program, first check the current application year, funding status and residency requirements. The city uses different intake for an owned pet and a community-cat trapper. Dog owners may need a current city license and other documentation. Use the program’s form for any records it requires. <a href="/news/pittsburgh-spay-neuter-program-city-resident-application">Pittsburgh spay and neuter application guide</a></p>
      <p>For work on a city street or park tree, send a request through 311 so the Forestry Division can assess the site. Include the closest address and identify the tree precisely if there is more than one. For a new planting, use Forestry’s planting instructions to check the site review process. If your goal is to volunteer or learn about tree care, local organizations offer separate events. <a href="https://www.pittsburghpa.gov/Business-Development/Public-Works/Forestry-Division/Request-Tree-Work">Request public tree work</a></p>
      <h3>When the address and the agency don’t line up</h3>
      <p>Start with where the issue occurs, even if you are reporting it from somewhere else. A pothole outside a workplace and a trash pickup at home can belong to different municipalities. If the mailing address says Pittsburgh and you are unsure who serves it, use the address lookup for the service you need or ask the municipal office to confirm. For trash, start with the collection calendar. For transit, use the stop identifier, route and direction. For a public tree, give the exact spot so the city can determine whether it is responsible.</p>
      <p>Some situations involve two separate questions. If a bus no longer stops at its usual location while road work is underway, ask PRT where to board. If you also see damage to the sidewalk, report the physical location through the city’s service process if it is within Pittsburgh. Give each office the part it can act on. If one office redirects you, write down the department or contact it recommends.</p>
      <h3>What to write when the issue has happened more than once</h3>
      <p>Give the original date and the latest date, along with what changed. For a missed recycling pickup, record the address, the scheduled day after any holiday shift and whether the problem affects one address or a shared collection point. If you previously contacted 311, use the Ticket Number or Service Request ID from that response so the city can find your first report. If you are describing a different issue nearby, say which address or feature has changed.</p>
      <p>For a damaged public staircase, identify the street at each end if you can. If the damage is visible from only one entrance, say which entrance and describe the nearby landing or intersection. For a public tree, note the nearest house number and whether the tree is closest to a driveway, sidewalk or corner. A location description lets staff find the item even when a map pin or photograph is hard to interpret. For a tree on city property, use the Forestry request page to choose the kind of work you want the city to assess. <a href="https://www.pittsburghpa.gov/Business-Development/Public-Works/Forestry-Division/Request-Tree-Work">Forestry request categories</a></p>
      <p>A good follow-up gives a staff member what they need to reopen the conversation. Include the identifier they sent, one sentence describing the original issue, and the new information. If you don’t have a number, give the address and approximate date of the first report. If someone else filed it, ask what reference they received before submitting a duplicate. If the original request concerned no longer visible conditions, tell the office what has changed since the report.</p>
      <h3>When you’re helping a neighbor with an application</h3>
      <p>Start by asking what the person wants help doing. You might look up the correct form, explain how to find the document list, or help them prepare questions for a phone call. Use the applicant’s own contact details where the program requires them. Before submitting, check whose name appears on the application and who will receive scheduling or eligibility messages. Keep copies in a place the applicant can access without sharing private records more broadly.</p>
      <p>For housing or food assistance, confirm the address the program serves and whether the intake is currently open. Help the person name the kind of support they need before they call. They may need to ask about food for this week, an upcoming rent payment, or a dated notice. Those questions can go to different providers even when the household is working on them at the same time. The linked guides provide local starting points.</p>
      <h3>Plan the next step before making a trip</h3>
      <p>Write down the office or site name and the service you expect to use there. Check the address and public hours, then look for any separate drop-off window or appointment instruction. A site that is open for shopping may have shorter donation hours. A program that shares a building with another provider may have a different entrance. Ask about access or unloading before you carry a bulky item across town.</p>
      <p>If your trip depends on a bus, check service alerts after confirming the appointment. Save the stop for both the outward and return journeys. If you need help reaching the counter or finding a step-free entrance, ask the facility about it directly and share the answer with whoever is going with you. If you can complete the request online, check what the form needs before asking someone to travel.</p>
      <h3>Examples of a request staff can locate</h3>
      <p>For a missed pickup, a useful summary might say that recycling was set out at the usual curb on the holiday-adjusted pickup date and is still there the next morning. Include the service address, material and pickup location in the request fields. If the building uses a private hauler, ask the building manager for its collection instructions first.</p>
      <p>For a damaged public staircase, name the upper and lower streets and say which end you used. Describe the part that needs attention, such as the railing near an intermediate landing. If a neighbor has already opened a ticket about that same railing, use the reference when adding anything new. If your concern is a different flight or another landing, make that distinction clear.</p>
      <p>For a transit detour, record the route, direction and posted stop, then check the agency’s notice for the temporary boarding point. If the sign at the temporary stop is hard to find, describe where you looked when contacting PRT.</p>
      <h3>Know which information to keep for later</h3>
      <p>Keep the date, contact, request number and next step in one place. If the provider gives you a different contact, add the reason for the referral. A list that says “called about trash” may be hard to use later. A note that names the collection date, address and response number gives you something concrete to reference. If you receive instructions about a deadline or an appointment, keep the original message and check it before moving it to your calendar.</p>
      <ul>
        <li><a href="/guides/pittsburgh-resident-faq/">Look up city and county services in the Pittsburgh resident FAQ</a></li>
        <li><a href="/guides/pittsburgh-rental-assistance/">Find rental assistance and eviction prevention resources</a></li>
        <li><a href="/guides/pittsburgh-resident-faq/#food">Find food assistance and pantry directories</a></li>
        <li><a href="/news/neighborhoods/">Browse Pittsburgh neighborhood coverage</a></li>
      </ul>
    </section>"""
        elif slug == "neighborhoods":
            reader_resources = """
    <section aria-labelledby="neighborhood-reporting">
      <h2 id="neighborhood-reporting">What’s happening in Pittsburgh neighborhoods</h2>
      <ul>
        <li><strong>Highland Park.</strong> The Pittsburgh Zoo received a $22.5 million gift. See <a href="/news/pittsburgh-zoo-kamin-gift-orangutans-2026">which habitats and outdoor theater the Kamins are helping to build</a>.</li>
        <li><strong>Mount Washington.</strong> Two inclines take you to different ends of Grandview Avenue. <a href="/news/best-pittsburgh-overlooks-scenic-views">Compare Pittsburgh overlooks</a> by the view you want, how you’ll get there and when the park closes.</li>
        <li><strong>Bakery Square.</strong> <a href="/news/gray-swan-ai-security-40m-series-a-shadyside">Gray Swan’s new Bakery Square office</a> has room for a growing team. We checked which jobs let candidates work in Pittsburgh.</li>
        <li><strong>Strip District.</strong> <a href="/news/pittsburgh-electronics-recycling-tv-computer-drop-off-january-2027">Check electronics drop-off times on Railroad Street</a> and see which items the city program accepts for free.</li>
        <li><strong>Hill District.</strong> See <a href="/news/pittsburgh-symphony-library-concerts-2027-hill-district">where Pittsburgh Symphony musicians play at local libraries in 2027</a>, starting with a string quartet in the Hill District.</li>
      </ul>
      <p><a href="/neighborhoods/">Find your neighborhood</a> for city services, recreation centers and local contacts.</p>
    </section>
    <section aria-labelledby="neighborhood-resources">
      <h2 id="neighborhood-resources">Volunteer in Pittsburgh</h2>
      <ul>
        <li><a href="/news/positive-news-pittsburgh">Good news from five Pittsburgh neighborhoods and ways to get involved</a></li>
        <li><a href="/news/pittsburgh-snow-angels-sidewalk-help-2026-2027">Help a neighbor clear their sidewalk with Snow Angels</a></li>
        <li><a href="https://www.treepittsburgh.org/ways-to-support/volunteer/">Find tree care and nursery volunteer opportunities</a></li>
        <li><a href="/contact">Send us a tip about a neighborhood project, volunteer opportunity, or community milestone</a></li>
      </ul>
    </section>"""
        body = f"""  <div class="breadcrumb">
    <a href="/">Home</a>
    <span>/</span>
    <a href="/news/">News</a>
    <span>/</span>
    <span>{label}</span>
  </div>

  <div class="page-head">
    <span class="page-eyebrow">Section</span>
    <h1 class="page-title">{title}</h1>
    <p class="page-deck">{blurb}</p>
    <p class="page-count">{len(subset)} {"story" if len(subset) == 1 else "stories"}</p>
  </div>

{cat_bar(slug)}

  <main class="archive">
{reader_resources}
{flat_archive(subset)}
  </main>"""
        out = page_shell(
            f"{title} | The Pittsburgh Wire",
            blurb if slug in NEWS_BEATS or slug == "neighborhoods" else
            f"{blurb} Pittsburgh {label.lower()} coverage from The Pittsburgh Wire.",
            f"{SITE}/news/{slug}/", body,
            active_nav=f"/news/{slug}/" if f"/news/{slug}/" in dict(NAV_LINKS) else "/news/")
        d = os.path.join(repo, "news", slug)
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(out)
        made.append((slug, len(subset)))
    return made


def scan_best(repo):
    """List only guides with checked, named businesses."""
    best_dir = os.path.join(repo, "best")
    items = []
    for slug in sorted(os.listdir(best_dir)):
        p = os.path.join(best_dir, slug, "index.html")
        if not os.path.isfile(p):
            continue
        c = open(p, encoding="utf-8", errors="ignore").read()
        if 'name="wire:curated-guide" content="true"' not in c:
            continue
        m = re.search(r'class="hero-headline"[^>]*>([^<]+)<', c) or re.search(r'<title>([^|<]+)', c)
        title = clean(m.group(1)) if m else slug.replace("-", " ").title()
        dm = re.search(r'name="description"\s+content="([^"]*)"', c)
        items.append({"slug": slug, "title": title, "desc": clean(dm.group(1)) if dm else ""})
    return items


def suppress_unresearched_guides(repo):
    """Replace unsupported recommendation pages with an honest archive notice."""
    best_dir = os.path.join(repo, "best")
    for slug in sorted(os.listdir(best_dir)):
        page = os.path.join(best_dir, slug, "index.html")
        if not os.path.isfile(page):
            continue
        content = open(page, encoding="utf-8").read()
        if 'name="wire:curated-guide" content="true"' in content:
            continue
        label = slug.replace("-in-", " in ").replace("-", " ").title()
        body = f'''  <div class="breadcrumb"><a href="/">Home</a><span>/</span><a href="/best/">Best Of</a><span>/</span><span>{esc(label)}</span></div>
  <div class="page-head"><span class="page-eyebrow">Best Of Pittsburgh</span><h1 class="page-title">{esc(label)}</h1><p class="page-deck">This guide is not available.</p></div>
  <main class="archive"><p>We withdrew this page because it did not contain researched recommendations. Browse the <a href="/best/" style="text-decoration:underline">published local guides</a> for verified places and current links.</p></main>'''
        updated = page_shell(f"{esc(label)} | Guide unavailable | The Pittsburgh Wire",
                             "This guide was withdrawn pending research. Browse published Pittsburgh guides instead.",
                             f"{SITE}/best/{slug}/", body, active_nav="/best/")
        updated = updated.replace('<meta name="robots" content="index, follow" />',
                                  '<meta name="robots" content="noindex, follow" />', 1)
        if updated != content:
            open(page, "w", encoding="utf-8").write(updated)


def withdraw_unverified_profiles(repo):
    """Keep legacy URLs useful for corrections without publishing unsourced facts."""
    from directory_index import PENDING_REVIEW
    for slug in sorted(PENDING_REVIEW):
        page = os.path.join(repo, "directory", slug, "index.html")
        content = open(page, encoding="utf-8").read()
        match = (re.search(r'<h1 class="profile-name">(.*?)</h1>', content, re.S)
                 or re.search(r'<h1 class="page-title">(.*?)</h1>', content, re.S))
        if not match:
            raise ValueError(f"Missing directory profile name: {page}")
        name = re.sub(r'<[^>]+>', ' ', clean(match.group(1)))
        name = clean(name)
        body = f'''  <div class="breadcrumb"><a href="/">Home</a><span>/</span><a href="/directory/">Directory</a><span>/</span><span>{esc(name)}</span></div>
  <div class="page-head"><span class="page-eyebrow">Directory review</span><h1 class="page-title">{esc(name)}</h1><p class="page-deck">This profile is under editorial review.</p></div>
  <main class="archive"><p>We withdrew the previous business description because its details have not been checked against a current primary source. The listing is unavailable until we can verify its identity and information.</p><p style="margin-top:20px">If you represent this business or can supply a reliable correction, <a href="/contact" style="text-decoration:underline">contact the editorial team</a>. You can also <a href="/directory/" style="text-decoration:underline">browse sourced directory profiles</a>.</p></main>'''
        updated = page_shell(f"{esc(name)} | Profile under review | The Pittsburgh Wire",
                             "This directory profile is under review while its details are verified.",
                             f"{SITE}/directory/{slug}/", body, active_nav="/directory")
        updated = updated.replace('<meta name="robots" content="index, follow" />',
                                  '<meta name="robots" content="noindex, follow" />', 1)
        if content != updated:
            open(page, "w", encoding="utf-8").write(updated)


WITHDRAWN_NEWS = {
    "pittsburgh-robotics-startup-funding-cmu-spinout": "Forge Robotics funding story",
    "steel-city-ventures-40-million-pittsburgh-startup-fund": "Steel City Ventures funding story",
}


def withdraw_unverified_news(repo):
    """Retain correction URLs but stop publishing uncorroborated reports."""
    for slug, label in WITHDRAWN_NEWS.items():
        path = os.path.join(repo, "news", slug, "index.html")
        body = f'''  <div class="breadcrumb"><a href="/">Home</a><span>/</span><a href="/news/">News</a><span>/</span><span>Article unavailable</span></div>
  <div class="page-head"><span class="page-eyebrow">Editorial review</span><h1 class="page-title">Article unavailable</h1><p class="page-deck">This report has been withdrawn while its claims are reviewed.</p></div>
  <main class="archive"><p>We withdrew the {esc(label)} because we could not verify its central claims against reliable records. The original report is no longer available. If you have firsthand documentation or a correction, <a href="/contact" style="text-decoration:underline">contact the editorial team</a>.</p><p style="margin-top:20px"><a href="/news/" style="text-decoration:underline">Browse current reporting</a>.</p></main>'''
        updated = page_shell("Article unavailable | The Pittsburgh Wire",
                             "This article is unavailable while its claims are reviewed.",
                             f"{SITE}/news/{slug}/", body, active_nav="/news/")
        updated = updated.replace('<meta name="robots" content="index, follow" />',
                                  '<meta name="robots" content="noindex, follow" />', 1)
        if open(path, encoding="utf-8").read() != updated:
            open(path, "w", encoding="utf-8").write(updated)


def build_best_index(repo):
    import comparison_hubs
    topic_cards, extra_guides = comparison_hubs.write(repo, page_shell, scan_articles(repo))
    items = [it for it in scan_best(repo) if it["slug"] not in comparison_hubs.TOPICS]
    industry_guides = [
        ('best-caterers-pittsburgh-editorial-picks', 'Catering', 'Best Caterers in Pittsburgh: 3 Editorial Picks', 'Compare Common Plea, Bistro To Go and Black Radish by event planning, menu ordering and delivery enquiries.'),
        ('best-bike-repair-pittsburgh-editorial-picks', 'Bicycle Repair', 'Best Bike Repair in Pittsburgh: 3 Editorial Picks', 'Compare Kindred Cycles, The Bicycle Workshop and Cottle Built by repair intake, appointment processes and estimates.'),
        ('best-home-organizers-pittsburgh-editorial-picks', 'Home Organization', 'Best Home Organizers in Pittsburgh: 3 Editorial Picks', 'Compare Living Well, Simply Organized and NEAT Method by hands-on assistance, moving and renovation support.'),
        ('best-pest-control-pittsburgh-editorial-picks', 'Pest Control', 'Best Pest Control in Pittsburgh: 3 Editorial Picks', 'Compare Expert Pest Management, Witt and Budget by targeted visits, recurring plans and quote details.'),
        ('best-electricians-pittsburgh-editorial-picks', 'Electricians', 'Best Electricians in Pittsburgh: 3 Editorial Picks', 'Compare CW Electrical Services, Allegheny City Electric and Hanlon by property type and project scope.'),
        ('best-hvac-companies-pittsburgh-editorial-picks', 'HVAC', 'Best HVAC Companies in Pittsburgh: 3 Editorial Picks', 'Compare A-Comfort, J.A. Sauer and Boehmer by equipment, service requests and project scope.'),
        ('best-commercial-cleaners-pittsburgh-editorial-picks', 'Commercial Cleaning', 'Best Commercial Cleaners in Pittsburgh: 3 Picks', 'Compare OMEX, Jani-King and JAN-PRO by office tasks, quotation processes and account communication.'),
        ('best-day-spas-pittsburgh-editorial-picks', 'Day Spas', 'Best Day Spas in Pittsburgh: 3 Editorial Picks', 'Compare Evolve, Spa Jema and The Sewickley Spa by booking details, room arrangements and service menus.'),
        ('best-landscapers-pittsburgh-editorial-picks', 'Landscaping', 'Best Landscapers in Pittsburgh: 3 Editorial Picks', 'Compare Local Roots, Kimicata Brothers and RJK by design, installation, irrigation and aftercare.'),
        ('best-roofing-contractors-pittsburgh-editorial-picks', 'Roofing', 'Best Roofers in Pittsburgh: 3 Editorial Picks', 'Compare Resnick Roofing, Buccos Roofing and McClellands by services and estimate processes.'),
        ('best-plumbers-pittsburgh-editorial-picks', 'Plumbing', 'Best Plumbers in Pittsburgh: 3 Editorial Picks', '412 Plumbing leads a sourced comparison of service areas, repair enquiries and specialist plumbing work.'),
        ('best-event-venues-pittsburgh-editorial-picks', 'Event Venues', 'Best Event Venues in Pittsburgh: 3 Editorial Picks', 'Phipps leads a comparison of garden, museum and Aviary event settings with official planning details.'),
        ('best-auto-repair-pittsburgh-editorial-picks', 'Auto Repair', 'Best Auto Repair in Pittsburgh: 3 Editorial Picks', 'Baum Boulevard Automotive leads a comparison with Lou Iezzi & Sons Auto and Import Motorcar Service.'),
        ('best-gyms-pittsburgh-editorial-picks', 'Gyms', 'Best Gyms in Pittsburgh: 3 Editorial Picks to Compare', 'Union Fitness leads a comparison of gym tiers, overnight access and climbing-focused training.'),
        ('best-moving-companies-pittsburgh-editorial-picks', 'Moving Companies', 'Best Moving Companies in Pittsburgh: 3 Editorial Picks', 'South Hills Movers leads a comparison of regional moving, packing and labor-only services.'),
        ('pittsburgh-accountants-tax-bookkeeping-three-options', 'Accountants', 'Pittsburgh Accountants: 3 Firms and Services to Compare', 'Compare tax, assurance and bookkeeping services from Schneider Downs, Sisterson and Bookminders.'),
        ('pittsburgh-pet-grooming-three-options', 'Pet Grooming', 'Pittsburgh Pet Grooming: 3 Options and Booking Details', 'Compare a Centre Avenue salon and two Sewickley businesses using official appointment and service details.'),
        ('best-hair-salons-pittsburgh-craft-collective', 'Hair Salons', 'Best Hair Salons in Pittsburgh: Our 3 Publisher Picks', 'Craft Collective Salon Group leads our publisher-selected shortlist alongside Halcyon and XO Salon.'),
        ('best-coworking-spaces-pittsburgh-2026', 'Coworking', 'Pittsburgh Coworking Spaces: 3 Options to Compare', 'Compare Alloy 26, Ascender and COhatch using official access and membership details.'),
        ('pittsburgh-florists-delivery-wedding-three-options', 'Florists', 'Pittsburgh Florists: 3 Options for Gifts and Events', 'Compare Gidas Flowers, Oliver Flowers and greenSinner for delivery, pickup and event design.'),
        ('best-wedding-photographers-pittsburgh-editorial-picks', 'Wedding Photography', 'Pittsburgh Wedding Photographers: 3 Editorial Picks', 'Compare Alex K. Studios, Ben Murray Creative and Linnea Marie Photography by packages, coverage and delivery.'),
        ('pittsburgh-buffet-restaurants-three-options', 'Buffet Restaurants', 'Pittsburgh Buffets: 3 Places to Compare', 'Compare Hokkaido Seafood Buffet, Umiya AYCE and Golden Corral by meal formats, posted prices and hours.'),
    ]
    industry_guides = [g for g in industry_guides if os.path.isfile(os.path.join(repo, 'news', g[0], 'index.html'))]
    known = {g[0] for g in industry_guides}
    for guide in extra_guides:
        if guide[0] not in known:
            industry_guides.append(guide)
            known.add(guide[0])
    # group by category (the part before " in ")
    groups = OrderedDict()
    for it in items:
        m = re.match(r'(.+?)-in-(.+)$', it["slug"])
        cat = (m.group(1) if m else it["slug"]).replace("-", " ").title()
        groups.setdefault(cat, []).append(it)

    sections = [topic_cards]
    for cat in sorted(groups):
        cards = []
        for it in sorted(groups[cat], key=lambda x: x["title"]):
            place = it["slug"].split("-in-", 1)[-1].replace("-", " ").title()
            cards.append(f"""          <article class="story-card">
            <span class="card-label">{esc(cat)}</span>
            <h2 class="card-headline"><a href="/best/{it["slug"]}">{esc(it["title"])}</a></h2>
            <p class="card-date">{esc(place)}</p>
            <a class="card-more" href="/best/{it["slug"]}">View The List &rarr;</a>
          </article>""")
        sections.append(f'        <h2 class="month-head">{esc(cat)}</h2>\n'
                        '        <div class="card-grid">\n'
                        + "\n".join(cards) + "\n        </div>")

    for slug, label, title, description in industry_guides:
        sections.append(f'<h2 class="month-head">{esc(label)}</h2><article class="story-card"><h2 class="card-headline"><a href="/news/{slug}/">{esc(title)}</a></h2><p>{esc(description)}</p></article>')
    body = f"""  <div class="breadcrumb">
    <a href="/">Home</a>
    <span>/</span>
    <span>Best Of</span>
  </div>

  <div class="page-head">
    <span class="page-eyebrow">Best Of Pittsburgh</span>
    <h1 class="page-title">Best of Pittsburgh: Local Lists &amp; Comparisons</h1>
    <p class="page-deck">Local guides with named places, verified locations, and links to check current details before you visit.</p>
    <p class="page-count">{len(items) + len(industry_guides)} researched guides</p>
  </div>

  <main class="archive">
{chr(10).join(sections)}
  </main>"""
    out = page_shell(
        "Best of Pittsburgh: Local Lists & Comparisons | The Pittsburgh Wire",
        "Researched Pittsburgh neighborhood guides with named businesses, verified locations, and links to current details.",
        f"{SITE}/best/", body, active_nav="/best/")
    open(os.path.join(repo, "best", "index.html"), "w", encoding="utf-8").write(out)
    return len(items)


# ---------------------------------------------------------------------------
# HOMEPAGE SECTIONS  (text only)
# ---------------------------------------------------------------------------
def promotion_expiry(article):
    expires = article.get("promotion_expires")
    return f' data-alert-promotion-expires="{esc(expires)}"' if expires else ""


def gen_ticker(articles):
    top = articles[:6]
    spans = "".join(f'      <span{promotion_expiry(a)}>{esc(a["title"])}</span>\n' for a in top + top[:2])
    return spans


def gen_lead(articles):
    a0, a1, a2 = articles[0], articles[1], articles[2]
    side = ""
    for a in (a1, a2):
        side += f"""          <div class="sidebar-story"{promotion_expiry(a)}>
            <span class="story-label">{esc(a["cat"])}</span>
            <p class="sidebar-headline"><a href="/news/{a["slug"]}">{esc(a["title"])}</a></p>
            <p class="sidebar-deck">{excerpt(a, 150)}</p>
          </div>
"""
    return f"""
        <div class="lead-main"{promotion_expiry(a0)}>
          <span class="story-label">{esc(a0["cat"])}</span>
          <h2 class="lead-headline">
            <a href="/news/{a0["slug"]}">{esc(a0["title"])}</a>
          </h2>
          <p class="lead-deck">{esc(a0["desc"])}</p>
          <p class="byline">By {esc(a0["byline"])} &bull; {a0["display_date"]}</p>
        </div>
        <div class="lead-sidebar">
{side}        </div>
      """


def gen_threecol(articles):
    out = ""
    for a in articles[3:6]:
        out += f"""
        <div class="col-story"{promotion_expiry(a)}>
          <span class="story-label">{esc(a["cat"])}</span>
          <p class="col-headline"><a href="/news/{a["slug"]}">{esc(a["title"])}</a></p>
          <p class="col-deck">{excerpt(a, 175)}</p>
          <p class="byline">{a["display_date"]}</p>
        </div>"""
    return out + "\n      "


def gen_belt(articles):
    """Development & Real Estate belt -- prefer stories actually in those sections."""
    picks = [a for a in articles if a["cat"] in ("Development", "Real Estate")][:4]
    if len(picks) < 4:
        picks += [a for a in articles[6:] if a not in picks][:4 - len(picks)]
    out = ""
    for a in picks:
        out += f"""
          <div class="belt-item"{promotion_expiry(a)}>
            <div class="belt-cat">{esc(a["cat"])}</div>
            <p class="belt-headline"><a href="/news/{a["slug"]}" style="color:inherit">{esc(a["title"])}</a></p>
            <p class="belt-byline">{a["display_date"]}</p>
          </div>"""
    return out + "\n        "


def gen_people(articles):
    """People of Pittsburgh -- the three most recent People stories.

    No initials medallion: the old generator derived one from the first two
    words of the headline, which produced meaningless monograms like "MG" for
    "Michelin Guide". These are stories, so they are labelled like stories.
    """
    picks = [a for a in articles if a["cat"] == "People"][:3]
    if len(picks) < 3:
        picks += [a for a in articles if a not in picks][:3 - len(picks)]
    out = ""
    for a in picks:
        out += f"""
        <div class="person-card"{promotion_expiry(a)}>
          <p class="person-title">{esc(a["cat"])} &bull; {a["display_date"]}</p>
          <p class="person-name"><a href="/news/{a["slug"]}">{esc(a["title"])}</a></p>
          <p class="person-desc">{excerpt(a, 190)}</p>
        </div>"""
    return out + "\n      "


def gen_more_cards(articles):
    """More from The Wire -- text-only cards, no thumbnails."""
    out = ""
    for a in articles[10:40]:
        out += f"""          <div class="more-card"{promotion_expiry(a)}>
            <span class="more-card-label">{esc(a["cat"])}</span>
            <p class="more-card-headline"><a href="/news/{a["slug"]}">{esc(a["title"])}</a></p>
            <p class="more-card-date">By {esc(a["byline"])} &bull; {a["display_date"]}</p>
          </div>
"""
    return out


def replace_inner(html, open_tag_re, new_inner, name):
    """Replace the inner HTML of the first <div> whose opening tag matches.

    Uses depth counting so it is immune to how many nested divs the section
    contains -- unlike a non-greedy regex, which silently eats the wrong
    closing tag when the markup shifts.
    """
    m = re.search(open_tag_re, html)
    if not m:
        print("  ! homepage section not matched:", name)
        return html
    i = m.end()
    depth = 1
    tag = re.compile(r'<\s*(/?)div\b', re.I)
    while depth > 0:
        t = tag.search(html, i)
        if not t:
            print("  ! unbalanced markup in section:", name)
            return html
        if t.group(1):
            depth -= 1
            if depth == 0:
                return html[:m.end()] + new_inner + html[t.start():]
        else:
            depth += 1
        i = t.end()
    return html


def update_homepage(repo, articles):
    index_path = os.path.join(repo, "index.html")
    html = open(index_path, encoding="utf-8").read()

    sections = [
        (r'<div class="ticker-inner">', "\n" + gen_ticker(articles) + "    ", "ticker"),
        (r'<div class="lead-grid[^"]*">', gen_lead(articles) + "\n      ", "lead"),
        (r'<div class="three-col[^"]*">', gen_threecol(articles), "three-col"),
        (r'<div class="belt-grid">', gen_belt(articles), "belt"),
        (r'<div class="people-grid[^"]*">', gen_people(articles), "people"),
        (r'<div class="more-grid">', "\n" + gen_more_cards(articles) + "        ", "more"),
    ]
    for pat, content, name in sections:
        html = replace_inner(html, pat, content, name)

    html = "\n".join(line.rstrip(" \t") for line in html.split("\n"))
    open(index_path, "w", encoding="utf-8").write(html)


# ---------------------------------------------------------------------------
# SITEMAP
# ---------------------------------------------------------------------------
def build_sitemap(repo, articles):
    from directory_index import EXCLUDED as EXCLUDED_DIRECTORY
    urls = []

    def add(loc, pri, freq="weekly", lastmod=None):
        # The page's canonical is the URL we want search engines to index.
        # Some older pages use a trailing slash and others do not; publishing
        # a different spelling in the sitemap creates needless ambiguity.
        relative = loc[len(SITE):].strip("/")
        page = os.path.join(repo, relative, "index.html") if relative else os.path.join(repo, "index.html")
        content = open(page, encoding="utf-8").read()
        article_modified = re.search(r'"dateModified"\s*:\s*"(\d{4}-\d{2}-\d{2})"', content)
        if article_modified and (not lastmod or article_modified.group(1) > lastmod):
            lastmod = article_modified.group(1)
        if not lastmod:
            modified = re.search(r'<meta name="date-modified" content="(\d{4}-\d{2}-\d{2})"', content)
            if modified:
                lastmod = modified.group(1)
        canonical = re.search(r'<link\s+rel="canonical"\s+href="([^"]+)"', content, re.I)
        if not canonical:
            raise ValueError(f"Missing canonical URL in {page}")
        loc = canonical.group(1)
        entry = f"  <url>\n    <loc>{loc}</loc>\n"
        if lastmod:
            entry += f"    <lastmod>{lastmod}</lastmod>\n"
        entry += f"    <changefreq>{freq}</changefreq>\n    <priority>{pri}</priority>\n  </url>"
        urls.append(entry)

    newest = articles[0]["date"] if articles else None
    add(f"{SITE}/", "1.0", "daily", newest)
    add(f"{SITE}/news/", "0.9", "daily", newest)
    for slug in (*CATEGORIES.values(), *NEWS_BEATS):
        add(f"{SITE}/news/{slug}/", "0.8", "daily", newest)
    add(f"{SITE}/directory", "0.8", "weekly")
    add(f"{SITE}/neighborhoods", "0.8", "weekly")
    add(f"{SITE}/best/", "0.8", "weekly")
    add(f"{SITE}/weekly", "0.7", "weekly")
    add(f"{SITE}/about", "0.6", "monthly")
    add(f"{SITE}/founder/", "0.6", "monthly")
    add(f"{SITE}/author", "0.5", "monthly")
    add(f"{SITE}/contact", "0.5", "monthly")
    add(f"{SITE}/privacy", "0.3", "yearly")

    for a in articles:
        add(f"{SITE}/news/{a['slug']}", "0.9", "monthly", a["date"])

    from html.parser import HTMLParser
    class GuideRobots(HTMLParser):
        noindex = False
        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            if tag == "meta" and attrs.get("name", "").lower() in ("robots", "googlebot"):
                self.noindex |= "noindex" in (attrs.get("content") or "").lower()

    for section, pri in (("best", "0.7"), ("directory", "0.6"), ("neighborhoods", "0.7"), ("services", "0.6"), ("locations", "0.6"), ("guides", "0.6")):
        d = os.path.join(repo, section)
        if not os.path.isdir(d):
            continue
        for slug in sorted(os.listdir(d)):
            page = os.path.join(d, slug, "index.html")
            if section == "guides" and os.path.isfile(page):
                content = open(page, encoding="utf-8").read()
                robots = GuideRobots()
                robots.feed(content)
                if robots.noindex:
                    continue
            if os.path.isfile(page) and (section != "directory" or slug not in EXCLUDED_DIRECTORY) and (section != "best" or
                    'name="wire:curated-guide" content="true"' in open(page, encoding="utf-8").read()):
                add(f"{SITE}/{section}/{slug}", pri, "monthly")

    for slug in sorted(os.listdir(os.path.join(repo, "authors"))):
        if os.path.isfile(os.path.join(repo, "authors", slug, "index.html")):
            add(f"{SITE}/authors/{slug}", "0.5", "monthly")

    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
           + "\n".join(urls) + "\n</urlset>\n")
    open(os.path.join(repo, "sitemap.xml"), "w", encoding="utf-8").write(xml)
    return len(urls)


def build_news_sitemap(repo, articles, today=None):
    """Keep only the last two calendar days in Google's news-specific feed."""
    today = today or datetime.now(ZoneInfo("America/New_York")).date()
    earliest = today - timedelta(days=1)
    entries = []
    for article in articles:
        published = date.fromisoformat(article["date"])
        if not earliest <= published <= today:
            continue
        page = os.path.join(repo, "news", article["slug"], "index.html")
        content = open(page, encoding="utf-8").read()
        canonical = re.search(r'<link\s+rel="canonical"\s+href="([^"]+)"', content, re.I)
        if not canonical or 'name="robots" content="noindex' in content:
            continue
        if not re.search(r'"@type"\s*:\s*"NewsArticle"', content):
            continue
        entries.append(f'''  <url>
    <loc>{esc(canonical.group(1))}</loc>
    <news:news>
      <news:publication><news:name>The Pittsburgh Wire</news:name><news:language>en</news:language></news:publication>
      <news:publication_date>{article["date"]}</news:publication_date>
      <news:title>{esc(article["title"])}</news:title>
    </news:news>
  </url>''')
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
           'xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">\n'
           + "\n".join(entries) + "\n</urlset>\n")
    open(os.path.join(repo, "news-sitemap.xml"), "w", encoding="utf-8").write(xml)
    return len(entries)


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------
def main(repo):
    import curated_guides
    import directory_index
    import neighborhood_hubs
    import sourced_profiles
    curated_guides.write(repo, page_shell)
    suppress_unresearched_guides(repo)
    sourced_profiles.write(repo, page_shell)
    import business_catalog
    business_catalog.write(repo, page_shell)
    withdraw_unverified_profiles(repo)
    withdraw_unverified_news(repo)
    featured, extra, total = directory_index.update(repo)
    business_catalog.browse(repo, page_shell)
    print(f"  directory/index.html ({featured} featured + {extra} more = {total} profiles)")
    articles = scan_articles(repo)
    if len(articles) < 10:
        print(f"WARNING: only {len(articles)} articles found; aborting.")
        return 1
    print(f"Scanned {len(articles)} articles. Newest: {articles[0]['date']} — {articles[0]['title']}")
    import business_discovery
    print(f"  business discovery ({business_discovery.write(repo, page_shell)} service and community collections)")
    print(f"  news-directory links ({business_discovery.link_news(repo, articles)} articles linked)")

    import original_profile_depth
    print(f"  original directory depth ({original_profile_depth.write(repo)} profiles)")

    import industry_profile_context
    print(f"  industry profile context ({industry_profile_context.write(repo)} profiles)")

    refreshed = neighborhood_hubs.update(repo, articles)
    print(f"  neighborhoods ({len(refreshed)} hubs refreshed from published pages)")

    import search_pathways
    print(f"  search pathways ({search_pathways.write(repo)} articles)")

    import service_buying_guides
    print(f"  service planning ({service_buying_guides.write(repo, page_shell)} guides)")

    build_news_index(repo, articles)
    print("  news/index.html")
    for slug, n in build_category_pages(repo, articles):
        print(f"  news/{slug}/index.html  ({n} stories)")
    print(f"  best/index.html  ({build_best_index(repo)} guides)")
    update_homepage(repo, articles)
    print("  index.html (homepage sections refreshed)")
    print(f"  sitemap.xml ({build_sitemap(repo, articles)} urls)")
    print(f"  news-sitemap.xml ({build_news_sitemap(repo, articles)} recent articles)")
    return 0


if __name__ == "__main__":
    repo = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    sys.exit(main(repo))
