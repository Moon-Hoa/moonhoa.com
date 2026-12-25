(() => {
  const dismiss = document.getElementById('reminder-dismiss');
  dismiss?.addEventListener('click', () => {
    document.getElementById('reminder-text').textContent = 'Your request to dismiss this reminder has been received and will be considered at the next Board meeting.';
    document.getElementById('reminder-text').focus();
    dismiss.remove();
  });

  // The Moon's elongation from the Sun in degrees: 0 new, 90 first quarter, 180 full, 270 last quarter.
  // Short form of Meeus, Astronomical Algorithms, ch. 48; good to well under a percent of illumination.
  const moonAngle = (ms) => {
    const t = (ms / 864e5 + 2440587.5 - 2451545) / 36525;
    const sin = (deg) => Math.sin((deg * Math.PI) / 180);
    const d = 297.8501921 + 445267.1114034 * t; // mean elongation
    const m = 357.5291092 + 35999.0502909 * t; // Sun's mean anomaly
    const n = 134.9633964 + 477198.8675055 * t; // Moon's mean anomaly
    const e = d + 6.289 * sin(n) - 2.1 * sin(m) + 1.274 * sin(2 * d - n) + 0.658 * sin(2 * d) + 0.214 * sin(2 * n) + 0.11 * sin(d);
    return ((e % 360) + 360) % 360;
  };
  const angle = moonAngle(Date.now());
  const cos = Math.cos((angle * Math.PI) / 180);
  const lit = Math.round((1 - cos) * 50);
  // Exact phases get about half a day either side; the rest of the month is crescent or gibbous.
  const phases = ['New Moon', 'Waxing crescent', 'First quarter', 'Waxing gibbous', 'Full Moon', 'Waning gibbous', 'Last quarter', 'Waning crescent'];
  const near = Math.round(angle / 90);
  const phase = phases[Math.abs(angle - near * 90) < 6.5 ? (near % 4) * 2 : Math.floor(angle / 90) * 2 + 1];
  const moon = document.getElementById('moon');
  if (moon) {
    // The lit limb is half the disc's edge; the terminator is half an ellipse. North is up, so a waxing Moon is lit on the right.
    const waxing = angle < 180;
    const bulge = cos < 0 ? waxing : !waxing;
    document.getElementById('moon-lit').setAttribute('d', `M100 10A90 90 0 0 ${waxing ? 1 : 0} 100 190A${Math.abs(90 * cos).toFixed(2)} 90 0 0 ${bulge ? 1 : 0} 100 10Z`);
    moon.setAttribute('aria-label', `The Moon today: ${phase}, ${lit}% illuminated`);
    moon.closest('figure').hidden = false;
  }
  const set = (sel, text) => document.querySelectorAll(sel).forEach((el) => { el.textContent = text; });
  set('[data-illumination]', lit + '%');
  set('[data-phase]', phase);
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
