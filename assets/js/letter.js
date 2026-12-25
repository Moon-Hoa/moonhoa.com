(() => {
  const violations = JSON.parse(document.getElementById('violations').textContent);
  const form = document.getElementById('letter-form');
  const $ = (id) => document.getElementById(id);
  const levels = [
    { stamp: 'Friendly Reminder', open: 'It has come to the Board’s attention, and the Board’s attention is considerable, that', close: 'We are sure this was an oversight. We look forward to your continued compliance.' },
    { stamp: 'Second Notice', open: 'Further to our earlier correspondence, which you may claim not to have received, it remains the case that', close: 'We are not angry. We are keeping a file.' },
    { stamp: 'Final Friendly Reminder', open: 'With the deepest disappointment, the Board records that', close: 'This is the last friendly reminder. The next one has already been typeset.' },
  ];

  // Prefill from a shared link. Selects only accept values they already offer.
  // Links carry their details after "#", which browsers never send to a server; older links used "?".
  const params = new URLSearchParams(location.hash.includes('=') ? location.hash.slice(1) : location.search);
  for (const el of form.querySelectorAll('input, select')) {
    const value = params.get(el.name);
    if (value === null) continue;
    if (el.tagName === 'INPUT') el.value = value.slice(0, el.maxLength);
    else if ([...el.options].some((o) => o.value === value)) el.value = value;
  }
  // "draft" marks a letter begun on the dues or certificate page: filled in, but still to be sent.
  const served = params.has('to') && !params.has('draft');
  if (served) document.querySelector('.letter-layout').classList.add('served');
  if (served) $('reply').hidden = false;
  if (served) $('occasions')?.remove();
  if (served) $('letter-intro').textContent = 'You have been served. You may read it below, or issue one of your own.';

  // The replies concern the letter as it arrived, whatever is typed into the form afterwards.
  const { to, crater: home, v: charge } = form.elements;
  $('serve-back').href = `/letter/#${new URLSearchParams({ v: charge.value })}`;
  $('file-appeal').href = `/appeal/#${new URLSearchParams({ ...(to.value.trim() && { resident: to.value.trim() }), crater: home.value, v: charge.value, draft: 1 })}`;
  // Older letters live on /letter/ itself, where a new "#" alone would not reload the page.
  addEventListener('hashchange', () => location.reload());

  let letter;
  const render = () => {
    const name = form.elements.to.value.trim() || '[Resident]';
    const v = violations.find((x) => x.id === form.elements.v.value);
    const level = levels[form.elements.level.value];
    const crater = form.elements.crater.value;
    let h = 0;
    for (const c of name + v.id + crater) h = (h * 31 + c.charCodeAt(0)) % 9000;
    letter = {
      meta: `Ref. LRA-VIO-${1000 + h} · ${new Date().toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric' })}`,
      stamp: level.stamp,
      to: `To: ${name}, ${crater} Crater`,
      open: `Dear ${name},`,
      finding: `${level.open} ${v.finding}. This is contrary to Charter ${v.section}.`,
      fine: `Assessed fine: ${v.fine}.`,
      remedy: `Required remediation: ${v.remedy}`,
      close: level.close,
    };
    for (const [key, text] of Object.entries(letter)) $('l-' + key).textContent = text;
  };
  // Each violation has its own page, so the link gets its own preview.
  const link = () => {
    const { v, ...rest } = Object.fromEntries(new FormData(form));
    return `${location.origin}/served/${v}/#${new URLSearchParams(rest)}`;
  };

  // 1080x1350 portrait, sized for social posts.
  const draw = () => {
    const c = Object.assign(document.createElement('canvas'), { width: 1080, height: 1350 });
    const x = c.getContext('2d');
    const serif = "'Libre Caslon Text', Georgia, serif";
    x.fillStyle = '#ffffff'; x.fillRect(0, 0, 1080, 1350);
    x.fillStyle = '#1f4d3a'; x.fillRect(0, 0, 1080, 18); x.fillRect(80, 196, 920, 3); x.fillRect(80, 204, 920, 3);
    x.font = `700 42px ${serif}`; x.fillText('Moon Homeowners Association', 80, 120);
    x.fillStyle = '#59636d'; x.font = `26px ${serif}`; x.fillText(letter.meta, 80, 165);
    x.strokeStyle = x.fillStyle = '#a93220'; x.lineWidth = 4; x.font = `700 28px ${serif}`;
    const stamp = letter.stamp.toUpperCase();
    x.strokeRect(80, 250, x.measureText(stamp).width + 36, 56); x.fillText(stamp, 98, 288);
    let y = 370;
    const wrap = (text, size) => {
      x.font = `${size}px ${serif}`;
      let line = '';
      for (const word of text.split(' ')) {
        const next = line ? `${line} ${word}` : word;
        if (line && x.measureText(next).width > 920) { x.fillText(line, 80, y); y += size * 1.45; line = word; }
        else line = next;
      }
      x.fillText(line, 80, y, 920); y += size * 2.1;
    };
    x.fillStyle = '#17212b';
    for (const key of ['to', 'open', 'finding', 'fine', 'remedy', 'close']) wrap(letter[key], 32);
    wrap('The Board', 32);
    x.fillStyle = '#59636d'; x.font = `24px ${serif}`;
    x.fillText('PARODY. Not a real legal notice.  moonhoa.com/letter', 80, 1300);
    return c;
  };

  const update = window.moonShare({
    text: () => 'You have been served by the Moon Homeowners Association.',
    link, draw, file: 'moon-hoa-letter.png',
  });
  form.addEventListener('input', () => { render(); update(); });
  form.addEventListener('submit', (e) => e.preventDefault());
  render();
  update();
})();
