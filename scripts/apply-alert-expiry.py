"""Archive elapsed notices and timed events without removing their pages."""
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import build_site

SCRIPT = '<script src="/js/alert-expiry.js?v=20261210" defer></script>'


def add_expiry_script(page):
    page = re.sub(r'<script src="/js/alert-expiry\.js[^"]*" defer></script>', '', page)
    return page.replace('</body>', SCRIPT + '</body>')


def apply(now=None):
    entries = json.loads((ROOT / 'scripts/alert-expiry.json').read_text())
    now = now or datetime.now(ZoneInfo('America/New_York'))
    ends = {slug: value['event_ends_at'] if isinstance(value, dict) else value
            for slug, value in entries.items()}
    elapsed = {slug for slug, end in ends.items() if now >= datetime.fromisoformat(end)}
    articles = build_site.scan_articles(str(ROOT))
    current = []
    for article in articles:
        slug = article['slug']
        if slug not in elapsed:
            current.append({**article, 'promotion_expires': ends.get(slug)})
    if len(current) < 3:
        raise ValueError('Too few current articles to refresh homepage')
    build_site.update_homepage(str(ROOT), current)
    homepage = ROOT / 'index.html'
    homepage.write_text(add_expiry_script(homepage.read_text()))

    for slug, end in ends.items():
        page = ROOT / 'news' / slug / 'index.html'
        html = re.sub(r'<!-- alert-status:start -->.*?<!-- alert-status:end -->', '',
                      page.read_text(), flags=re.S)
        is_event = isinstance(entries[slug], dict)
        kind = ' data-alert-kind="event"' if is_event else ''
        if is_event:
            status = 'Event date passed' if slug in elapsed else 'Scheduled event'
            note = ('This story covers a past event. Check the organizer for future dates.'
                    if slug in elapsed else 'Check the organizer for any schedule changes.')
        else:
            status = 'Coverage window ended' if slug in elapsed else 'Time-sensitive notice'
            note = ('This notice’s published coverage window has ended. It remains available as an archive; this does not establish that the road, trail or service is now operating normally. Check the linked operator for current conditions.'
                    if slug in elapsed else 'This notice describes a published date window. Confirm current conditions and instructions with the linked authority.')
        banner = (f'<!-- alert-status:start --><aside class="article-deck" data-alert-expires="{end}"{kind}>'
                  f'<strong>{status}.</strong> {note}</aside><!-- alert-status:end -->')
        html, count = re.subn(r'(<article class="article-body"[^>]*>)',
                              lambda match: match[1] + banner, html, count=1)
        if not count:
            raise ValueError('Missing article body: ' + slug)
        page.write_text(add_expiry_script(html))
    print('Notice windows checked; elapsed alerts removed from homepage promotion, all story pages retained.')


if __name__ == '__main__':
    apply()
