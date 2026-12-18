(() => {
  function refresh() {
    const now = Date.now();
    let nextExpiry = Infinity;
    for (const promotion of document.querySelectorAll('[data-alert-promotion-expires]')) {
      const expires = Date.parse(promotion.dataset.alertPromotionExpires);
      if (!Number.isFinite(expires)) continue;
      if (expires <= now) promotion.remove();
      else nextExpiry = Math.min(nextExpiry, expires);
    }
    for (const notice of document.querySelectorAll('[data-alert-expires]')) {
      const expires = Date.parse(notice.dataset.alertExpires);
      if (!Number.isFinite(expires)) continue;
      if (expires > now) {
        nextExpiry = Math.min(nextExpiry, expires);
        continue;
      }
      const isEvent = notice.dataset.alertKind === 'event';
      const label = document.createElement('strong');
      label.textContent = isEvent ? 'Event date passed. ' : 'Coverage window ended. ';
      const message = isEvent
        ? 'This story covers a past event. Check the organizer for future dates.'
        : 'This notice’s published coverage window has ended. It remains available as an archive; this does not establish that the road, trail or service is now operating normally. Check the linked operator for current conditions.';
      notice.replaceChildren(label, document.createTextNode(message));
    }
    if (Number.isFinite(nextExpiry)) {
      setTimeout(refresh, Math.min(nextExpiry - now, 2_147_483_647));
    }
  }
  refresh();
})();
