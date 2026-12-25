(() => {
  const form = document.getElementById('dues-form');
  const $ = (id) => document.getElementById(id);
  const classes = {
    standard: { item: 'Annual dues, standard (§6.1.1)', dues: 200, remark: 'You have not visited the property this year. The property has noticed. The amount is the same.' },
    share: { item: 'Annual dues, crater-share (§6.1.1)', dues: 120, remark: 'Every party to a crater-share receives this notice. Sharing a crater does not entitle you to share a reminder.' },
    premium: { item: 'Annual dues, Premium Compliance, including one small pin (§6.1.1)', dues: 180, remark: 'The size of the pin is not open to appeal.' },
  };
  const extras = {
    none: ['Other violations: none on file, which has been noted', 0],
    pool: ['Pool reserve contribution. The pool is missing; the reserve is not (§6.6.3)', 11],
    sigh: ['Expressive sighing (§4.1.5)', 25],
    dust: ['Dust drift, Tier 1 (§3.2)', 20],
    snowman: ['A second inflatable snowman (§3.4.2)', 30],
    landing: ['Late landing (§4.2)', 40],
    martian: ['Inflatable Martian, ironic or otherwise (§4.5)', 100],
  };
  const parody = 'PARODY. Not a real invoice, debt or demand for payment. Oxygen Credits are not money.';

  // Prefill from a shared link. Selects only accept values they already offer.
  // The details travel after "#", which browsers never send to a server.
  const params = new URLSearchParams(location.hash.slice(1));
  for (const el of form.querySelectorAll('input, select')) {
    const value = params.get(el.name);
    if (value === null) continue;
    if (el.tagName === 'INPUT') el.value = value.slice(0, el.maxLength);
    else if ([...el.options].some((o) => o.value === value)) el.value = value;
  }
  const received = params.has('to');
  if (received) {
    document.querySelector('.letter-layout').classList.add('served');
    $('dues-intro').textContent = 'A dues notice has been forwarded to you. It is a parody, and it is also due. You may pass it on.';
    $('next-title').textContent = 'You are not the only one';
    $('next-text').textContent = 'Somebody else is behind as well. The Board accepts names.';
    $('next-letter').textContent = 'Serve Somebody Else';
  }

  let notice;
  const render = () => {
    const { to, crater, class: kind, extra } = form.elements;
    const name = to.value.trim() || '[Resident]';
    const c = classes[kind.value];
    const [label, charge] = extras[extra.value];
    let h = 0;
    for (const ch of [name, crater.value, kind.value].join('|')) h = (h * 31 + ch.codePointAt(0)) % 9000;
    notice = {
      meta: `Account LRA-${1000 + h} · Invoice 2027-0101`,
      to: `To: ${name}, ${crater.value} Crater`,
      open: `Dear ${name}, your membership is automatic. So is this.`,
      item: c.item,
      dues: `${c.dues} OC`,
      extra: label,
      charge: charge ? `${charge} OC` : '0 OC',
      total: `${c.dues + charge} OC`,
      remark: c.remark,
    };
    for (const [key, text] of Object.entries(notice)) $('d-' + key).textContent = text;

    // The letter picks up where the notice leaves off. Whoever received the notice starts a fresh one.
    const next = new URLSearchParams({ v: ['none', 'pool'].includes(extra.value) ? 'dues' : extra.value });
    if (!received) {
      next.set('crater', crater.value);
      if (to.value.trim()) { next.set('to', to.value.trim()); next.set('draft', '1'); }
    }
    $('next-letter').href = `/letter/#${next}`;
  };

  // 1080x1350 portrait, sized for social posts.
  const draw = () => {
    const canvas = Object.assign(document.createElement('canvas'), { width: 1080, height: 1350 });
    const x = canvas.getContext('2d');
    const serif = "'Libre Caslon Text', Georgia, serif", sans = "'Public Sans', system-ui, sans-serif";
    const green = '#1f4d3a', ink = '#17212b', muted = '#59636d', red = '#a93220';
    const wrap = (str, left, y, width, size, { color = ink, weight = 400, face = serif } = {}) => {
      x.font = `${weight} ${size}px ${face}`; x.fillStyle = color;
      let line = '';
      for (const word of str.split(' ')) {
        const next = line ? `${line} ${word}` : word;
        if (line && x.measureText(next).width > width) { x.fillText(line, left, y); y += size * 1.4; line = word; }
        else line = next;
      }
      x.fillText(line, left, y, width);
      return y + size * 1.4;
    };
    x.fillStyle = '#ffffff'; x.fillRect(0, 0, 1080, 1350);
    x.save(); x.translate(540, 675); x.rotate(-0.5); x.globalAlpha = 0.07; x.textAlign = 'center';
    x.fillStyle = red; x.font = `700 250px ${sans}`; x.fillText('PARODY', 0, 80, 1100); x.restore();
    x.fillStyle = green; x.fillRect(0, 0, 1080, 18); x.fillRect(80, 172, 920, 3); x.fillRect(80, 180, 920, 3);
    wrap('Moon Homeowners Association', 80, 100, 920, 42, { color: green, weight: 700 });
    wrap(notice.meta, 80, 146, 920, 26, { color: muted });
    wrap('2027 Dues Notice', 80, 275, 920, 74, { weight: 700 });
    let y = wrap(notice.to, 80, 345, 920, 32, { weight: 700 });
    y = wrap(notice.open, 80, y + 8, 920, 32) + 14;
    const row = (label, value, bold) => {
      const top = y;
      y = wrap(label, 96, top + 34, 640, 28, { weight: bold ? 700 : 400 });
      x.textAlign = 'right'; wrap(value, 984, top + 34, 230, 28, { weight: 700, color: bold ? red : ink }); x.textAlign = 'left';
      y -= 8; x.fillStyle = green; x.fillRect(80, y, 920, bold ? 3 : 1); y += 8;
    };
    x.fillStyle = green; x.fillRect(80, y, 920, 3); y += 6;
    row(notice.item, notice.dues); row(notice.extra, notice.charge); row('Your explanation', 'Not accepted');
    row('Total due 1 January 2027', notice.total, true);
    y = wrap(notice.remark, 80, y + 44, 920, 30) + 14;
    wrap('How to pay: There is no way to pay. This does not affect the deadline, which is 00:00 UTC (§4.3.2).', 80, y, 920, 30, { weight: 700 });
    wrap(parody, 80, 1262, 920, 22, { color: red, weight: 700, face: sans });
    wrap('Send one: moonhoa.com/dues', 80, 1312, 920, 26, { color: green, weight: 700, face: sans });
    return canvas;
  };

  const update = window.moonShare({
    text: () => 'Your 2027 dues notice from the Moon Homeowners Association (a parody).',
    link: () => `${location.origin}/dues/#${new URLSearchParams(new FormData(form))}`,
    draw, file: 'moon-hoa-2027-dues-notice.png',
  });
  form.addEventListener('input', () => { render(); update(); });
  form.addEventListener('submit', (e) => e.preventDefault());
  render();
  update();
})();
