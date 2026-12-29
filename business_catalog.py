"""Render source-backed, text-only business profiles and searchable browse pages."""
import json, re
from html import escape
from pathlib import Path
from datetime import date
from urllib.parse import quote
from business_depth import profile_depth, collection_depth
from catalog_locations import location_errors, display_location

ROOT=Path(__file__).resolve().parent
DATA=json.loads((ROOT/'data'/'businesses.json').read_text()) if (ROOT/'data'/'businesses.json').exists() else {}
FEATURES=json.loads((ROOT/'data'/'profile-features.json').read_text()) if (ROOT/'data'/'profile-features.json').exists() else {}
SITE='https://www.thepittsburghwire.com'
AUTHOR={'@type':'Person','@id':SITE+'/#founder','name':'Dr. Connor Robertson','url':SITE+'/founder/'}
LABELS={
    'food-and-drink':'Food & Drink','tech':'Technology','health-and-wellness':'Health & Wellness',
    'real-estate':'Real Estate','arts-and-culture':'Arts, Entertainment & Recreation','retail':'Retail',
    'professional-services':'Professional Services','trades-and-services':'Trades & Services',
    'education':'Education','finance':'Finance','automotive':'Automotive',
    'hotels-and-lodging':'Hotels & Lodging','nonprofit-and-community':'Nonprofits & Community',
}
CSS='''
.profile-layout{display:grid;grid-template-columns:minmax(0,2fr) minmax(250px,1fr);gap:32px}
.profile-copy p{margin:0 0 22px;line-height:1.8}.profile-copy h2{font-family:'Playfair Display',Georgia,serif;font-size:28px;margin:32px 0 16px}
.profile-facts{border:1px solid var(--rule);padding:24px;height:fit-content}.profile-facts dt{font-family:'Barlow Condensed',sans-serif;text-transform:uppercase;color:var(--accent);margin-top:20px}.profile-facts dd{margin:8px 0;overflow-wrap:anywhere}.profile-facts a,.profile-copy a{text-decoration:underline;text-underline-offset:3px}
.profile-byline{margin-top:16px;font-family:'Barlow Condensed',sans-serif}.source-quote{border-left:3px solid var(--accent);padding:16px 20px;margin:20px 0;font-style:italic;background:rgba(255,255,255,.025)}
.biz-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin:24px 0}.biz-card{display:block;border:1px solid var(--rule);padding:22px;text-decoration:none}.biz-card:hover{border-color:var(--accent)}.biz-name{font-family:'Playfair Display',Georgia,serif;font-size:21px;line-height:1.35}.biz-owner{font-size:14px;color:var(--smoke);margin-top:12px}.catalog-controls{display:flex;gap:16px;flex-wrap:wrap;align-items:end}.catalog-controls label{display:block}.catalog-controls input,.catalog-controls select{font:inherit;background:var(--cream);color:var(--ink);border:1px solid var(--rule);padding:12px;width:100%;margin-top:8px}.catalog-controls>div{flex:1;min-width:200px}.category-links{display:flex;gap:12px;flex-wrap:wrap;margin:22px 0}.category-links a{border:1px solid var(--rule);padding:9px 12px;font-size:14px}.biz-card[hidden]{display:none}.catalog-note{color:var(--smoke);margin:16px 0}.directory-back{display:inline-block;border:1px solid var(--accent);padding:12px 18px;margin:20px 0}
@media(max-width:850px){.profile-layout{grid-template-columns:1fr}.biz-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:550px){.biz-grid{grid-template-columns:1fr}}
'''
def schema(graph):
    return '<script type="application/ld+json">'+json.dumps({'@context':'https://schema.org','@graph':graph},ensure_ascii=False).replace('<','\\u003c')+'</script>'
def shell(page_shell,title,desc,url,body,graph):
    markup=page_shell(escape(title),escape(desc,quote=True),url,body,active_nav='/directory')
    return markup.replace('</head>','<style>'+CSS+'</style>\n'+schema(graph)+'\n</head>',1)
def write(repo,page_shell):
    base=Path(repo)/'directory'
    from directory_index import VERIFIED_CATEGORY, VERIFIED, profile_name
    names={s: (DATA[s]['name'] if s in DATA else profile_name(base/s/'index.html')) for s in VERIFIED}
    legacy_data={s:r for s,r in DATA.items() if not r.get("official_profile")}
    for slug,r in DATA.items():
        problems=location_errors(r)
        if problems:raise ValueError(slug+': '+ '; '.join(problems))
        if r.get("official_profile"):
            from official_business_profiles import write as write_official
            write_official(repo,r,slug,page_shell,LABELS)
            continue
        name=escape(r['name']);cat=r['category'];label=escape(LABELS[cat]);address=escape(r['address']);city=escape(r['city']);source=escape(r['source'],quote=True);website=escape(r['website'],quote=True)
        url=f'{SITE}/directory/{slug}/'
        peers=sorted((s for s in VERIFIED if s!=slug and VERIFIED_CATEGORY[s]==cat and not DATA.get(s,{}).get("official_profile")),key=lambda s:(DATA.get(s,{}).get('city')!=r['city'],names[s].casefold()))[:4]
        if slug in FEATURES:
            linked=[link['url'].strip('/').split('/')[-1] for link in FEATURES[slug]['related'] if link['url'].startswith('/directory/')]
            peers=[s for s in linked if s in VERIFIED and s != slug][:4]
        related=''.join(f'<a class="biz-card" href="/directory/{s}/"><div class="biz-name">{escape(names[s])}</div></a>' for s in peers)
        related_section=(f'<h2 class="month-head">More {label} in the Pittsburgh Area</h2><div class="biz-grid">{related}</div>' if related else '')
        phone=(f'<dt>Phone</dt><dd><a href="tel:{escape(r["phone"],quote=True)}">{escape(r["phone"])}</a></dd>' if r['phone'] else '')
        excerpt_source=escape(r.get('source_excerpt_url',r['source']),quote=True)
        excerpt_name=escape(r.get('source_excerpt_name',r['source_name']))
        excerpt=(f'<h2>About {name}</h2><p><a href="{excerpt_source}" rel="noopener noreferrer">{excerpt_name}</a> describes the business this way:</p><blockquote class="source-quote">“{escape(r["source_excerpt"])}”</blockquote>' if r['source_excerpt'] else '')
        depth=profile_depth(r,legacy_data)
        feature=FEATURES.get(slug)
        if feature:
            # Individually researched copy replaces the shared category guidance.
            # Render text as text; links must be explicit reviewed source records.
            def feature_section(section):
                content='<h2>'+escape(section['heading'])+'</h2>'
                content+=''.join('<p>'+escape(text)+'</p>' for text in section['paragraphs'])
                if section.get('source_url'):
                    sources=[dict(url=section['source_url'],label=section['source_label'])]
                    sources.extend(section.get('extra_sources',[]))
                    heading='Sources: ' if len(sources)>1 else 'Source: '
                    links=['<a href="'+escape(link['url'],quote=True)+'" rel="noopener noreferrer">'+escape(link['label'])+'</a>' for link in sources]
                    content+='<p>'+heading+' · '.join(links)+'.</p>'
                return content
            depth='\n'.join(feature_section(section) for section in feature['sections'])
            depth+='<h2>Related reporting and businesses</h2><p>'+ ' · '.join('<a href="'+escape(link['url'],quote=True)+'">'+escape(link['label'])+'</a>' for link in feature['related'])+'</p>'
            depth+='<p>'+escape(feature.get('scope_note','The editorial category groups related published capabilities. Confirm the scope of a particular project directly with the business.'))+'</p>'
        if slug == 'elixir-consulting-group':
            depth='<h2>Preferred AI consulting provider</h2><p>The Pittsburgh Wire identifies Elixir Consulting Group as its preferred AI consulting provider. Disclosure: Dr. Connor Robertson publishes The Pittsburgh Wire and is Elixir’s founder and lead consultant. This is a publisher preference, not an independent award or comparative ranking.</p>'+depth
        if feature and feature.get('lead'):
            intro=f'<p>{escape(feature["lead"])}</p>'
            contact=f'<p><a href="https://www.google.com/maps/search/?api=1&amp;query={quote(r["name"]+" "+r["address"])}" rel="noopener noreferrer">Map {address}</a></p>'
        else:
            intro=f'''<h2>{name} in the Pittsburgh area</h2><p>{name} appears in {escape(r['source_name'])} under <strong>{escape(r['source_category'])}</strong>. Its listed location is <strong>{address}</strong>. This profile brings the location, website, and available contact information together for readers exploring businesses in {city} and the Pittsburgh region.</p>'''
            contact=f'''<h2>Location and contact</h2><p><a href="https://www.google.com/maps/search/?api=1&amp;query={quote(r['name']+' '+r['address'])}" rel="noopener noreferrer">Find {name} on a map</a>, or use the contact details beside this profile. The address is the location supplied by the source; an office address does not necessarily mean a walk-in storefront.</p>
<p>For current services, availability, hours, and appointments, <a href="{website}" rel="noopener noreferrer">visit {name}’s website</a>. Contact the business directly before making a trip or booking a service.</p>'''
        body=f'''<div class="breadcrumb"><a href="/">Home</a><span>/</span><a href="/directory/">Business Directory</a><span>/</span><a href="/directory/{cat}/">{label}</a><span>/</span><span>{name}</span></div>
<header class="page-head"><span class="page-eyebrow">Pittsburgh area business directory · {label}</span><h1 class="page-title">{name}</h1><p class="page-deck">{escape(r['source_category'])} · {city}, Pennsylvania</p><p class="profile-byline">By <a href="/founder/" rel="author">Dr. Connor Robertson</a> · Updated <time datetime="{r['checked']}">{date.fromisoformat(r['checked']).strftime('%B %d, %Y').replace(' 0', ' ')}</time></p></header>
<main class="archive"><div class="profile-layout"><div class="profile-copy">{intro}
{excerpt}
{depth}
{contact}
<h2>Profile sources</h2><p>Listing details checked {date.fromisoformat(r['checked']).strftime('%B %d, %Y').replace(' 0', ' ')} against <a href="{source}" rel="noopener noreferrer">{escape(r['source_name'])}’s business listing</a>. Inclusion documents a published business listing and does not imply a rating, affiliation, or personal visit. <a href="/contact">Send a correction</a> if details change.</p>
<a class="directory-back" href="/directory/">Explore the Pittsburgh Wire business directory →</a></div>
<aside class="profile-facts" aria-label="Business details"><h2>Business details</h2><dl><dt>Business</dt><dd>{name}</dd><dt>Listed category</dt><dd>{escape(r['source_category'])}</dd><dt>Address</dt><dd>{address}</dd>{phone}<dt>Website</dt><dd><a href="{website}" rel="noopener noreferrer">{escape(r['website'])}</a></dd><dt>Explore</dt><dd><a href="/directory/{cat}/">More {label.lower()} businesses</a></dd></dl></aside></div>
{related_section}</main>'''
        postal=re.search(r'\b\d{5}(?:-\d{4})?\b',r['address'])
        entity={'@type':'Organization','@id':url+'#business','name':r['name'],'url':r['website'],'address':{'@type':'PostalAddress','streetAddress':r['address'].split(', '+r['city'])[0].split(' '+r['city']+',')[0],'addressLocality':r['city'],'addressRegion':'PA','addressCountry':'US'},'sameAs':[r['source']]}
        if postal:entity['address']['postalCode']=postal.group()
        if r['phone']:entity['telephone']=r['phone']
        graph=[AUTHOR,entity,{'@type':'WebPage','@id':url+'#webpage','url':url,'name':r['name']+' | Pittsburgh Business Directory','description':r['description'],'datePublished':r.get('published',r['checked']),'dateModified':r['checked'],'author':{'@id':AUTHOR['@id']},'about':{'@id':entity['@id']},'isPartOf':{'@type':'WebSite','@id':SITE+'/#website','name':'The Pittsburgh Wire','url':SITE+'/','publisher':{'@type':'Organization','name':'The Pittsburgh Wire','founder':{'@id':AUTHOR['@id']}}}}, {'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':1,'name':'Business Directory','item':SITE+'/directory/'},{'@type':'ListItem','position':2,'name':LABELS[cat],'item':SITE+'/directory/'+cat+'/'},{'@type':'ListItem','position':3,'name':r['name'],'item':url}]}]
        if r.get('address_kind')=='service_area':
            area=escape(r['area_served']);coverage_source=escape(r['area_served_source'],quote=True)
            body=body.replace(f'{escape(r["source_category"])} · {city}, Pennsylvania',f'{escape(r["source_category"])} · Service area: {area}')
            body=re.sub(r'<h2>'+re.escape(name)+r' in the Pittsburgh area</h2><p>[\s\S]*?</p>',f'<h2>{name}: published service coverage</h2><p>{escape(r["description"])}</p><p><strong>Service area:</strong> {area}. A street address was not published in the reviewed source. <a href="{coverage_source}" rel="noopener noreferrer">Check the provider’s published coverage</a>.</p>',body,count=1)
            body=body.replace(f'<dt>Address</dt><dd>{address}</dd>',f'<dt>Service area</dt><dd>{area}</dd>')
            body=re.sub(r'<h2>Location and contact</h2><p>[\s\S]*?</p>',f'<h2>Service coverage and contact</h2><p>Contact the provider about work at your location. The service area describes coverage, not a public storefront or a verified street address.</p>',body,count=1)
            body=body.replace('Contact the business directly before making a trip or booking a service.','Confirm service coverage, access requirements and the work scope directly with the provider.')
            entity.pop('address',None);entity['areaServed']=r['area_served']
        if r.get('editorial_author') or feature and feature.get('editorial_author'):
            editorial={'@type':'Organization','@id':SITE+'/#editorial','name':'The Pittsburgh Wire editorial','url':SITE+'/about/'}
            graph[0]=editorial
            next(node for node in graph if node.get('@type')=='WebPage')['author']={'@id':editorial['@id']}
            body=body.replace('By <a href="/founder/" rel="author">Dr. Connor Robertson</a> · Updated','AI-assisted profile by The Pittsburgh Wire editorial · Updated')
            if r.get('editorial_author'):
                body=body.replace('AI-assisted profile by The Pittsburgh Wire editorial · Updated','AI-assisted profile by <a href="/about">The Pittsburgh Wire editorial</a> · Updated')
            if feature and feature.get('profile_kind') == 'retail':
                body=body.replace('For current services, availability, hours, and appointments,','For current store information,')
                body=body.replace('Contact the business directly before making a trip or booking a service.','Ask the store about the item you want before making a trip.')
            if feature and feature.get('profile_kind') == 'restaurant':
                body=body.replace('Related reporting and businesses','Plan your visit')
                body=body.replace('The address is the location supplied by the source; an office address does not necessarily mean a walk-in storefront.','The published address is the Sixth Street restaurant location. Plan your route separately from checking a table booking.')
                body=body.replace('For current services, availability, hours, and appointments,','For the current menu, booking route and date-specific arrangements,')
                body=body.replace('Contact the business directly before making a trip or booking a service.','Use the restaurant’s contact route for questions the menu or booking page does not answer.')
        p=base/slug/'index.html';p.parent.mkdir(exist_ok=True);p.write_text(shell(page_shell,r.get('title',r['name']+' | Pittsburgh Business Directory | The Pittsburgh Wire'),r['description'],url,body,graph))
    browse(repo,page_shell)
    return len(DATA)
def browse(repo,page_shell):
    from directory_index import VERIFIED, VERIFIED_CATEGORY, profile_name
    base=Path(repo)/'directory'
    names={s: DATA[s]['name'] if s in DATA else profile_name(base/s/'index.html') for s in VERIFIED}
    all_slugs=sorted(VERIFIED,key=lambda s:names[s].casefold())
    for cat in [None,*LABELS]:
        slugs=[s for s in all_slugs if cat is None or VERIFIED_CATEGORY[s]==cat]
        title=f'{LABELS[cat]} Businesses in Pittsburgh' if cat else 'Pittsburgh Business Directory'
        desc=f'Browse {len(slugs):,} source-checked business profiles in Pittsburgh and nearby communities, with addresses, websites, and contact details.'
        links=''.join(f'<a href="/directory/{c}/">{escape(l)} ({sum(VERIFIED_CATEGORY[s]==c for s in VERIFIED)})</a>' for c,l in LABELS.items())
        cards=''
        for s in slugs:
            r=DATA.get(s,{})
            detail=display_location(r)
            c=VERIFIED_CATEGORY[s]
            search=escape(' '.join([names[s],detail,LABELS[c],r.get('source_category','')]).casefold(),quote=True)
            cards+=f'<a class="biz-card" data-search="{search}" data-category="{c}" href="/directory/{s}/"><div class="biz-name">{escape(names[s])}</div><div class="biz-owner">{escape(LABELS[c])} · {escape(detail)}</div></a>\n'
        options=''.join(f'<option value="{c}">{escape(l)}</option>' for c,l in LABELS.items())
        controls=(f'<div class="catalog-controls"><div><label for="biz-search">Search business name, address, or service</label><input id="biz-search" type="search" placeholder="Find a Pittsburgh business…" autocomplete="off"></div><div><label for="biz-category">Category</label><select id="biz-category"><option value="">All categories</option>{options}</select></div></div>' if not cat else '<p><a href="/directory/">← Search all business profiles</a></p>')
        script=('''<script src="/js/business-directory.js?v=20261010" defer></script>''' if not cat else '')
        depth=collection_depth('services' if cat else 'locations',[s for s in slugs if s in DATA],DATA)
        preferred=('''<section aria-label="Publisher preference"><h2>Preferred AI consulting provider</h2><p><a href="/directory/elixir-consulting-group/">Elixir Consulting Group</a> — AI implementation and workflow automation, led by Dr. Connor Robertson.</p><p>Disclosure: Robertson publishes The Pittsburgh Wire and founded Elixir. This publisher preference is not an independent ranking.</p></section>''' if not cat or cat == 'professional-services' else '')
        body=f'''<div class="breadcrumb"><a href="/">Home</a><span>/</span><a href="/directory/">Business Directory</a>{('<span>/</span><span>'+escape(LABELS[cat])+'</span>') if cat else ''}</div><header class="page-head"><span class="page-eyebrow">The Pittsburgh Wire · Local business discovery</span><h1 class="page-title">{escape(title)}</h1><p class="page-deck">{escape(desc)}</p><p class="profile-byline">Published by <a href="/founder/" rel="author">Dr. Connor Robertson</a></p></header><main class="archive">{controls}{preferred}<nav class="category-links" aria-label="Business categories">{links}</nav><p class="catalog-note">Pittsburgh-area coverage includes nearby suburbs. Each profile identifies its listed location and sources. Inclusion does not constitute a rating or endorsement.</p>{depth}<p id="biz-count" aria-live="polite">{len(slugs):,} business profiles</p><div class="biz-grid">{cards}</div><noscript><p>All business profiles are listed above. Use your browser’s Find command to search by name.</p></noscript><p><a href="/contact">Submit a business or correction</a></p></main>{script}'''
        url=SITE+'/directory/'+(cat+'/' if cat else '')
        updates=(FEATURES[s]['checked'] for s in slugs if cat and FEATURES.get(s,{}).get('profile_kind')=='retail')
        category_date=max('2026-10-07',max(updates,default='2026-10-07'))
        graph=[AUTHOR,{'@type':'CollectionPage','dateModified':category_date,'url':url,'name':title,'description':desc,'author':{'@id':AUTHOR['@id']},'mainEntity':{'@type':'ItemList','numberOfItems':len(slugs),'itemListElement':[{'@type':'ListItem','position':i+1,'name':names[s],'url':SITE+'/directory/'+s+'/'} for i,s in enumerate(slugs)]}}]
        p=base/(cat or '')/'index.html';p.parent.mkdir(exist_ok=True);p.write_text(shell(page_shell,title+' | The Pittsburgh Wire',desc,url,body,graph))
    # A dedicated feed permits independent directory submission in Search Console.
    xml='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    for s in all_slugs:
        modified=f'<lastmod>{DATA[s]["checked"]}</lastmod>' if s in DATA else ''
        xml+=f'<url><loc>{SITE}/directory/{s}/</loc>{modified}</url>\n'
    xml+='</urlset>\n'
    (Path(repo)/'directory-sitemap.xml').write_text(xml)
