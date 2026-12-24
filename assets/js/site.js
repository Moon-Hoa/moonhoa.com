(() => {
  const dismiss = document.getElementById('reminder-dismiss');
  dismiss?.addEventListener('click', () => {
    document.getElementById('reminder-text').textContent = 'Your request to dismiss this reminder has been received and will be considered at the next Board meeting.';
    document.getElementById('reminder-text').focus();
    dismiss.remove();
  });

  // Approximate illuminated fraction from the mean synodic month (good to a few percent).
  const age = ((Date.now() - Date.UTC(2000, 0, 6, 18, 14)) / 864e5) % 29.530588853;
  const lit = Math.round((1 - Math.cos((2 * Math.PI * age) / 29.530588853)) * 50);
  const set = (sel, text) => document.querySelectorAll(sel).forEach((el) => { el.textContent = text; });
  set('[data-illumination]', lit + '%');
  set('[data-position]', lit > 90 ? 'Excessive' : lit < 10 ? 'Neglected' : 'Noted');
  document.querySelectorAll('[data-days-since]').forEach((el) => {
    el.textContent = Math.max(0, Math.floor((Date.now() - Date.parse(el.dataset.daysSince)) / 864e5));
  });

  // /report/?violation=Howling opens the Tally form with that violation chosen.
  const violation = new URLSearchParams(location.search).get('violation');
  if (violation) document.querySelectorAll('a[data-prefill]').forEach((a) => {
    a.search = new URLSearchParams({ violation });
  });

  document.querySelectorAll('[data-share]').forEach((btn) => btn.addEventListener('click', async () => {
    const url = btn.dataset.share;
    try {
      if (navigator.share) { await navigator.share({ title: document.title, url }); return; }
      await navigator.clipboard.writeText(url);
      btn.textContent = 'Link Copied — File Responsibly';
    } catch (e) {
      if (e.name !== 'AbortError') btn.textContent = url;
    }
  }));
})();
