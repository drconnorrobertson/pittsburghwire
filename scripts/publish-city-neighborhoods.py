"""Publish the City of Pittsburgh GIS neighborhood reference.

Boundary data and area estimates: City of Pittsburgh via WPRDC (CC BY).
Population estimates: University of Pittsburgh UCSUR via WPRDC, 2018–2022 ACS.
The committed data contains simplified drawing paths and exact-name ACS matches.
"""
import json
import re
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from build_site import page_shell

SITE = "https://www.thepittsburghwire.com"
INDEX = "/neighborhoods"
BOUNDARIES = "https://data.wprdc.org/dataset/neighborhoods2"
ACS = "https://data.wprdc.org/dataset/ucsur_neighborhoodprofiles_2024"
SNAPSHOTS = "https://engage.pittsburghpa.gov/neighborhood-snapshots"
WARDS = "https://www.pittsburghpa.gov/City-Government/The-City-Council/Neighborhoods-Wards"
STYLE = """<style>
.city-reference{max-width:850px;margin:2rem auto;padding:0 1.5rem;line-height:1.65}
.city-reference h2{margin:1.5rem 0 .5rem}
.city-reference a{text-decoration:underline}
.city-reference ul{padding-left:1.4rem}
.city-reference figure{margin:1rem 0}
.city-reference svg{display:block;width:100%;height:clamp(235px,43vw,395px);background:#faf7ef;border:1px solid #c8bfad}
.city-reference dl{display:flex;gap:1rem 2rem;flex-wrap:wrap;margin:1rem 0}
.city-reference dt{font-weight:bold}
.city-reference dd{margin:0}
.city-neighborhood-list{columns:3 200px;column-gap:2rem}
.city-neighborhood-list li{break-inside:avoid}
</style>"""
REGIONAL_GUIDES = {
    "Garfield": ("/news/fort-pitt-park-garfield-500000-rehabilitation-grant", "Fort Pitt Park renovation and funding"),
    "Mount Washington": ("/news/grandview-tree-shed-maintenance-grant-pittsburgh-december-2026", "Grandview tree maintenance grant proposal"),
    "Lincoln-Lemington-Belmar": ("/news/lincoln-avenue-safety-project-atwell-verona", "Lincoln Avenue safety project"),
    "East Liberty": ("/news/negley-avenue-safety-project-east-liberty", "Negley Avenue safety project"),
    "Beechview": ("/news/crane-avenue-traffic-calming-brashear-high-school", "Crane Avenue safety near Brashear High School"),
    "Banksville": ("/news/1070-banksville-avenue-rezoning-hearing-november-30-2026", "1070 Banksville Avenue rezoning"),
    "Larimer": ("/news/larimer-housing-initiative-pittsburgh-2026", "Larimer housing and Mayflower Street"),
    "Central Lawrenceville": ("/neighborhoods/lawrenceville/", "Lawrenceville"),
    "Lower Lawrenceville": ("/neighborhoods/lawrenceville/", "Lawrenceville"),
    "Upper Lawrenceville": ("/neighborhoods/lawrenceville/", "Lawrenceville"),
    "Central Oakland": ("/neighborhoods/oakland/", "Oakland"),
    "North Oakland": ("/neighborhoods/oakland/", "Oakland"),
    "South Oakland": ("/neighborhoods/oakland/", "Oakland"),
    "West Oakland": ("/neighborhoods/oakland/", "Oakland"),
    "Squirrel Hill North": ("/neighborhoods/squirrel-hill/", "Squirrel Hill"),
    "Squirrel Hill South": ("/neighborhoods/squirrel-hill/", "Squirrel Hill"),
    "South Side Flats": ("/neighborhoods/south-side/", "South Side"),
    "South Side Slopes": ("/neighborhoods/south-side/", "South Side"),
    "Crawford-Roberts": ("/neighborhoods/hill-district/", "Hill District"),
    "Middle Hill": ("/neighborhoods/hill-district/", "Hill District"),
    "Upper Hill": ("/neighborhoods/hill-district/", "Hill District"),
    "Bedford Dwellings": ("/neighborhoods/hill-district/", "Hill District"),
    "Terrace Village": ("/neighborhoods/hill-district/", "Hill District"),
    "Hazelwood": ("/neighborhoods/hazelwood-green/", "Hazelwood Green development"),
    "Central Northside": ("/neighborhoods/north-side/", "North Side"),
    "North Shore": ("/neighborhoods/north-side/", "North Side"),
    "Allegheny Center": ("/neighborhoods/north-side/", "North Side"),
}


def link(url, label):
    return f'<a href="{escape(url, quote=True)}">{escape(label)}</a>'


def route(slug):
    return f"/neighborhoods/{slug}/"


def inject(path, markup, article=""):
    page = path.read_text()
    page = re.sub(r"<!-- city-neighborhood-reference:start -->.*?<!-- city-neighborhood-reference:end -->\n?",
                  "", page, flags=re.S)
    if "<!-- neighborhood-feature -->" in page:
        page = page.replace("<!-- neighborhood-feature -->", article, 1)
    else:
        markup += article
    marker = '<!-- neighborhood-finder -->' if '<!-- neighborhood-finder -->' in page else '<footer class="site-footer">'
    if page.count(marker) != 1:
        raise ValueError(f"Expected a single site footer in {path}")
    if STYLE not in page:
        page = page.replace("</head>", STYLE + "</head>", 1)
    path.write_text(page.replace(marker, '<!-- city-neighborhood-reference:start -->'
                                 + markup + '<!-- city-neighborhood-reference:end -->\n' + marker, 1))


def reference(item, by_slug, city):
    name = escape(item["name"])
    bounds = " ".join(map(str, item["view"]))
    population = (
        f'<div><dt>Estimated population, 2018–2022 ACS</dt><dd>{item["population"]:,}</dd></div>'
        if item["population"] is not None else ""
    )
    neighbors = ", ".join(link(route(k), by_slug[k]["name"]) for k in item["adjacent"])
    sources = [link(BOUNDARIES, "City GIS boundary data"), link(WARDS, "City council districts and wards")]
    if item["population"] is not None:
        sources.append(link(ACS, "UCSUR neighborhood population estimates"))
    if item["snapshot"]:
        sources.append(link(f'https://engage.pittsburghpa.gov/download_file/{item["snapshot"]}/1852',
                            f'City of Pittsburgh snapshot for {item["name"]} (PDF)'))
    else:
        sources.append(link(SNAPSHOTS, "City neighborhood snapshots"))
    related = REGIONAL_GUIDES.get(item["name"])
    reporting = f'<p>Read the Wire’s broader {link(*related)} coverage.</p>' if related else ""
    if item["name"] in {"Beltzhoover", "Knoxville", "Bon Air"}:
        grove = link("/news/mckinley-park-community-grove-hilltop-pittsburgh-2026", "McKinley Park Community Grove")
        reporting += f"<p>Read about the opening of the {grove}, with a gathering lawn, sheltered seating, and improved trail connections.</p>"
    if item["name"] == "Spring Garden":
        playground = link("/news/spring-garden-playground-improvements-pittsburgh", "Spring Garden Playground plans")
        reporting += f"<p>See the {playground} for proposed equipment, safety surfacing, and access improvements.</p>"
    if item["name"] == "Garfield":
        reporting += '<p>Artists working along Penn Avenue can find Pittsburgh Glass Corner’s rolling exhibition call in our <a href="/news/pittsburgh-december-2026-artist-application-deadlines#glass-corner-proposals">artist application roundup</a>. It covers the proposal materials, gallery rental rates and submission link.</p>'
    if item["name"] == "Greenfield":
        reporting += '<p><a href="https://www.pittsburghpa.gov/Recreation-Events/CitiParks/Recreation-Centers/Magee-Recreation-Center">Magee Recreation Center’s December programs</a> include Handmade Holidays on Tuesdays, December 1–22, from 6 to 7 p.m., and winter break camp December 28–31 from 9 a.m. to 3 p.m. Both are for ages 7–12 at 745 Greenfield Avenue. Call <a href="tel:+14124226546">412-422-6546</a> to confirm registration, availability and any fee. See the <a href="/news/pittsburgh-winter-break-camps-december-2026">winter break camp comparison</a> for Magee and four other Pittsburgh-area options.</p>'
        winter_break = link("/news/pittsburgh-public-schools-winter-break-2026-2027", "school winter break guide")
        reporting += f"<p>See the {winter_break} for Magee Recreation Center’s December 2026 camp dates and city recreation options.</p>"
    if item["name"] == "Polish Hill":
        park = link("/parks/west-penn-park/", "West Penn Park visitor guide")
        volleyball = link("/news/pittsburgh-free-youth-volleyball-west-penn-winter-2027", "free youth volleyball at West Penn")
        futsal = link("/news/pittsburgh-citisports-winter-futsal-registration-2027", "winter futsal league")
        reporting += f"<p>See the {park} and the Wire’s guides to {volleyball} and the {futsal}.</p>"
    if item["name"] == "Brookline":
        festival = link("/news/brookline-festival-of-trees-lights-up-december-2026", "Brookline’s 2026 Festival of Trees")
        reporting += f"<p>Read about {festival} and the neighborhood’s Saturday tree lighting.</p>"
    if item["name"] == "Carrick":
        food_help = link("/guides/pittsburgh-resident-faq/#food", "food assistance and pantry directories")
        reporting += f'<p>Find {food_help} or see <a href="#carrick-food">food pickup times on Brownsville Road</a>.</p>'
    if item["slug"] == "spring-hill-city-view":
        park = link("/news/spring-hill-park-improvements-pittsburgh", "Spring Hill Park renovation")
        reporting += f"<p>Follow the {park} for the playground, sports facilities, and the city’s completion estimate.</p>"
    if item["name"] == "Brighton Heights":
        playground = link("/news/jack-stack-playground-improvements-pittsburgh", "community-selected Jack Stack Playground design")
        reporting += f"<p>See the {playground} for the proposed play equipment and accessible route.</p>"
    if item["name"] in {"Brookline", "Highland Park", "Squirrel Hill North", "Squirrel Hill South"}:
        snow_map = link("/guides/pittsburgh-snow-plow-map/", "Pittsburgh snow plow and route coverage maps")
        reporting += f"<p>For winter street treatment, see the {snow_map}. The city says some treated routes in this area may be missing from its vehicle dashboard.</p>"
    if item["name"] in {"Central Business District", "South Shore"}:
        rail = link(
            "/news/panhandle-bridge-rehabilitation-pittsburgh-light-rail-2027",
            "Panhandle Bridge light rail service guide",
        )
        reporting += f"<p>See the {rail} for planned service changes between Station Square and First Avenue.</p>"
    if item["slug"] == "middle-hill":
        granada = link(
            "/news/new-granada-centre-avenue-county-tax-abatement",
            "New Granada’s proposed county tax abatement",
        )
        reporting += f"<p>Follow {granada} for the County Council decision affecting two Centre Avenue parcels.</p>"
    if item["slug"] == "perry-south":
        bridge = link(
            "/news/maple-avenue-bridge-perry-south-2027-budget",
            "Maple Avenue Bridge design and proposed funding",
        )
        reporting += f"<p>Follow the {bridge} for plans affecting the crossing over North Charles Street.</p>"
    if item["slug"] in {"brighton-heights", "marshall-shadeland"}:
        bridge = link(
            "/news/california-avenue-bridge-pittsburgh-lane-shift-rehabilitation",
            "California Avenue Bridge lane shift and rehabilitation",
        )
        reporting += f"<p>Follow the {bridge} for travel updates and the proposed funding schedule.</p>"
    if item["name"] in {"Larimer", "Lincoln-Lemington-Belmar"}:
        bridge = link(
            "/news/larimer-avenue-bridge-replacement-2027-pittsburgh-budget",
            "Larimer Avenue Bridge replacement and funding proposal",
        )
        reporting += f"<p>Follow the {bridge} for plans affecting the Washington Boulevard crossing.</p>"
    if item["name"] == "Larimer":
        land = link(
            "/news/larimer-vacant-land-pittsburgh-land-bank-november-2026",
            "Larimer Land Bank acquisition authorization",
        )
        housing = link(
            "/news/larimer-housing-initiative-pittsburgh-2026#mayflower-follow-up",
            "Mayflower Street homeownership update",
        )
        reporting += f"<p>Read about the {housing}. The {land} explains which public lots are covered by the November resolution.</p>"
    if item["name"] in {"Manchester", "West End"}:
        connectors = link("/news/west-end-bridge-connectors-manchester-riverfront-pittsburgh", "West End Bridge Connectors guide")
        reporting += f"<p>See the {connectors} for proposed walking and biking links to the Ohio River waterfront and how to follow the design.</p>"
    if item["name"] == "West End":
        tunnel = link("/news/wabash-tunnel-closure-proposal-prt-board-october-23-2026", "Wabash Tunnel closure and park-and-ride access")
        reporting += f"<p>PRT has scheduled the permanent Wabash Tunnel closure for December 1, 2026. The park-and-ride remains open under the agency’s plan. See the {tunnel} for details.</p>"
        trail = link("/news/west-end-trolley-trail-pittsburgh-utility-delay", "West End Trolley Trail delay and route")
        reporting += f"<p>See the {trail} for the planned path and street connections.</p>"
        park = link("/news/wabash-park-randy-martini-renaming-hearing-pittsburgh-2026", "Wabash Park and Field naming proposal")
        reporting += f"<p>Follow the {park} and November 30 public hearing.</p>"
    zoning_cases = {
        "North Shore": "208 Federal Street office conversion",
        "Central Lawrenceville": "4745 Modoc Street parking proposal",
        "Brookline": "808 Brookline Boulevard restaurant application",
    }
    zoning_case = zoning_cases.get(item["name"])
    if zoning_case:
        hearing = link("/news/pittsburgh-zoning-hearing-strip-district-2801-liberty-december-2026", zoning_case)
        reporting += f"<p>See the December 10 zoning hearing coverage for the {hearing}.</p>"
    if item["name"] in {"Homewood North", "Homewood South", "Homewood West"}:
        advising = link("/news/homewood-entrepreneur-fridays-free-small-business-consulting", "free small-business advising in Homewood")
        reporting += f"<p>Starting or growing a business? See how to book {advising} through Pitt’s Community Engagement Center.</p>"
        school = link(
            "/news/pittsburgh-public-schools-future-ready-faison-november-30",
            "Faison and Lincoln school transition coverage",
        )
        reporting += f"<p>See the {school} for attendance-zone updates and the district’s school lookup.</p>"
    if item["name"] in {"Manchester", "Central Northside", "South Side Flats"}:
        historic_review = link("/news/pittsburgh-historic-district-design-guidelines-december-2026", "December 2 Historic Review Commission coverage")
        reporting += f"<p>See the {historic_review} for the property applications, proposed historic district guidelines and testimony instructions.</p>"
    if item["name"] == "East Liberty":
        sokoya = link("/news/sokoya-east-liberty-japanese-izakaya-dinner", "Sokoya’s dinner hours and reservations")
        reporting += f"<p>For dining near Centre Avenue, see {sokoya}.</p>"
        transit = link("/news/east-liberty-transit-district-phase-three-penn-shady", "East Liberty transit district financing plan")
        reporting += f"<p>Follow the {transit} for proposed sidewalks and crossings near Penn and Shady and the status of City Council’s review.</p>"
    if item["name"] == "North Oakland":
        parking = link("/news/north-oakland-hybrid-parking-winthrop-filmore", "Winthrop and Filmore hybrid parking proposal")
        reporting += f"<p>See the {parking} for the affected blocks and how visitor parking would work.</p>"
    if item["name"] in {"Friendship", "East Liberty"}:
        bridge = link(
            "/news/south-negley-avenue-bridge-replacement-pittsburgh",
            "South Negley Avenue Bridge replacement",
        )
        reporting += f"<p>Follow the {bridge} for plans affecting the crossing to Shadyside.</p>"
    if item["name"] in {"Homewood North", "Homewood South", "Homewood West", "Central Northside"}:
        groceries = link(
            "/news/pittsburgh-food-bank-distributions-december-12-2026",
            "December 2026 Food Bank pickup locations",
        )
        reporting += f"<p>See {groceries} and find the Food Bank’s ongoing distribution calendar.</p>"
    if item["name"] == "Manchester":
        art = link(
            "/news/manchester-percent-for-art-call-for-artists-2026",
            "Manchester’s Percent for Art commission",
        )
        reporting += f"<p>See {art} for the proposal schedule, project budget and applicant requirements.</p>"
        park_design = link("https://engage.pittsburghpa.gov/manchester", "Manchester Park’s final design")
        reporting += f"<p>Public Works has also posted {park_design}, with play areas for ages 2–5 and 5–12, a spray feature and a pavilion.</p>"
    if item["name"] == "Hazelwood":
        lewis_park = link(
            "/news/lewis-park-hazelwood-two-public-art-calls-2026",
            "the two Lewis Park public art calls",
        )
        reporting += f"<p>See {lewis_park} for the mural and separate artwork planned for the park.</p>"
    if item["name"] == "Highland Park":
        zoo = link(
            "/news/pittsburgh-zoo-donation-day-december-2026",
            "Pittsburgh Zoo’s December 30, 2026 Donation Day",
        )
        reporting += f"<p>Plan a trip to {zoo}. See which food donations earn same-day admission, when collection ends and what else is on the zoo’s winter break calendar.</p>"
    if item["name"] == "Sheraden":
        sewer = link(
            "https://www.pgh2o.com/projects-maintenance/search-all-projects/sewer-rehabilitation-work-sheraden",
            "Pittsburgh Water’s Sheraden sewer project",
        )
        reporting += f"<p>{sewer} includes pipe lining, manhole work and storm drain replacements. The utility lists weekday work from 7 a.m. to 5 p.m. and a spring 2027 completion target. Use the project page to ask about your street.</p>"
    if item["name"] == "Homewood South":
        park = link("/news/baxter-park-homewood-renovation-updated-design", "updated Baxter Park design")
        reporting += f"<p>See the {park} for proposed shade, restroom and performance space improvements.</p>"
    boundary = f'<p>City neighborhoods sharing a boundary on this map include {neighbors}.</p>'
    return f'''<section class="city-reference" aria-labelledby="boundary-details">
<h2 id="boundary-details">{name} map and boundaries</h2>
<figure><svg viewBox="{bounds}" role="img" aria-label="Map highlighting {name}" xmlns="http://www.w3.org/2000/svg">
<path d="{city}" fill="#e5ddd0" fill-rule="evenodd" aria-hidden="true"/>
<path d="{item["path"]}" fill="#a51a30" fill-opacity=".78" fill-rule="evenodd" stroke="#6f0d1c" stroke-width="1.4" aria-hidden="true"/>
</svg><figcaption>{name} is highlighted. Boundaries are simplified for display.</figcaption></figure>
<dl><div><dt>Mapped area</dt><dd>About {item["area"]:,} acres</dd></div>{population}</dl>
{boundary}{reporting}
<h2>Sources and address lookup</h2>
<p>Use the city’s ward tools to look up an address or elected district. Neighborhood and ward boundaries are drawn for different purposes.</p>
<ul>{''.join(f'<li>{source}</li>' for source in sources)}</ul>
<p>{link(INDEX + "#all-city-neighborhoods", "See all 90 Pittsburgh neighborhoods")}</p></section>'''


# Keep the map and the reporting on the same canonical page.
VISIT_GUIDES = {
    'spring-garden': (
        'Spring Garden’s Route 7 is in line for weekday buses until 9 p.m. in 2027',
        'PRT plans hourly buses on Spring Garden Avenue in August. See January times at Tell Street, the last Downtown trip and how to join neighbors on the block.',
        'Route 7 and neighborhood meetings',
    ),
    'spring-hill-city-view': (
        'Spring Hill Civic League Sets Five 2027 Meetings and an April Cleanup',
        'Spring Hill neighbors can help with snow this winter, meet March 1 at the school and join an April 10 cleanup at the firehouse. See dues, hours and bus times.',
        'Civic League and snow volunteers',
    ),
    'squirrel-hill-north': (
        'Squirrel Hill North’s Mozart concert helps the food bank',
        'Chatham hosts Music for Food on January 30 at 3 p.m. Find the Welker Room, four winter trees, the 74 home and two February concerts in Squirrel Hill North.',
        'Mozart benefit at Chatham',
    ),
    'squirrel-hill-south': (
        'Squirrel Hill South swim lessons: 7 times siblings can go together',
        'Compare 19 winter swim classes at the Squirrel Hill JCC beginning January 6–11. Find preschool times, matching sibling lessons, member fees and scholarship help.',
        'Winter swim lessons at the JCC',
    ),
    'st-clair': (
        'St. Clair’s Hilltop Urban Farm takes tour requests as Pittsburgh gardeners plan for 2027',
        'Plan a visit to Hilltop Urban Farm, bring a class to its orchard or join Grow Pittsburgh’s January 26 session about volunteering and training.',
        'Hilltop Urban Farm and gardening',
    ),
    'stanton-heights': (
        'Stanton Heights Neighbor Night Set for January 13 at Sunnyside',
        'Stanton Heights meets January 13 at 6 p.m. Find the Sunnyside address, 87 bus times and the story behind the neighborhood mosaic on the McCandless steps.',
        'Neighbor Night at Sunnyside',
    ),
    'strip-district': (
        'Strip District bread classes include brunch on January 3 and 17',
        'Compare Enrico Biscotti’s $100 classes, January 24 brunch prices, gift exchanges and the 91 bus from Downtown to the 2000 block of Penn Avenue.',
        'Bread classes and Italian brunch',
    ),
    'swisshelm-park': (
        'Swisshelm Park Solar Plan Moves Toward a 2027 Developer Search',
        'Pittsburgh’s URA withdrew its first Swisshelm Park solar lease approval. See the new target dates, four schools, Frick Park land and how to follow the January meeting.',
        'Solar proposal and four schools',
    ),
    'terrace-village': (
        'Pitt has 11 free weekend baseball games in Terrace Village in 2027',
        'Bucknell visits February 24. Pick from five Sunday matinees and three spring break dates, and check clear bags, parking and bus stops at Pitt’s Cost Field.',
        'Pitt baseball and family outings',
    ),
    'troy-hill': (
        'Troy Hill’s Penn Brewery sets January 16 tour of historic site',
        'The 1 p.m. Penn Brewery tour costs $27 with the online fee. Check the age rule, early bus, three historic buildings and four murals above Vinial Street.',
        'Brewery tour and neighborhood history',
    ),
    'upper-hill': (
        'Upper Hill’s winter bird count starts with a 1937 park photo',
        'Register for the January 13 online talk, find the old Herron Hill Park entrance on Sugar Top and learn how to join the February 12–15 count from one window.',
        'Winter birds on Sugar Top',
    ),
    'west-oakland': (
        'Carlow holds a January 6 transfer session. What can still count toward a degree in West Oakland?',
        'Carlow’s online hour is five days before spring classes start. Compare entry dates, check the credit rules for a CCAC degree and plan a visit on Fifth Avenue.',
        'Transfer options at Carlow',
    ),
    'westwood': (
        'Westwood Neighbors Can Pick Up Groceries or Help Pack Them in January',
        'Unity takes calls January 5 for Westwood households and volunteers. Check monthly grocery pickup, a January 19 walk-in at Langley and the route from Noblestown Road.',
        'January food pickups and volunteering',
    ),
    'windgap': (
        'Windgap riders can try a free January 2 tai chi class in McKees Rocks',
        'Compare the 27 and 24 from Belhurst, Saturday library time and Thursday job help at 420 Chartiers. See fares and return trips for the ride home.',
        'Free tai chi and library visits',
    ),

    'south-shore': (
        'South Shore winter cruises start January 16 at Station Square',
        'Compare Gateway Clipper dinners, the February 6 family cruise and two Valentine boats. See costs for couples and kids, T connections and dock access.',
        'Station Square cruises',
    ),
    'south-side-flats': (
        'City Theatre lists $10 seats for a new comedy in the South Side Flats on January 24',
        'Bobby Robotowitz comes to Bingham Street January 23–February 14. Compare three pay-what-you-want dates, ASL, captions, talkbacks and Sunday buses.',
        'City Theatre',
    ),
    'south-side-slopes': (
        'South Side Slopes retreats at St. Paul’s and a fund for first-time guests',
        'Find four January 2027 weekends on Monastery Avenue, who can apply for a complimentary stay, public Mass times and the 51 stops for each direction.',
        'Retreats at St. Paul’s',
    ),

    'perry-south': (
        'Perry South families can join the Pittsburgh Project’s May 1 water crew',
        'Check the January 1 kids race cutoff, the 15 bus to a free January 9 outing, fundraising minimums and the waitlist at 2801 North Charles.',
        'School clubs and Pittsburgh Marathon water volunteers',
    ),
    'point-breeze-north': (
        'Point Breeze North climbing for kids and ASCEND’s January 26 evaluation',
        'Compare a $25 evaluation with four January lessons, plan a 71C or 74 ride and see when Thomas Boulevard summer camp prices change.',
        'Youth climbing, bus times and summer camp',
    ),
    'polish-hill': (
        'Polish Hill carols on January 2 and the new Route 54 bus stops',
        'Find the 5:30 concert at 3058 Brereton, compare two Oakland departures, check temporary bus signs, donate at 3060 and plan West Penn visits.',
        'Christmas carols and bus stops on Brereton Street',
    ),
    'ridgemont': (
        'The 38 bus from Ridgemont gets kids to a craft before the Pokémon party',
        'Compare January 9 arrivals at Green Tree Public Library, calculate a family fare, find the right library card and time a Wednesday book club trip.',
        'Green Tree library events and the 38 bus',
    ),
    'sheraden': (
        'Sheraden Library hosts a January book club and publishing workshop',
        'Join Sheraden’s January 13 discussion of The Woman in the Dunes or meet Scribble House editors January 27. Get reading plans, branch details and Route 26 times.',
        'Book club and Scribble House workshop',
    ),
    'south-oakland': (
        'South Oakland charter school lottery closes January 22. Where to tour January 12',
        'Environmental Charter School plans to open at 743 Technology Drive in August 2027. Families entering grades 6–10 can apply now. The January 12 visit is on Columbo Street.',
        'School enrollment',
    ),

    'mt-washington': (
        'Mount Washington food pantry sets January 26 pickup on Boggs Avenue',
        'Check the 12 food bank dates for 2027, two earlier Hilltop grocery options and the Route 43 stops for families going to the pantry and back.',
        'Food bank dates and the 43 bus',
    ),
    'mt-oliver': (
        'Why Mt. Oliver is both a Pittsburgh neighborhood and a borough',
        'Check a local address, compare January pickup schedules, find two sewer bill credits and see which school deadline applies on both sides of the line.',
        'One school district and two local governments',
    ),
    'new-homestead': (
        'New Homestead families can sign up for January 8 science in Munhall',
        'Compare the 53L from Brierly Lane with a ride from Armorhill, check the January 6 signup deadline and find story time, gaming and knitting at 510 East 10th Avenue.',
        'Science, library hours and the 53L',
    ),
    'north-oakland': (
        'North Oakland’s Soldiers and Sailors offers tables for two at a love letter reading',
        'One $165 ticket covers two on February 6. Compare arrival and show times, 71B rides, garage rates and family admission over winter break in Pittsburgh.',
        'Wartime letters and Soldiers and Sailors family visits',
    ),
    'north-shore': (
        'Pittsburgh North Shore map, stadium T stops and January museum prices',
        'Locate all four statues outside PNC Park, compare January trains from Gateway and see how The Warhol’s new prices affect a family outing.',
        'A free stadium walk and winter museum visits',
    ),
    'northview-heights': (
        'Northview Heights clinic holiday hours and the 6 bus to Middle Street',
        'Check the January 2 Saturday rotation, compare Route 6 arrivals before a 9:30 appointment and find family and film programs in Northview Heights.',
        'Holiday clinic hours, Route 6 and family programs',
    ),
    'oakwood': (
        'Oakwood Park in Pittsburgh, the baseball field and two tennis courts',
        'Compare January bus trips on the 31, check the 180-foot diamond at Oakwood Park, reserve a tennis court and see when youth teams can apply for Pirates funding.',
        'Oakwood Park team dates and equipment grants',
    ),
    'overbrook': (
        'Overbrook families can get free books by mail before spring',
        'Compare the 2027 book lists, find the Fairhaven trailhead, check which 51 stops serve Concord and save two Pittsburgh school application dates.',
        'Free books, Fairhaven walks and preschool trips',
    ),

    'middle-hill': (
        'Middle Hill families have until December 30 to sign up for winter basketball',
        'Find youth sports costs, compare swim programs by age and check January garden workshops near Centre Avenue in Pittsburgh’s Middle Hill.',
        'Winter basketball, swim lessons and gardening',
    ),
    'morningside': (
        'Morningside softball registration opens in January for spring 2027',
        'Get the Lady Bulldogs signup email, compare two siblings’ previous costs, find Heth’s and Natoli, and check which 87 buses serve Chislett at Hampton.',
        'Spring softball and two neighborhood parks',
    ),

    'lower-lawrenceville': (
        'Lower Lawrenceville, Pittsburgh guide to Clemente Museum tickets',
        'Compare admission for two adults and two teenagers, explore the former firehouse and check the conflicting January 5 hours before heading to Penn Avenue.',
        'Clemente Museum dates and family prices',
    ),
    'manchester': (
        'Manchester schools and which form to use for fall 2027',
        'Check the school year on the charter waiting list, the district address search, preschool prices and the 25 minutes between a local after-school start and dismissal.',
        'School choices and MuseumLab',
    ),
    'marshall-shadeland': (
        'Marshall-Shadeland students can try free ALCOSAN science workshops',
        'Find 2027 Saturday workshops on Preble Avenue, compare summer science programs, try job shadowing and find a family activity at Woods Run library.',
        'Free engineering and science workshops',
    ),

    'knoxville': (
        'Knoxville, Pittsburgh guide to the new library play space',
        'See the treehouse Knoxville families helped plan, learn the birds from its proposed signs and find Brashear’s afterschool and senior programs.',
        'Play space and winter birds',
    ),
    'larimer': (
        'Larimer guide to Dry Spell tickets and free senior transit cards',
        'Compare the early price for East End’s January tasting with regular admission, check January 8 district office hours and find a free fare card for riders 65 and up.',
        'Julius Street and Kingsley hours',
    ),
    'lincoln-lemington-belmar': (
        'Paulson Recreation Center hours in Lincoln-Lemington-Belmar',
        'Find the right winter hours, compare Monday art and basketball ages, choose a Tuesday reading group and time two Route 74 trips near Paulson Avenue.',
        'Paulson winter classes and bus times',
    ),
    'lincoln-place': (
        'Lincoln Place hockey at McBride Park and how to borrow gear',
        'Compare spring signups and tournament teams, find two Lincoln Place play spaces, plan pickup and check which equipment families can borrow.',
        'McBride Park, youth hockey and gear',
    ),

    'hazelwood': (
        'Hazelwood, Pittsburgh food pantry dates and cooking classes',
        'Find the January 9 pantry, weekday lunch and meal deliveries on East Elizabeth, then compare Flowers Avenue cooking classes, free career training and kitchen rentals.',
        'Grocery dates and classes on Flowers Avenue',
    ),
    'homewood-north': (
        'Homewood North guide to five career programs at Westinghouse',
        'Compare Westinghouse classes, entry grades, wait lists and CCAC credits. Learn which application year to confirm and why two health program listings differ.',
        'Career classes at Westinghouse',
    ),
    'homewood-south': (
        'Homewood South guide to free art classes, concerts and jazz',
        'Pair free art lessons with the February 9 Pittsburgh Symphony visit at Homewood library, compare music programs and bring old family photographs to an archivist.',
        'Library arts and jazz lessons',
    ),
    'homewood-west': (
        'Homewood West guide to group orders and the Catalyst X fellowship',
        'Order for 25 at Showcase BBQ, check a Frankstown storefront and see whether nine Saturdays fit Bridgeway’s Catalyst X Fellowship before the January 15 deadline.',
        'Group orders and creative business programs',
    ),

    'garfield': (
        'Garfield, Pittsburgh guide to free afterschool classes and jobs',
        'Match grade levels to free Assemble classes on Penn Avenue, get job help at 113 North Pacific, compare diploma options and find a shift at Garfield Community Farm.',
        'After school on Penn and work on North Pacific',
    ),
    'greenfield': (
        'Greenfield, Pittsburgh guide to spring baseball fees and fields',
        'Check age cutoffs and 2027 Greenfield Baseball fees for siblings, compare concession shifts with buyouts and find the winter gyms and home fields.',
        'Baseball fees and Magee activities',
    ),
    'hays': (
        'Hays, Pittsburgh guide to eagle cameras and winter park dates',
        'Compare the two Pittsburgh eagle cameras, try a five-minute observation log and check the four January Sundays with a special rule at Hays Woods.',
        'Eagle cameras and winter visits to Hays Woods',
    ),

    'fairywood': (
        'Fairywood, Pittsburgh guide to Cedarwood Homes and rides',
        'Find the cottage leasing office at 1862 Broadhead Fording Road, compare two senior housing plans, check four Village Road stops and budget a shared ride.',
        'Cedarwood rentals and Village Road rides',
    ),

    'east-allegheny': (
        'East Allegheny, Pittsburgh guide to Deutschtown shows and buses',
        'Compare five January shows under $14 at The Government Center, find which act has a February ticket and follow the Clark family’s story along East Ohio Street.',
        'The Government Center and East Ohio Street',
    ),
    'east-carnegie': (
        'East Carnegie, Pittsburgh guide to Bishop Canevin visits and aid',
        'Check the January 8 magnet cutoff, February 4 visit and February 13 test. Compare two tuition years, family travel, the aid session and the East Carnegie playground.',
        'Morange Road tours and high school options',
    ),
    'elliott': (
        'Elliott, Pittsburgh guide to the winter skyline and two parks',
        'Check sunrise at the overlook, find a neighborhood mosaic, help count birds on February 12–15 and compare picnic shelters at two Elliott parks.',
        'West End Overlook and the Walbridge Street mosaic',
    ),
    'esplen': (
        'Esplen, Pittsburgh guide to the Linden Street crossing and winter help',
        'Compare project timelines at Linden, Stafford and West Carson. Find help with snow, sidewalk repairs, a block cleanup and Chartiers Creek volunteering in Esplen.',
        'Linden Street Gateway and Chartiers Creek',
    ),
    'friendship': (
        'Friendship, Pittsburgh guide to Baum Grove and the house tour',
        'Save the October 3 house tour date, compare January meetings, reserve Baum Grove, join a block cleanup or ask about the Friendship school’s next chapter.',
        'Baum Grove, school applications and the house tour',
    ),

    'chartiers-city': (
        'Chartiers City, Pittsburgh guide to Route 27 and Chartiers Park',
        'Find six city bus stops in Chartiers City and compare $130 and $162 shelters. Check the playground address, spring games and refund dates.',
        'Route 27 times and Chartiers Park reservations',
    ),
    'crafton-heights': (
        'Crafton Heights, Pittsburgh guide to clubs at 50 Stratmore',
        'Compare homework programs, choirs and Friday pickup at The Open Door. Find two neighborhood parks, bus fares and January school breaks in Crafton Heights.',
        'The Open Door and neighborhood play spaces',
    ),
    'crawford-roberts': (
        'Crawford-Roberts, Pittsburgh guide to job help after winter break',
        'Find the Hill House job desk, compare Pitt appointments and walk-in hours on Wylie, choose a time between shifts and prepare files for university jobs.',
        'Hill House job referrals and university applications',
    ),
    'duquesne-heights': (
        'Duquesne Heights, Pittsburgh guide to the 40 and Grandview',
        'We checked 70 stops over four days at the incline. See which way the 40 runs, price a family ride, explore Greenleaf and find the January neighborhood forum.',
        'Bus times by the incline and a walk from Greenleaf',
    ),

    'brighton-heights': (
        'Brighton Heights, Pittsburgh guide to Davis Avenue and Riverview',
        'Follow the Davis Avenue Bridge to Riverview Park, comment on Watson’s Cabin by January 15 and find gardens, lunch sites and tree recycling at Jack Stack.',
        'Davis Avenue Bridge walks and neighborhood programs',
    ),
    'california-kirkbride': (
        'California-Kirkbride, Pittsburgh guide to pantry dates and buses',
        'Compare grocery pickup on Brighton Road and North Craig Street, check fares from Calbride Place and find Project Destiny child care, school programs and family help.',
        'Brighton Road groceries and California Avenue family programs',
    ),
    'downtown': (
        'Downtown Pittsburgh guide to free T rides and winter walks',
        'Compare $6 garage hours with special event prices, find art in the Grant Street lobby and plan a trip from First Avenue to the free lights at Arts Landing.',
        'First Avenue parking, the free T and Grant Street architecture',
    ),
    'central-northside': (
        'Central Northside, Pittsburgh guide to free poetry and museum passes',
        'Find three free Sunday readings at Alphabet City in January, read poems on houses and compare the Mattress Factory’s $30 neighborhood pass with two visits.',
        'Sunday poetry and the Mexican War Streets',
    ),

    'beltzhoover': (
        'Beltzhoover, Pittsburgh guide to the school apartments and Route 44',
        'See how the old school became 39 homes. Find a Beltzhoover garden, winter produce, repair help for residents, East Warrington programs and buses Downtown.',
        'School apartments, Gearing Avenue and the 44',
    ),
    'bloomfield': (
        'Bloomfield, Pittsburgh guide to January Saturdays on Liberty Avenue',
        'Check winter market dates, a January 2 beginner game and January 16 pantry hours. Compare fares, vendor rules and storefront assistance in Bloomfield.',
        'Winter market and family game day',
    ),
    'bluff': (
        'Bluff, Pittsburgh guide to a Dukes game and Brahms in one day',
        'Compare January 24 basketball and recital prices, garage rates and entrances at Duquesne. Find Bluff reading sessions, resident gardens and street meetings.',
        'Duquesne tickets, campus parking and Uptown gardens',
    ),
    'bon-air': (
        'Bon Air, Pittsburgh guide to Route 54 and the T',
        'Plan a holiday round trip to Oakland from Bon Air for $2.75, check the rail schedule and find parks, produce pickup and home repair contacts.',
        'Route 54, holiday rail and Hilltop services',
    ),

    'arlington-heights': (
        'Arlington Heights, Pittsburgh guide to the two-bedroom waitlist',
        'See how to choose Arlington Heights on the Pittsburgh housing form, reach the Cordell Place office and find job training and services for families.',
        'Cordell Place apartments and resident services',
    ),
    'banksville': (
        'Banksville, Pittsburgh guide to Crane Avenue and the 36 bus',
        'Find Banksville Park winter shelter reservations, compare the city’s two park sites, check the holiday bus and see January school and transit deadlines.',
        'Banksville Park reservations and Route 36',
    ),
    'bedford-dwellings': (
        'Bedford Dwellings, Pittsburgh guide to free studio hours',
        'Find recording sessions at 2305 Bedford, Ammon gym times and Route 83 trips. Check housing contacts, college awards and the January date for tax help.',
        'Bedford Avenue studio and Hill District programs',
    ),
    'beechview': (
        'Beechview, Pittsburgh guide to Broadway Avenue services',
        'Compare Beechview lunch programs, Casa San José locations, school application dates, activities for children, business workshops and Red Line stops.',
        'Broadway Avenue community services',
    ),

    'allegheny-center': (
        'Allegheny Center, Pittsburgh guide to free MuseumLab visits',
        'Find free winter workshops on Children’s Way, plan a $5 climb, see the old Carnegie library and compare quiet spaces and admission next door.',
        'MuseumLab and the old Carnegie library',
    ),
    'allegheny-west': (
        'Allegheny West, Pittsburgh guide to January music and Beech Avenue',
        'Hear January jazz at Emmanuel and young string players at Calvary. Find auditions, civic meeting details, Beech Avenue history and help with masonry.',
        'Jazz at Emmanuel and strings at Calvary',
    ),
    'allentown': (
        'Allentown, Pittsburgh guide to the Night Market and Warrington',
        'Check when Allentown Night Market plans to take fall applications, how food truck inspections work and which January shows are coming to Bottlerocket.',
        'Night Market applications and Warrington shops',
    ),
    'arlington': (
        'Arlington, Pittsburgh guide to Salisbury Street and Fernleaf',
        'Find free winter camp, January futsal nights, gym hours, the stairs to Arlington Playground, Route 48 trips and ways to organize an outdoor game.',
        'Salisbury Street gym and Fernleaf playground',
    ),

    'point-breeze': (
        'Point Breeze, Pittsburgh guide to Clayton and the Frick',
        'Join the January 7 restoration lecture at the Frick, see how conservators found Clayton’s earlier color, and follow the Point Breeze neighborhood walk.',
        'Clayton repairs and family walks',
    ),
    'shadyside': (
        'Shadyside, Pittsburgh events and Walnut Street parking',
        'Find the January 5 Shadyside meeting, Walnut Street garage rates, January 18 service shifts, a young adult supper and a February concert on Westminster Place.',
        'Walnut Street meetings and music',
    ),
    'summer-hill': (
        'Summer Hill, Pittsburgh guide to Route 6 and the neighborhood trail',
        'Check New Year’s Eve trips from Penn Station, compare the 6 and 7 at Colby Street, walk the Summer Hill trail and see where the sidewalk proposal stands.',
        'Colby Street buses and the neighborhood trail',
    ),
    'upper-lawrenceville': (
        'Upper Lawrenceville, Pittsburgh guide to Contemporary Craft',
        'Find the January 16 talk, free exhibitions and winter workshops at Contemporary Craft. Compare Butler Street entrances, bus stops and visit costs.',
        'Free exhibitions and artist talks',
    ),

    'central-lawrenceville': (
        'Central Lawrenceville, Pittsburgh guide to movies and bowling',
        'Compare January 8 and 9 movies at Row House Cinema with bowling on 44th Street. Find ticket prices, accessible seating, league dates and the Butler Street map.',
        'Butler Street movies and bowling',
    ),
    'chateau': (
        'Chateau, Pittsburgh guide to jazz, museums and the river trail',
        'Find MCG Youth’s January 4 jazz deadline, concert times, museum entrances and the Ohio River trail detour along Metropolitan Street in Chateau.',
        'Jazz, museums and the river trail',
    ),
    'glen-hazel': (
        'Glen Hazel, Pittsburgh guide to Kane, senior lunches and Route 57',
        'Find the Glen Hazel senior center inside Kane, compare Route 57 arrival times and reach local housing, garden, youth and family programs.',
        'Kane, senior lunches and Route 57',
    ),
    'perry-north': (
        'Perry North, Pittsburgh guide to Observatory Hill and Riverview Park',
        'Plan a Riverview Park walk or reunion, follow 2027 trail funding and learn how to reserve a free April tour of Allegheny Observatory in Perry North.',
        'Observatory tours and Riverview Park',
    ),

    'central-oakland': (
        'Central Oakland, Pittsburgh guide to winter lights and the neighborhood plan',
        'Find the January 20 planning discussion, a Forbes Avenue light show, parking permit costs, student services and collection dates in Central Oakland.',
        'Winter lights and planning',
    ),
    'east-hills': (
        'East Hills, Pittsburgh guide to the park and family programs',
        'Follow the East Hills Park vote, find family programs on East Hills Drive and compare January school dates, grocery pickups and transit options.',
        'Park plans and family programs',
    ),
    'east-liberty': (
        'East Liberty, Pittsburgh guide to King Day concerts and markets',
        'Find the January 2027 Let Freedom Sing concerts, choir rehearsal, Kelly Strayhorn family program, pantry hours and East Liberty’s Saturday farmers market.',
        'King Day concerts and markets',
    ),
    'fineview': (
        'Fineview, Pittsburgh guide to the steps, overlook and Route 11',
        'Join Fineview’s January 4 housing discussion, take the bus to the overlook, find the park pavilion and follow the proposal for a North Side greenway.',
        'Steps, overlook and Route 11',
    ),

    'brookline': (
        'Brookline, Pittsburgh guide to the Boulevard and library',
        'Plan a Sunday on Brookline Boulevard with game tables at 730, breakfast at Pitaland, local library history, recreation schedules and a neighborhood map.',
        'Boulevard and library',
    ),
    'highland-park': (
        'Highland Park, Pittsburgh guide to the reservoir and zoo',
        'Choose the right Highland Park entrance for a reservoir walk, the Super Playground or the zoo. Find Bryant Street stops, parking and a neighborhood map.',
        'Reservoir and zoo',
    ),
    'west-end': (
        'West End, Pittsburgh guide to theater, library and parks',
        'Find Gargaro Theater ticket dates and accessibility contacts, Wabash Street library history, West End Village shops and a map of nearby Pittsburgh neighborhoods.',
        'Theater and parks',
    ),
}

def local_guide(path):
    if not path.is_file():
        return ""
    return '<section class="city-reference city-local-guide">' + path.read_text(encoding="utf-8") + '</section>'


def publish():
    data = json.loads((ROOT / "data/city-neighborhood-boundaries.json").read_text())
    items = data["neighborhoods"]
    by_slug = {item["slug"]: item for item in items}
    if len(items) != 90 or len(by_slug) != len(items):
        raise ValueError("Expected 90 distinct city neighborhoods")
    guides = ROOT / "data/neighborhood-guides"
    added = 0
    for item in items:
        url = route(item["slug"])
        path = ROOT / url.strip("/") / "index.html"
        content = reference(item, by_slug, data["city"])
        article = local_guide(guides / (item["slug"] + ".html.inc"))
        title = item["name"] + ", Pittsburgh"
        description = f"Find {item['name']} on Pittsburgh’s neighborhood map, see bordering areas, and check official boundary and ward sources."
        page_title = title + " Neighborhood Map"
        if item["slug"] in VISIT_GUIDES:
            if not article:
                raise ValueError(f"Missing neighborhood guide for {item['slug']}")
            page_title, description, _ = VISIT_GUIDES[item["slug"]]
            article = article.replace('class="city-reference city-local-guide"',
                                      'id="local-visit" class="city-reference city-local-guide"', 1)
        if item["existing"]:
            inject(path, content, article)
            continue
        if item["slug"] in VISIT_GUIDES:
            jump = link("#local-visit", "Read the guide")
            prefix = '<p class="city-reference">' + jump + " · " + link("#boundary-details", "See the map") + "</p>"
            content = prefix + content + article
        else:
            content += article
        body = f'''<div class="breadcrumb">{link("/", "Home")}<span>/</span>{link(INDEX, "Neighborhoods")}</div>
<header class="page-head"><h1 class="page-title">{escape(title)}</h1><p class="page-deck">{escape(description)}</p></header><main>{content}</main>'''
        page = page_shell(escape(page_title + " | The Pittsburgh Wire"), escape(description),
                          SITE + url, body)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(page.replace("</head>", STYLE + "</head>", 1))
        added += 1

    for slug in ("oakland", "lawrenceville"):
        guide = local_guide(guides / (slug + ".html.inc"))
        if guide:
            inject(ROOT / "neighborhoods" / slug / "index.html", guide)

    equivalents = {
        'downtown': 'Downtown, Golden Triangle', 'bluff': 'Uptown', 'east-allegheny': 'Deutschtown',
        'central-northside': 'Mexican War Streets', 'mt-washington': 'Mt Washington',
        'mt-oliver': 'Mount Oliver', 'north-shore': 'North Side', 'fineview': 'North Side',
        'hazelwood': 'Hazelwood Green', 'west-end': 'West End Village', 'spring-hill-city-view': 'City View',
        'bedford-dwellings': 'Hill District', 'crawford-roberts': 'Hill District',
        'middle-hill': 'Hill District', 'terrace-village': 'Hill District', 'upper-hill': 'Hill District',
    }
    group = {
        'allegheny-center', 'allegheny-west', 'brighton-heights', 'california-kirkbride', 'central-northside',
        'chateau', 'east-allegheny', 'fineview', 'manchester', 'marshall-shadeland', 'north-shore',
        'northview-heights', 'perry-north', 'perry-south', 'spring-garden', 'spring-hill-city-view',
        'summer-hill', 'troy-hill',
    }
    cards = []
    for entry in items:
        key = entry['slug']
        alias = equivalents.get(key, '')
        if key in group:
            alias += ' North Side Northside'
        alias += ' ' + entry['name'].replace(' ', '')
        adjacent = ', '.join(by_slug[n]['name'] for n in entry['adjacent'])
        label = entry['name'] + (' (Downtown)' if key == 'downtown' else '')
        if key in VISIT_GUIDES:
            label += " · " + VISIT_GUIDES[key][2]
        cards.append(f'<li data-alias="{escape(alias.strip(), quote=True)}" data-next="{escape(adjacent, quote=True)}">{link(route(key), label)}</li>')
    navigation = '<section class="city-reference" id="all-city-neighborhoods"><h2>All 90 Pittsburgh city neighborhoods</h2>'
    navigation += '<p>Choose a name for its boundary map and nearby neighborhoods. Try Downtown for the Central Business District or Uptown for the Bluff.</p>'
    navigation += '<div id="neighborhood-tools" hidden><label for="neighborhood-filter">Find a neighborhood</label>'
    navigation += '<div class="lookup-line"><input type="search" id="neighborhood-filter" aria-controls="neighborhood-results" placeholder="Try Oakland, Regent Square or the Hill District"><button id="clear-search" type="button">Clear</button></div>'
    navigation += '<p id="hood-count" role="status" aria-live="polite" aria-atomic="true">Showing 90 of 90</p></div>'
    navigation += '<ul class="city-neighborhood-list" id="neighborhood-results">' + "".join(cards) + "</ul></section>"
    directory = ROOT / "neighborhoods/index.html"
    inject(directory, navigation)
    index = directory.read_text()
    if 'href="#all-city-neighborhoods"' not in index:
        index = re.sub(r"(</h1>)", r'\1<p><a href="#all-city-neighborhoods">Browse all 90 city neighborhoods</a></p>', index, count=1)
        directory.write_text(index)

    sitemap = ROOT / "sitemap.xml"
    xml = sitemap.read_text()
    entries = []
    directory_dates = []
    for item in items:
        loc = f'<loc>{SITE}{route(item["slug"])}</loc>'
        source = guides / (item["slug"] + ".html.inc")
        reviewed = re.search(r'<time datetime="(\d{4}-\d\d-\d\d)">', source.read_text()) if source.is_file() else None
        if reviewed and item["slug"] in VISIT_GUIDES:
            directory_dates.append(reviewed[1])
        if loc in xml and reviewed:
            xml = re.sub(re.escape(loc) + r"\s*<lastmod>[^<]+</lastmod>",
                         f"{loc}\n    <lastmod>{reviewed[1]}</lastmod>", xml, count=1)
        elif loc not in xml:
            stamp = f"<lastmod>{reviewed[1]}</lastmod>" if reviewed else ""
            entries.append(f"  <url>{loc}{stamp}</url>\n")
    # The directory labels change when a neighborhood gains a local guide.
    if directory_dates:
        index_loc = f'<loc>{SITE}{INDEX}</loc>'
        xml = re.sub(re.escape(index_loc) + r"\s*<lastmod>[^<]+</lastmod>",
                     f"{index_loc}\n    <lastmod>{max(directory_dates)}</lastmod>", xml, count=1)
    sitemap.write_text(xml.replace("</urlset>", "".join(entries) + "</urlset>", 1))
    return added


if __name__ == "__main__":
    print(f"Published {publish()} new neighborhood pages and a complete 90-neighborhood index.")
