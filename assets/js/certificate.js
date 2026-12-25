(() => {
  const form = document.getElementById('cert-form');
  const $ = (id) => document.getElementById(id);
  const classes = {
    full: { dues: 200, terms: 'Residency is confirmed until the Board reconsiders.' },
    share: { dues: 120, terms: 'All parties to a crater-share are liable for dust. The Board will hold whoever it can find.' },
    sub: { dues: 200, terms: 'Your temporary status has been noted as temporary since it was first noted.' },
    review: { dues: 200, terms: 'This certificate confirms only that you have asked for one.' },
  };
  const dust = { contained: 'Contained. Noted.', largely: 'Largely. File opened.', arrived: 'Arrived like that. Rejected.' };
  const pending = 'This document does not approve your application (Form LRA-042-A), which remains pending at the Board’s convenience.';
  const parody = 'PARODY. Not a real document of residency, identity or title. moonhoa.com';

  // Prefill from a shared link. Selects only accept values they already offer.
  // The details travel after "#", which browsers never send to a server.
  const params = new URLSearchParams(location.hash.slice(1));
  for (const el of form.querySelectorAll('input, select')) {
    const value = params.get(el.name);
    if (value === null) continue;
    if (el.tagName === 'INPUT') el.value = value.slice(0, el.maxLength);
    else if ([...el.options].some((o) => o.value === value)) el.value = value;
  }
  if (params.has('resident')) document.querySelector('.letter-layout').classList.add('served');
  if (params.has('resident')) $('cert-intro').textContent = 'A certificate has been forwarded to you. You may inspect it, or obtain one of your own.';

  let cert;
  const render = () => {
    const { resident, crater, class: kind, dust: position } = form.elements;
    const name = resident.value.trim() || '[Resident]';
    let h = 0;
    for (const c of [name, crater.value, kind.value, position.value].join('|')) h = (h * 31 + c.codePointAt(0)) % 900000;
    const c = classes[kind.value];
    cert = {
      name,
      address: `of ${crater.value} Crater, entered in the register as`,
      class: kind.selectedOptions[0].text,
      number: `LRA-RES-${100000 + h}`,
      date: new Date().toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric' }),
      albedo: kind.value === 'review' ? 'Under review' : `${(12 + (h % 30) / 10).toFixed(1)}%, provisionally`,
      dues: `${c.dues} OC due 1 January. Unpaid.`,
      dust: dust[position.value],
      terms: `${c.terms} ${pending}`,
    };
    for (const [key, text] of Object.entries(cert)) $('c-' + key).textContent = text;
    const entry = { crater: crater.value, class: kind.selectedOptions[0].text, dust: position.selectedOptions[0].text };
    if (resident.value.trim()) entry.resident = resident.value.trim();
    $('register').search = new URLSearchParams(entry);
    $('next-letter').href = `/letter/#${new URLSearchParams({ crater: crater.value })}`;
  };

  // 1080x1350 portrait, sized for social posts.
  const draw = async () => {
    const svg = document.querySelector('#certificate svg').cloneNode(true);
    svg.setAttribute('width', 150); svg.setAttribute('height', 150);
    const seal = new Image();
    seal.src = 'data:image/svg+xml,' + encodeURIComponent(new XMLSerializer().serializeToString(svg));
    await seal.decode();

    const canvas = Object.assign(document.createElement('canvas'), { width: 1080, height: 1350 });
    const x = canvas.getContext('2d');
    const serif = "'Libre Caslon Text', Georgia, serif";
    const sans = "'Public Sans', system-ui, sans-serif";
    const green = '#1f4d3a', ink = '#17212b', muted = '#59636d', red = '#a93220';
    const text = (str, y, font, color = ink, mid = 540, max = 920) => {
      x.font = font; x.fillStyle = color; x.fillText(str, mid, y, max);
    };
    const wrap = (str, y, font, color) => {
      x.font = font;
      let line = '';
      for (const word of str.split(' ')) {
        const next = line ? `${line} ${word}` : word;
        if (line && x.measureText(next).width > 860) { text(line, y, font, color); y += parseInt(x.font.match(/\d+px/)[0], 10) * 1.45; line = word; }
        else line = next;
      }
      text(line, y, font, color);
    };

    x.fillStyle = '#ffffff'; x.fillRect(0, 0, 1080, 1350);
    x.textAlign = 'center';
    x.save(); x.translate(540, 675); x.rotate(-0.5); x.globalAlpha = 0.07;
    text('PARODY', 80, `700 250px ${sans}`, red, 0, 1100);
    x.restore();
    x.strokeStyle = green; x.lineWidth = 6; x.strokeRect(30, 30, 1020, 1290);
    x.lineWidth = 2; x.strokeRect(46, 46, 988, 1258);
    x.drawImage(seal, 465, 80);

    text('MOON HOMEOWNERS ASSOCIATION', 280, `700 24px ${sans}`, green);
    text('Certificate of Residency', 355, `700 62px ${serif}`);
    text('This is to certify, subject to review, that', 410, `italic 28px ${serif}`, muted);
    x.font = `700 60px ${serif}`; // shrink long names to fit rather than squash them
    const nameSize = Math.min(60, Math.floor(60 * 920 / x.measureText(cert.name).width));
    text(cert.name, 488, `700 ${nameSize}px ${serif}`, green);
    text(cert.address, 540, `28px ${serif}`);
    text(cert.class, 590, `700 30px ${serif}`);

    x.fillStyle = green; x.fillRect(90, 625, 900, 2); x.fillRect(90, 898, 900, 2);
    [['REGISTRATION NUMBER', cert.number], ['DATE OF ISSUE', cert.date],
      ['ASSESSED ALBEDO (§3.1)', cert.albedo], ['ANNUAL DUES (§6.1.1)', cert.dues],
      ['DUST DECLARATION (§3.2)', cert.dust], ['OATH CEREMONY (§2.3.1)', 'Not yet scheduled']]
      .forEach(([label, value], i) => {
        const mid = i % 2 ? 765 : 315, y = 668 + Math.floor(i / 2) * 82;
        text(label, y, `700 17px ${sans}`, muted, mid, 430);
        text(value, y + 34, `26px ${serif}`, ink, mid, 430);
      });

    wrap('“I acknowledge that my dust is my responsibility, and that Earth can see me.”', 950, `italic 28px ${serif}`, ink);
    wrap(cert.terms, 1045, `22px ${serif}`, muted);

    text('E. B. Holloway-Crater', 1165, `italic 38px ${serif}`, green, 290, 400);
    x.fillStyle = ink; x.fillRect(90, 1180, 400, 1.5); x.fillRect(590, 1180, 400, 1.5);
    text('Eugenia B. Holloway-Crater', 1210, `20px ${serif}`, ink, 290, 400);
    text('Chairperson', 1238, `20px ${serif}`, muted, 290, 400);
    text('Keeper of the Dust Drift Ledger:', 1210, `20px ${serif}`, ink, 790, 400);
    text('[Position Vacant — Intent Endorsed]', 1238, `20px ${serif}`, muted, 790, 400);
    text(parody, 1286, `700 21px ${sans}`, red);

    return canvas;
  };

  const update = window.moonShare({
    text: () => 'A Certificate of Residency from the Moon Homeowners Association (a parody).',
    link: () => `${location.origin}/certificate/#${new URLSearchParams(new FormData(form))}`,
    draw, file: 'moon-hoa-certificate.png',
  });
  form.addEventListener('input', () => { render(); update(); });
  form.addEventListener('submit', (e) => e.preventDefault());
  render();
  update();
})();
