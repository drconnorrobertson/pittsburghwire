"""Publish a county directory and jurisdiction references from county GIS data."""
import json
import sys
from datetime import date, datetime
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from build_site import page_shell
from service_buying_guides import STYLE

SITE = "https://www.thepittsburghwire.com"
HUB = "/municipalities/"
COUNTY = "https://apps.alleghenycounty.us/website/"
BOUNDARIES = "https://data.wprdc.org/dataset/allegheny-county-municipal-boundaries"
ADDRESS = ("https://www.alleghenycounty.us/Government/Department-Directory/"
           "Information-Technology/Address-Management/Municipal-Information")
EXISTING = {"city-of-pittsburgh": "/neighborhoods#all-city-neighborhoods",
            "homestead-borough": "/neighborhoods/homestead/"}
MATCHED_NAMES = {
    "baldwin-borough": "baldwin-township",
    "baldwin-township": "baldwin-borough",
    "elizabeth-borough": "elizabeth-township",
    "elizabeth-township": "elizabeth-borough",
    "springdale-borough": "springdale-township",
    "springdale-township": "springdale-borough",
    "mount-oliver-borough": "/neighborhoods/mt-oliver/",
}


def link(url, label):
    return f'<a href="{escape(url, quote=True)}">{escape(label)}</a>'


def write(route, title, description, content):
    body = f'''<div class="breadcrumb">{link("/", "Home")}<span>/</span>{link(HUB, "Allegheny County municipalities")}</div>
<header class="page-head"><h1 class="page-title">{escape(title)}</h1><p class="page-deck">{escape(description)}</p></header>
<main class="archive"><article class="service-guide">{content}</article></main>'''
    page = page_shell(escape(title + " | The Pittsburgh Wire"), escape(description), SITE + route, body)
    path = ROOT / route.strip("/") / "index.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page.replace("</head>", STYLE + "</head>", 1))


def publish():
    items = json.loads((ROOT / "data/allegheny-municipalities.json").read_text())
    by_slug = {item["slug"]: item for item in items}
    if len(by_slug) != 130 or len({item["id"] for item in items}) != 130:
        raise ValueError("Expected 130 unique municipal records")
    guides = ROOT / "data/municipality-guides"
    routes = [HUB]
    directory = []
    for item in items:
        slug, name = item["slug"], item["name"]
        route = HUB + slug + "/"
        directory.append(f'<li>{link(route, name)}</li>')
        routes.append(route)
        edges = [link(HUB + adj + "/", by_slug[adj]["name"]) for adj in item["adjacent"]]
        profile = link(f'{COUNTY}MuniProfile.asp?muni={item["id"]}', f"Allegheny County profile for {name}")
        area = f'<p>County GIS reports a mapped area of {item["area"]:.2f} square miles.</p>' if item["area"] is not None else ""
        municipal_note = "<p>This municipality extends outside Allegheny County. Confirm the county for the exact address before using county-specific services.</p>" if slug in {"mcdonald-borough", "trafford-borough"} else ""
        similar = MATCHED_NAMES.get(slug)
        if similar and similar.startswith("/"):
            municipal_note += f'<p>Also see {link(similar, "the City of Pittsburgh’s Mt. Oliver neighborhood")}, which is a separate jurisdiction.</p>'
        elif similar:
            municipal_note += f'<p>Checking an address with the same place name? Compare it with {link(HUB + similar + "/", by_slug[similar]["name"])}.</p>'
        boundaries = '<section><h2>Municipal boundaries</h2>' + area
        if edges:
            boundaries += '<p>Allegheny County municipalities that share a mapped border include ' + ", ".join(edges) + '.</p>'
        boundaries += f'<p>{link(BOUNDARIES, "Open the county’s municipal GIS dataset")}.</p></section>'
        details = f'<section><h2>Find the right local office</h2><p>Start with the {profile}. For a property or service question, confirm the municipality by street address before contacting a local office. A postal city name can cover addresses in multiple municipalities.</p>{municipal_note}<p>{link(ADDRESS, "County address and municipality resources")}</p></section>'
        if slug == "sharpsburg-borough":
            walk = link("/news/sharpsburg-borough-bicentennial-walking-route",
                        "Walk Sharpsburg’s 1.83-mile Main and Canal route")
            details += f"<p>{walk} and learn what the borough’s bicentennial commemorated.</p>"
            mural = link("/news/free-things-to-do-pittsburgh-december-2026#sharpsburg-library-mural",
                         "Join the December 7 community mural session")
            details += f"<p>{mural} at Sharpsburg Neighborhood Organization.</p>"
        if slug == "baldwin-borough":
            park = link("/news/eagles-landing-riverfront-park-baldwin-borough-opens",
                        "Find the Eagle’s Landing Riverfront Park overlook")
            details += f"<p>{park} along the Three Rivers Heritage Trail and Great Allegheny Passage.</p>"
        if slug == "millvale-borough":
            lessons = link("/news/free-things-to-do-pittsburgh-december-2026#millvale-guitar-lessons",
                           "Find December’s free adult and tween guitar lessons")
            details += f"<p>{lessons} at Millvale Community Library.</p>"
        if slug == "wilkinsburg-borough":
            details += '<p>Road work coverage: <a href="/news/pittsburgh-i279-i579-lane-restrictions-november-30-december-4-2026#wilkinsburg-ramps">I-376 ramp work at Wilkinsburg in December 2026</a>.</p>'
        if slug in {"collier-township", "robinson-township"}:
            details += '<p>Road work coverage: <a href="/news/campbells-run-road-construction-robinson-collier-closures">Campbells Run Road lane restrictions and business access</a>.</p>'
        if slug == "ross-township":
            details += '<p>Road work coverage: <a href="/news/jacks-run-bridge-ross-replacement-detour-november-2026">Jacks Run Road closure and bridge replacement detour</a>.</p>'
        if slug in {"north-versailles-township", "east-pittsburgh-borough", "mckeesport", "port-vue-borough"}:
            details += '<p>Road work coverage: <a href="/news/allegheny-county-overhead-sign-inspections-november-30-2026">November 30, 2026 Mon Valley sign inspections</a>.</p>'
        if slug == "penn-hills-municipality":
            details += '<p>Family activities: <a href="/news/free-things-to-do-pittsburgh-december-2026#penn-hills-library-open-play">December 12 preschool open play at Penn Hills Library</a>. See the <a href="https://pennhills.librarycalendar.com/events/upcoming">library calendar</a> for upcoming programs.</p>'
            details += '<p>Local government: <a href="/news/penn-hills-2027-budget-hearings-property-tax-november-december-2026">2027 Penn Hills budget hearings and proposed property tax rate</a>.</p>'
            details += '<p>Road work coverage: <a href="/news/poketa-road-closure-penn-hills-detour-december-2026">Poketa Road emergency closure and detour</a>.</p>'
        if slug == "south-park-township":
            details += '<p>Park events: <a href="/news/north-south-park-holiday-skating-december-2026">December 13 holiday skating at South Park Ice Rink</a>.</p>'
        if slug == "churchill-borough":
            details += '<p>Road work coverage: <a href="/news/pittsburgh-i279-i579-lane-restrictions-november-30-december-4-2026#churchill-ramps">December 1–3 Parkway East ramp closures and detours</a>.</p>'
        if slug == "edgewood-borough":
            details += '<p>Road work coverage: <a href="/news/pittsburgh-i279-i579-lane-restrictions-november-30-december-4-2026#edgewood-avenue">Edgewood Avenue lane restrictions and PennDOT’s schedule</a>.</p>'
        if slug == "moon-township":
            details += '<p>For seasonal outings, see Moon Township’s <a href="https://www.moontwp.us/calendar.aspx">events calendar</a> and Pittsburgh Wire’s <a href="/news/free-things-to-do-pittsburgh-december-2026#moon-lights">Moon Lights Holiday Festival listing</a>.</p>'
        if slug == "sewickley-borough":
            details += '<p>Arts opportunities: <a href="/news/sweetwater-hart-family-emerging-artist-scholarship-2026">Sweetwater’s Hart Family Emerging Artist Scholarship for high school students</a>.</p>'
        if slug == "carnegie-borough":
            details += '<p>Transit coverage: <a href="/news/carnegie-station-prt-public-meeting-december-1-2026">PRT’s Carnegie Station and park-and-ride plans</a>.</p>'
            details += '<p>For programs at Andrew Carnegie Free Library &amp; Music Hall, see its <a href="https://acfree.librarycalendar.com/events/upcoming">current library calendar</a>. Pittsburgh Wire’s <a href="/news/carnegie-celebrates-the-season-library-december-2026">December 2026 library coverage</a> includes Carlynton student art and music on December 3 and the family celebration on December 5.</p>'
        if slug in {
            "blawnox-borough", "fox-chapel-borough", "jefferson-hills-borough",
            "monroeville-municipality", "north-fayette-township",
        }:
            air_permit_story = "/news/allegheny-county-air-permits-blawnox-fox-chapel-december-2026"
            details += f'<p>{link(air_permit_story, "December 2026 air permit coverage and public comment deadlines")}.</p>'
        if slug in {
            "carnegie-borough", "crafton-borough", "homestead-borough", "swissvale-borough",
            "avalon-borough", "bellevue-borough", "bridgeville-borough", "castle-shannon-borough",
            "coraopolis-borough", "east-mckeesport-borough", "elizabeth-borough", "glassport-borough",
            "millvale-borough", "stowe-township", "verona-borough", "west-view-borough",
        }:
            main_streets = link(
                "/news/main-streets-allegheny-technical-assistance-16-communities-2026",
                "Main Streets Allegheny assistance",
            )
            details += f"<p>Read about the {main_streets} selected for {escape(name)} in November 2026.</p>"
        if slug == "millvale-borough" and datetime.now(ZoneInfo("America/New_York")).date() <= date(2026, 12, 5):
            workday = link(
                "/news/free-things-to-do-pittsburgh-december-2026#december-volunteering",
                "December 5 Girty’s Woods trail workday",
            )
            details += f"<p>Find meeting and registration details for the {workday}.</p>"
        if slug == "millvale-borough" and datetime.now(ZoneInfo("America/New_York")).date() <= date(2027, 4, 1):
            festival = link(
                "/news/millvale-music-festival-2027-applications-deadlines",
                "2027 Millvale Music Festival application deadlines",
            )
            details += f"<p>Find the {festival} for performers, artists, vendors and volunteers.</p>"
        if slug in EXISTING:
            details += f'<p>{link(EXISTING[slug], f"Explore the Wire’s local coverage of {name}")}.</p>'
        guide = guides / (slug + ".html.inc")
        coverage = ""
        if guide.is_file():
            coverage = '<section class="municipality-local-guide">' + guide.read_text(encoding="utf-8") + '</section>'
        write(route, f"{name}, Pennsylvania", f"Find the Allegheny County profile for {name}, see bordering municipalities, and check jurisdiction by address.", details + boundaries + coverage)
    write(HUB, "Allegheny County Municipalities", "Find all 130 cities, boroughs, towns, and townships in Allegheny County and check which jurisdiction serves an address.",
          '<ul>' + "".join(directory) + f'</ul><p>{link(COUNTY + "MuniList.asp", "Source: Allegheny County municipality list")}.</p>')
    index = ROOT / "neighborhoods/index.html"
    page = index.read_text()
    marker = '<h2>All 90 Pittsburgh city neighborhoods</h2>'
    discovery = f'<p>Looking outside city limits? Browse {link(HUB, "all 130 Allegheny County municipalities")}.</p>'
    if discovery not in page:
        if page.count(marker) != 1:
            raise ValueError("City neighborhood index heading is missing")
        index.write_text(page.replace(marker, marker + discovery, 1))
    sitemap = ROOT / "sitemap.xml"
    xml = sitemap.read_text()
    missing = [f'  <url><loc>{SITE}{route}</loc></url>\n' for route in routes if f'<loc>{SITE}{route}</loc>' not in xml]
    sitemap.write_text(xml.replace("</urlset>", "".join(missing) + "</urlset>", 1))
    print(f"Published {len(items)} municipality references and the county index.")


if __name__ == "__main__":
    publish()
