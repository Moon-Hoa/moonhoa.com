(() => {
  const violations = JSON.parse(document.getElementById('violations').textContent);
  const form = document.getElementById('appeal-form');
  const $ = (id) => document.getElementById(id);
  const reasons = {
    innocent: 'The Tribunal notes that this is also what a resident who had done it would say.',
    others: 'The Tribunal does not doubt it. A letter may be sent to them as well, and the Tribunal encourages this.',
    sorry: 'An accepted apology states what was done, that the resident did it, and that they are sorry, in that order (§6.9.2). This one began with the sorrow, and is trying to get it over with.',
    minor: 'The appellant was asked how bad it was, in metres, and did not say (§6.7.1).',
    ironic: 'Irony was considered in the matter of the inflatable Martian (§3.4) and rejected. Its position has not improved.',
    unread: 'The appellant is deemed to have read all twelve volumes. The Tribunal asked which one they had stopped at, and has written down the answer.',
    authority: 'The Tribunal considered this carefully, since it would also mean there was no Tribunal. It finds that there is one.',
  };

  // Prefill from a link. Selects only accept values they already offer.
  // The details travel after "#", which browsers never send to a server. "draft" marks an appeal still being written.
  const params = new URLSearchParams(location.hash.slice(1));
  for (const el of form.querySelectorAll('input, select')) {
    const value = params.get(el.name);
    if (value === null) continue;
    if (el.tagName === 'INPUT') el.value = value.slice(0, el.maxLength);
    else if ([...el.options].some((o) => o.value === value)) el.value = value;
  }
  if (params.has('resident') && !params.has('draft')) {
    document.querySelector('.letter-layout').classList.add('served');
    $('appeal-intro').textContent = 'An appeal has been dismissed, and the decision forwarded to you. You may read the reasons, or lodge an appeal of your own.';
  }

  let decision;
  const render = () => {
    const { resident, crater, v, grounds } = form.elements;
    const name = resident.value.trim() || '[Resident]';
    const violation = violations.find((x) => x.id === v.value);
    let h = 0;
    for (const c of [name, crater.value, v.value, grounds.value].join('|')) h = (h * 31 + c.codePointAt(0)) % 9000;
    decision = {
      meta: `Appeal LRA-823-${1000 + h} · ${new Date().toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric' })}`,
      matter: `In the matter of ${name}, ${crater.value} Crater`,
      violation: `${violation.label} (${violation.section})`,
      fine: violation.fine,
      grounds: `“${grounds.selectedOptions[0].text}”`,
      reason: reasons[grounds.value],
    };
    for (const [key, text] of Object.entries(decision)) $('a-' + key).textContent = text;
    $('next-letter').href = `/letter/#${new URLSearchParams({ v: v.value })}`;
  };

  const draw = () => {
    const { canvas, x, wrap, colors } = window.moonPaper('Moon Homeowners Association', decision.meta);
    wrap('Appeal dismissed', 80, 290, 920, 84, { color: colors.red, weight: 700 });
    let y = wrap(decision.matter, 80, 365, 920, 32, { weight: 700 }) + 6;
    for (const [label, value] of [['Violation', decision.violation], ['Assessed fine', decision.fine], ['Grounds of appeal', decision.grounds], ['Votes for', '0'], ['Votes against', '4, from three members']]) {
      x.fillStyle = colors.green; x.fillRect(80, y, 920, 1);
      wrap(label, 80, y + 44, 300, 28, { color: colors.muted });
      y = wrap(value, 390, y + 44, 610, 28, { weight: 700 }) - 14;
    }
    x.fillStyle = colors.green; x.fillRect(80, y, 920, 3);
    y = wrap(decision.reason, 80, y + 66, 920, 33) + 18;
    wrap('The notice stands. There is no further appeal (§5.4.4).', 80, y, 920, 33, { weight: 700 });
    wrap('PARODY. Not a real tribunal, ruling or fine.', 80, 1262, 920, 22, { color: colors.red, weight: 700, sans: true });
    wrap('Lodge your own: moonhoa.com/appeal', 80, 1312, 920, 26, { color: colors.green, weight: 700, sans: true });
    return canvas;
  };

  const update = window.moonShare({
    text: () => 'The Moon HOA Tribunal has dismissed an appeal (a parody).',
    link: () => `${location.origin}/appeal/#${new URLSearchParams(new FormData(form))}`,
    draw, file: 'moon-hoa-appeal-dismissed.png',
  });
  form.addEventListener('input', () => { render(); update(); });
  form.addEventListener('submit', (e) => e.preventDefault());
  render();
  update();
})();
