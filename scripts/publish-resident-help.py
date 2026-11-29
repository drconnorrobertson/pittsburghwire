"""Publish the Pittsburgh resident help guides and connect them to the homepage."""
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from build_site import page_shell
from service_buying_guides import STYLE

SITE = "https://www.thepittsburghwire.com"
CITY = "https://www.pittsburghpa.gov/Resident-Services"
HELP = "/guides/pittsburgh-resident-faq/"
REQUEST = "/guides/pittsburgh-311-service-request/"
TRASH = "/guides/pittsburgh-trash-recycling-schedule/"
SNOW = "/guides/pittsburgh-snow-plow-map/"
SNOW_ANGELS = "/news/pittsburgh-snow-angels-sidewalk-help-2026-2027"
RENT = "/guides/pittsburgh-rental-assistance/"

def link(url, text):
    return f'<a href="{escape(url, quote=True)}">{escape(text)}</a>'

def section(title, body, *, anchor=None):
    section_id = f' id="{escape(anchor)}"' if anchor else ""
    return f"<section{section_id}><h2>{escape(title)}</h2>{body}</section>"

def write(route, title, deck, sections):
    breadcrumb = link("/", "Home")
    if route != HELP:
        breadcrumb += "<span>/</span>" + link(HELP, "Pittsburgh resident FAQ")
    body = f"""<div class="breadcrumb">{breadcrumb}</div>
<header class="page-head"><h1 class="page-title">{escape(title)}</h1><p class="page-deck">{escape(deck)}</p></header>
<main class="archive"><article class="service-guide">{''.join(sections)}
<p><small>Official sources checked November 28, 2026.</small></p></article></main>"""
    page = page_shell(escape(title + " | The Pittsburgh Wire"), escape(deck, quote=True), SITE + route, body)
    output = ROOT / route.strip("/") / "index.html"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(page.replace("</head>", STYLE + "</head>", 1), encoding="utf-8")

faq_topics = (
        ("#municipality", "Find your municipality"),
        ("#rent", "Rental assistance"),
        ("#food", "Food assistance"),
        ("#heat-shelter", "Heating and shelter"),
        ("#water", "Water outages"),
        ("#water-bill", "Water bill help"),
        ("#parking", "Parking permits"),
        ("#transit-alerts", "Bus and rail alerts"),
        ("#road-work", "Road work and detours"),
        ("#report-issue", "Report a city issue"),
        ("#collection", "Trash and recycling"),
        ("#school-assignment", "School assignments"),
        ("#school-board", "School board hearings"),
        ("#county-council", "County Council meetings"),
        ("#city-council", "City Council hearings"),
        ("#city-budget", "City budget"),
        ("#snow", "Snow plow routes"),
)
faq_navigation = (
    '<nav aria-label="On this page"><h2>On this page</h2><ul>'
    + "".join(f"<li>{link(url, label)}</li>" for url, label in faq_topics)
    + "</ul></nav>"
)

write(HELP, "Pittsburgh Resident FAQ and City Services",
      "Find your collection day, report a city service issue, or check which streets snow crews have treated.", [
    faq_navigation,
    section("Who handles services at my address?", f"<p>Start with the street address. A Pittsburgh mailing address can fall outside City of Pittsburgh limits. Check the municipality before using the city’s collection calendar or service form. If you live in another borough or township, use its local office or hauler for instructions.</p><p>{link('/municipalities/', 'Find your Allegheny County municipality')} · {link(CITY, 'City of Pittsburgh resident services')}</p>", anchor="municipality"),
    section("Where can I ask for help with rent?", f"<p>ACTION-Housing screens renters for assistance by phone and email. {link(RENT, 'Find rental assistance and eviction prevention contacts')}.</p>", anchor="rent"),
    section("Where can I find a food pantry or grocery pickup?", "<p>Search the <a href='https://pittsburghfoodbank.org/find-food/get-help/'>Greater Pittsburgh Community Food Bank pantry locator</a> by ZIP code or call <a href='tel:+14124603663'>412-460-3663</a>, extension 655, for help finding food. For scheduled pickups and weather updates, check the <a href='https://pittsburghfoodbank.org/what-we-do/individuals-families/distributions/'>Food Bank distribution calendar</a>. Look for the pickup format and any reservation link before choosing an event. For December 2026 dates, see the Wire’s <a href='/news/pittsburgh-food-bank-distributions-december-12-2026'>Homewood and North Side grocery pickup guide</a>.</p><p>For help applying for SNAP grocery benefits, call the Food Bank’s SNAP line at <a href='tel:+18338227627'>1-833-822-7627</a> or text <strong>SNAP</strong> to <a href='sms:+14124354446'>412-435-4446</a>. The Food Bank assistance page also has a referral form.</p><p>If the pantry locator doesn’t load, search <a href='https://www.pa211.org/food-resources/'>PA 211’s food resources</a> by ZIP code, call <a href='tel:211'>211</a>, or text your ZIP code to <a href='sms:898211'>898-211</a>.</p>", anchor="food"),
    section("Where can I get help with heat or find shelter tonight?", "<p>For help paying a heating bill or dealing with a heating emergency, see the <a href='/guides/pittsburgh-rental-assistance/#heating-assistance'>LIHEAP application and local office instructions</a>. Pennsylvania’s <a href='https://www.pa.gov/services/dhs/apply-for-the-low-income-home-energy-assistance-program-liheap'>2026–27 LIHEAP application page</a> lists April 23, 2027 as the season’s closing date. If you already received LIHEAP this season and have a heating emergency, contact the County Assistance Office. If you haven’t received a benefit this season, apply to be considered for a crisis grant. For overnight shelter and shuttle information, see the <a href='/news/allegheny-county-winter-shelter-pittsburgh-2026-2027'>Allegheny County winter shelter guide</a>. Families with minor children who need shelter tonight can call Allegheny Link at <a href='tel:+18667302368'>1-866-730-2368</a>.</p>", anchor="heat-shelter"),
    section("How do I check or report a water outage?", "<p>If Pittsburgh Water serves your address, check its <a href='https://www.pgh2o.com/projects-maintenance/service-outages'>service outage map</a> for active, upcoming and recently restored interruptions. For low or no water pressure, a suspected main break or a sewage backup, call Pittsburgh Water’s 24-hour emergency dispatch at <a href='tel:+14122552423'>412-255-2423</a> and press 1. <a href='https://www.pgh2o.com/report-an-issue'>Pittsburgh Water reporting instructions</a>.</p>", anchor="water"),
    section("Where can I get help with a past-due water bill?", "<p>For a Pittsburgh Water account, call <a href='tel:+14122552423'>412-255-2423</a> and choose option 5. Ask about debt forgiveness, monthly discounts and hardship grants. The Wire’s <a href='/news/pittsburgh-water-bill-help-debt-forgiveness'>Pittsburgh Water bill help guide</a> explains eligibility and what to ask when you call.</p>", anchor="water-bill"),
    section("How do I get a residential parking permit?", f"<p>Use the {link('https://www.pittsburghparking.com/Enforcement-and-Metered-Parking/Residential-Parking-Permit-Program', 'Pittsburgh Parking Authority’s permit program')} to check whether your address qualifies, see the required documents and apply. Check the signs on your side of the street for current hours and restrictions. For the November vote and affected blocks in Squirrel Hill North, see the Wire’s {link('/news/squirrel-hill-north-area-mm-parking-permit-expansion', 'Area MM parking permit coverage')}.</p>", anchor="parking"),
    section("Where can I check Pittsburgh bus and light rail detours?", f"<p>Open {link('https://www.rideprt.org/detours', 'Pittsburgh Regional Transit service alerts')} and select your bus or rail line. The page lists routes with active alerts. Read the dates, direction and affected stops before leaving.</p><p>For longer-term route changes, see the Wire’s {link('/news/pittsburgh-prt-bus-line-refresh-2027', '2027 Bus Line Refresh guide')}. It shows how to compare the future network with your current route.</p><p>For planned light rail work, see the Wire’s {link('/news/panhandle-bridge-rehabilitation-pittsburgh-light-rail-2027', 'Panhandle Bridge service guide')} for the single-track plan and where to check weekend shuttle dates.</p><p>Flying out of Pittsburgh? The Wire’s {link('/news/pittsburgh-airport-28x-bus-new-terminal', '28X Airport Flyer guide')} shows where to board at the terminal and how to check the last departure.</p>", anchor="transit-alerts"),
    section("Where can I check road work and bridge detours?", f"<p>Start with {link('https://www.pittsburghpa.gov/Business-Development/Mobility-and-Infrastructure/Maps', 'Pittsburgh’s mobility maps')} for project status and permitted obstructions. For Downtown closures, check {link('https://downtownpittsburgh.com/getting-around/construction-updates/', 'Pittsburgh Downtown Partnership’s construction updates')}. If you ride transit, check {link('https://www.rideprt.org/', 'Pittsburgh Regional Transit')} for changes affecting your route or stop.</p><p>For specific projects, see the Wire’s {link('/news/smithfield-street-phase-2-design-downtown-pittsburgh', 'Smithfield Street coverage')} or {link('/news/california-avenue-bridge-pittsburgh-lane-shift-rehabilitation', 'California Avenue Bridge guide')}.</p><p>The Wabash Tunnel is scheduled to close permanently Dec. 1, 2026. The {link('/news/wabash-tunnel-closure-proposal-prt-board-october-23-2026', 'Wabash Tunnel closure guide')} explains how to reach the park-and-ride, which PRT says will stay open.</p>", anchor="road-work"),
    section("Where do I report a pothole or broken streetlight?", f"<p>Use Pittsburgh 311 for non-emergency city concerns. A street address, cross street and clear description help staff identify the location. {link(REQUEST, 'How to file and track a 311 request')}.</p>", anchor="report-issue"),
    section("When will my trash or recycling be picked up?", f"<p>Use your address to find your normal route, then check the city’s latest holiday or service notice. Trash and recycling can have different calendars. {link(TRASH, 'Find your collection day and report a missed pickup')}.</p>", anchor="collection"),
    section("How do I find my assigned Pittsburgh public school?", f"<p>On the {link('https://www.pghschools.org/', 'Pittsburgh Public Schools website')}, choose <strong>Find a School</strong> under Quick Links and select the school year you’re checking. Enter and select your home address to see assignments by grade. For 2027–28, the district’s {link('https://www.pghschools.org/about/enrollment/welcome-wednesdays', 'SchoolSearch walkthrough')} explains how to see proposed Future-Ready assignments.</p><p>For questions about attendance zones, transportation and the transition for two East End schools, see the Wire’s {link('/news/pittsburgh-public-schools-future-ready-faison-november-30', 'Faison and Lincoln coverage')}.</p>", anchor="school-assignment"),
    section("How can I speak at a Pittsburgh Public Schools board hearing?", f"<p>Check the {link('https://www.pghschools.org/about/board-of-directors/home', 'Board of Directors calendar')} for the hearing date, then use the district’s {link('https://www.pghschools.org/about/board-of-directors/public-hearing-procedures', 'public hearing procedures')} to confirm eligibility and register. If you are commenting on a budget or school change, identify the school or program and the decision you want the board to address.</p><p>The Wire’s {link('/news/pittsburgh-public-schools-2027-budget-hearing-december-9', 'December 9 school budget hearing guide')} links to the preliminary budget and explains what to check before the vote.</p>", anchor="school-board"),
    section("How do I request to speak at an Allegheny County Council meeting?", f"<p>Find the session on the {link('https://www.alleghenycounty.us/Government/Row-Offices/County-Council/Council-Meetings', 'County Council meetings page')} and use its request-to-comment link. Confirm the deadline and whether the meeting takes public comment. To speak about a bill, note the file number on the county agenda and the action you want Council to take.</p><p>See the Wire’s {link('/news/allegheny-county-2027-budget-december-1-council', 'December 1 county budget coverage')} for the separate spending, capital and tax measures.</p>", anchor="county-council"),
    section("How do I sign up to speak at a Pittsburgh City Council hearing?", f"<p>Find the specific meeting in the {link('https://www.pittsburghpa.gov/City-Government/The-City-Council/Clerks-Office/Council-Meeting-Schedule', 'City Clerk’s meeting schedule')}. Check the meeting type, signup deadline and participation instructions before registering. If the hearing covers several proposals, note the Council file number so you can identify the item when you speak.</p><p>For a current example, see the Wire’s {link('/news/pittsburgh-2027-budget-hearing-december-10', 'December 10 city budget hearing guide')} for the speaker deadline and bills on the agenda.</p>", anchor="city-council"),
    section("How can I follow proposed changes to city services?", f"<p>The city’s operating budget covers ongoing services. The capital plan lists projects such as street and park improvements. {link('/news/pittsburgh-2027-budget-hearing-december-10', 'Follow Pittsburgh’s 2027 budget hearing and scheduled vote')}.</p>", anchor="city-budget"),
    section("Where can I see whether my street was plowed?", f"<p>The city publishes a vehicle dashboard and a route coverage map. Check both before drawing conclusions about a particular block. {link(SNOW, 'How to read Pittsburgh’s snow response maps')}.</p><p>For the Parkway and area interstates, {link(SNOW + '#highways', 'check winter conditions and restrictions through 511PA')}.</p><p>{link(SNOW_ANGELS, 'How to request volunteer sidewalk shoveling through Snow Angels')}.</p>", anchor="snow"),
])
write(REQUEST, "How to File and Track a Pittsburgh 311 Request",
      "Use Pittsburgh 311 to report non-emergency city issues and keep the ticket number for follow-up.", [
    section("What can I report?", f"<p>Pittsburgh 311 handles city service questions and non-emergency concerns such as potholes, streetlights, missed collection, and snow or ice issues. Confirm the issue is inside the City of Pittsburgh. {link(CITY + '/311', 'See Pittsburgh 311’s service information')}.</p>"),
    section("What should I include?", "<p>Give the exact location and describe what needs attention. For a street issue, note the nearest cross street and which side of the road it is on. For a missed pickup, specify trash or recycling and give the service address and scheduled day. For a streetlight, add a pole identifier if you can read it safely.</p>"),
    section("How do I submit and track it?", f"<p>Dial 311 from within the city or use the official online reporting link. Provide a valid email address if you want an emailed ticket number. Save that number with the request date so you can follow up on the same issue.</p><p>{link(CITY + '/311/Contacting-311', 'Open the City of Pittsburgh’s 311 contact and reporting options')}.</p>"),
    section("How do I report a blocked storm drain?", f"<p>For a clogged or damaged storm drain, give 311 the nearest address or intersection, the side of the street, and what you see at the grate. Pittsburgh Water also takes these reports through its dispatch line at <a href='tel:+14122552423'>412-255-2423</a>. {link('/news/pittsburgh-catch-basin-replacement-2027-storm-drains', 'Read about Pittsburgh’s 2027 catch basin replacements')} · {link('https://www.pgh2o.com/news-events/news/press-release/2026-10-20-pittsburgh-water-secures-136-million-pennvest-investment', 'Pittsburgh Water reporting options')}.</p>", anchor="storm-drains"),
    section("Can I look up past reports?", f"<p>Check your own ticket through the city’s 311 channels. If you are researching patterns across multiple streets, use {link('/guides/read-pittsburgh-311-request-records/', 'the Wire’s guide to public 311 records')}.</p>"),
])
write(TRASH, "Pittsburgh Trash and Recycling Pickup Schedule",
      "Find your city collection day by address, check holiday delays and report a missed pickup.", [
    section("Find your collection day", f"<p>Open the Collection Map section of the city’s schedule page. Its address tools identify the refuse and recycling days for a specific property. If you use a printed calendar, first confirm whether your address is in the Northern and Southern group or the Central and Eastern group.</p><p>{link(CITY + '/Trash-Recycling/Collection-Schedule-and-Newsletter', 'Open the city’s collection schedule and address lookup')}.</p>"),
    section("2027 collection calendar update", f"<p>The city says its 2027 printed newsletter is delayed while it adjusts the program. Regular service days stay the same. The schedule page now lists January and February recycling weeks for both collection areas. Match the week to your area and the pickup day to your street address, and check the listed holiday exceptions before setting out bins.</p><p>{link(CITY + '/Trash-Recycling', 'Read the city’s newsletter delay notice')}.</p>"),
    section("Does a holiday change my pickup?", "<p>Check the date-specific city notice as well as your normal day. The collection schedule explains that an observed collection holiday falling on or before your usual day generally moves that week’s pickup back one day. Follow the city’s latest notice if it lists a different arrangement for that week.</p>"),
    section("Christmas week pickup in 2026", f"<p>Christmas Day falls on Friday, December 25. Under the city’s published one-day holiday rule, a regular Friday pickup shifts to Saturday, December 26. Earlier weekday routes are outside that shift. If recycling is due for your address that week, check its date in the city’s address lookup. Check again before setting bins out in case the city issues a newer service notice.</p><p>{link(CITY + '/Trash-Recycling/Collection-Schedule-and-Newsletter', 'Check Christmas week dates on the city’s collection calendar')}.</p>"),
    section("January and February 2027 recycling", f"<p>The city lists Central and Eastern recycling rounds for January 11–15 and 25–29, and February 8–12 and 22–26. Northern and Southern rounds include January 4–8, February 1–5 and February 15–19.</p><p>For Central and Eastern routes, the city lists a January 1 pause and January 2 resumption. For Northern and Southern routes, it lists a January 18–23 collection window with a holiday adjustment. Use the city’s address lookup to confirm your pickup date during that week. If the lookup and the holiday notice give different dates, call 311 with your address and ask for the collection date before setting out recycling. {link(CITY + '/Trash-Recycling/Collection-Schedule-and-Newsletter', 'See the city’s January and February notice and collection map')}.</p>"),
    section("What if the truck skipped my pickup?", f"<p>Confirm the date, whether your material was eligible for curbside collection, and when it was set out. If it was a missed city pickup, report it with your address and the type of material. {link(REQUEST, 'File a Pittsburgh 311 request')}.</p>"),
    section("Can I put furniture or electronics out with the trash?", f"<p>Check the city’s bulk pickup instructions before setting out furniture or other large items. TVs and computers need a separate disposal route. {link(CITY + '/Trash-Recycling/Curbside-Pick-Up', 'Check curbside and bulk rules')} · {link(CITY + '/Trash-Recycling/Drop-Off-Info-Additional-Resources/Waste-Disposal-Resources', 'Find disposal options for excluded items')}.</p>"),
])
write(SNOW, "Pittsburgh Snow Plow Map and Street Treatment",
      "Find the city’s snow response maps, understand gaps in the coverage and report a street that still needs treatment.", [
    section("Which map should I use?", f"<p>The vehicle dashboard shows a selection of trucks and their route history. The city says locations are delayed and some treated routes are missing. For a block-level check, also open the separate Snow Route Coverage map on the same page. Its colored lines indicate where vehicles have traveled during treatment.</p><p>{link(CITY + '/Snow-Removal/Snow-Response-Updates', 'Open both city snow response maps')}.</p>"),
    section("How do I check the Parkway or an interstate?", f"<p>Open {link('https://www.511pa.com/', '511PA')} before leaving home. Find the stretch you plan to drive, such as I-376 on the Parkway East or West, I-279 on the Parkway North, or I-79. Look for incidents and closures, then check nearby cameras and any winter conditions shown for your route. PennDOT’s winter tools also show where the agency’s plows are working and when state-maintained roadways were last plowed. Check the city maps above for the city streets that connect you to the highway.</p><p>If you’re driving a commercial vehicle, open the Vehicle Restrictions menu in 511PA and check the affected stretch, start time and vehicle category. PennDOT also lists the restriction tiers and offers alerts. {link('https://www.pa.gov/agencies/penndot/traveling-in-pa/winter/winter-event-vehicle-restrictions', 'PennDOT winter vehicle restrictions')}.</p>", anchor="highways"),
    section("Does a blank street mean it was skipped?", "<p>A blank line can reflect missing dashboard data. Check the coverage map and the timestamp, then compare nearby blocks. A route line records vehicle travel and cannot confirm the current condition of the road surface. The city specifically flags missing dashboard data for some already-treated routes in Brookline, Highland Park and Squirrel Hill. If you live in one of those neighborhoods, start with the separate Snow Route Coverage map.</p>"),
    section("When can I report a street that still needs treatment?", f"<p>The city asks residents to wait until 24 hours after snowfall ends before reporting a street that still has not been plowed or salted. For an icy roadway, the city lists 311 or 412-255-2621. When reporting either issue, include the street, cross streets and affected stretch. {link(CITY + '/Snow-Removal/Snow-Ice', 'Read the city’s snow and ice guidance')} · {link(REQUEST, 'File a Pittsburgh 311 request')}.</p>"),
    section("Where can I get help shoveling my sidewalk?", f"<p>Eligible residents within city limits can request a volunteer through the city’s Snow Angels program. {link(SNOW_ANGELS, 'Check eligibility, request help or volunteer')}.</p>"),
])
write(RENT, "Pittsburgh Rental Assistance and Eviction Prevention",
      "Find the ACTION-Housing intake number, check city and county options, and gather documents for screening.", [
    section("Where should I start?", "<p>Call ACTION-Housing at <a href='tel:+14122480021'>412-248-0021</a> or email <a href='mailto:rentalassistance@actionhousing.org'>rentalassistance@actionhousing.org</a>. ACTION-Housing says its drop-in center closed June 30, 2026, and intake continues by phone and email. Ask which programs cover your address and what documentation they need. Assistance depends on eligibility and available funding.</p>", anchor="rental-assistance-intake"),
    section("Where can I find winter shelter tonight?", "<p>See the Wire’s <a href='/news/allegheny-county-winter-shelter-pittsburgh-2026-2027'>winter shelter guide</a> for adult shelter listings and shuttle information. Families with minor children who need a safe place tonight should call Allegheny Link at <a href='tel:+18667302368'>1-866-730-2368</a>.</p>"),
    section("What does the City of Pittsburgh program cover?", "<p>The URA’s Housing Stabilization Program lists up to $6,000 in short-term help for eligible renters within city limits. Its published income limit is 50% of area median income, and households can apply once every three years. Confirm your municipality by street address and ask the intake team which income limit applies to your household size.</p><p><a href='https://www.ura.org/pages/housing-stabilization-program'>Read the URA program requirements</a> · <a href='/municipalities/'>Check your municipality</a></p>"),
    section("What if I live elsewhere in Allegheny County?", "<p>The Allegheny Housing Stabilization Collaborative uses the same ACTION-Housing intake contacts and lists rental assistance, mediation and legal support. It applies its own screening criteria. Tell intake your municipality and whether you have a filed eviction case or a completed mediation agreement so the team can direct you to applicable services.</p><p><a href='https://actionhousing.org/our-services/allegheny-housing-stabilization-collaborative/'>Check the collaborative’s intake and eligibility information</a>.</p>"),
    section("Who can help if I have an eviction notice or court date?", "<p>Allegheny Connect directs renters with a filed eviction case to Neighborhood Legal Services at <a href='tel:+14122556700'>412-255-6700</a>. If a case has yet to be filed, the county lists Just Mediation Pittsburgh at <a href='tel:+14122280730'>412-228-0730</a>. Mediation requires the landlord’s participation. For help locating resources elsewhere in Allegheny County, call <a href='tel:211'>211</a>.</p><p><a href='https://connect.alleghenycounty.us/housing-shelter/rent-and-utility-resources/'>See Allegheny Connect’s eviction and utility resources</a>.</p>"),
    section("How can I follow proposed funding changes?", "<p>For the proposed 2027 allocations and public meeting details, see the Wire’s <a href='/news/pittsburgh-housing-opportunity-fund-2027-december-meeting'>Housing Opportunity Fund coverage</a>. For current availability, contact the intake team using the information above.</p>"),
    section("Where can I get help with heating bills?", "<p>Pennsylvania’s 2026–27 LIHEAP cash grant season runs through <strong>April 23, 2027</strong>. Eligible renters and homeowners can apply through COMPASS or submit a paper application. The state lists one-time grants of $200 to $1,000 paid to the energy provider. If you have a heating emergency and already received a benefit this season, contact the county assistance office. If you have yet to receive one, apply to be considered for crisis assistance. <a href='https://www.pa.gov/services/dhs/apply-for-the-low-income-home-energy-assistance-program-liheap'>State application and crisis instructions</a>.</p><p>The state lists the Allegheny LIHEAP office at 5947 Penn Avenue, fourth floor, with an entrance at Kirkwood Street and North Highland Avenue. Call <a href='tel:+14125620330'>412-562-0330</a> to confirm intake or hours. <a href='https://www.pa.gov/agencies/dhs/contact/cao-information'>County assistance office directory</a>.</p>", anchor="heating-assistance"),
    section("What should I gather before screening?", "<p>Gather a signed lease, proof of income such as pay stubs or benefits letters, and any eviction notice, docket information or completed mediation agreement you have. Keep the intake reply and respond promptly if the provider asks for another document. Free interpretation is available through the city program’s screening process.</p>"),
])
routes = (HELP, REQUEST, TRASH, SNOW, RENT)
sitemap = ROOT / "sitemap.xml"
xml = sitemap.read_text(encoding="utf-8")
reviewed_dates = {HELP: "2026-11-28", RENT: "2026-11-28"}
entries = []
for route in routes:
    location = f"<loc>{SITE}{route}</loc>"
    if location in xml:
        continue
    lastmod = f"<lastmod>{reviewed_dates[route]}</lastmod>" if route in reviewed_dates else ""
    entries.append(f"  <url>{location}{lastmod}</url>\n")
entries = "".join(entries)
sitemap.write_text(xml.replace("</urlset>", entries + "</urlset>", 1), encoding="utf-8")

home = ROOT / "index.html"
html = home.read_text(encoding="utf-8")
anchor = '<!-- buyer-intent-release:start -->'
if f'href="{HELP}"' not in html:
    assert anchor in html, "Homepage content insertion point missing"
    block = f'<section class="section" aria-labelledby="resident-help"><div class="wrap container prose"><h2 id="resident-help">Everyday Pittsburgh questions</h2><p>{link(HELP, "Resident FAQ")} · {link(REQUEST, "Report a city issue")} · {link(TRASH, "Find trash and recycling days")} · {link(SNOW, "Check snow plow routes")}</p></div></section>\n'
    home.write_text(html.replace(anchor, block + anchor, 1), encoding="utf-8")
