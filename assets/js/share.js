// Share buttons for the letter, certificate, dues notice, appeal and quiz pages.
// Each page calls moonShare({ text, link, draw, file }) and then update() whenever its document changes.
window.moonShare = ({ text, link, draw, file }) => {
  const root = document.querySelector('.share');
  const status = root.querySelector('[role=status]');
  const say = (message) => { status.textContent = message; };
  const probe = new File([new Blob(['x'], { type: 'image/png' })], file, { type: 'image/png' });
  const phone = matchMedia('(pointer: coarse)').matches;
  const sendsImages = phone && !!navigator.canShare?.({ files: [probe] });
  let version = 0, ready = null, timer;

  const make = async () => {
    const made = version;
    await document.fonts.ready;
    const canvas = await draw();
    const blob = await new Promise((resolve) => canvas.toBlob(resolve, 'image/png'));
    const image = new File([blob], file, { type: 'image/png' });
    if (made === version) ready = image;
    return image;
  };

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(link());
      say('Link copied. Now send it.');
    } catch {
      prompt('Copy this link:', link());
    }
  };

  const send = async () => {
    try {
      if (sendsImages) { await navigator.share({ files: [ready ?? await make()], text: `${text()} ${link()}` }); return; }
    } catch (err) {
      if (err.name === 'AbortError') return;
    }
    try {
      if (navigator.share) { await navigator.share({ title: text(), url: link() }); return; }
    } catch (err) {
      if (err.name === 'AbortError') return;
    }
    await copy();
  };

  const save = async () => {
    const url = URL.createObjectURL(ready ?? await make());
    Object.assign(document.createElement('a'), { download: file, href: url }).click();
    setTimeout(() => URL.revokeObjectURL(url), 60000);
    say('Image downloaded.');
  };

  const actions = { send, copy, save, print: () => window.print() };
  root.addEventListener('click', (e) => actions[e.target.dataset.act]?.());

  return () => {
    version += 1;
    ready = null;
    say('');
    const message = encodeURIComponent(text()), url = encodeURIComponent(link());
    root.querySelector('[data-net=x]').href = `https://x.com/intent/post?text=${message}&url=${url}`;
    root.querySelector('[data-net=threads]').href = `https://www.threads.com/intent/post?text=${message}&url=${url}`;
    root.querySelector('[data-net=whatsapp]').href = `https://wa.me/?text=${message}%20${url}`;
    // Share sheets must open straight after a tap, so on phones the image is made ahead of time.
    clearTimeout(timer);
    if (sendsImages) timer = setTimeout(() => make().catch(() => {}), 400);
  };
};

// A blank 1080x1350 sheet headed like the Board's paper, for the share images. wrap() returns the next free line.
window.moonPaper = (heading, sub) => {
  const canvas = Object.assign(document.createElement('canvas'), { width: 1080, height: 1350 });
  const x = canvas.getContext('2d');
  const colors = { green: '#1f4d3a', ink: '#17212b', muted: '#59636d', red: '#a93220' };
  const wrap = (str, left, y, width, size, { color = colors.ink, weight = 400, sans = false } = {}) => {
    x.font = `${weight} ${size}px ${sans ? "'Public Sans', system-ui, sans-serif" : "'Libre Caslon Text', Georgia, serif"}`;
    x.fillStyle = color;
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
  x.fillStyle = colors.red; x.font = "700 250px 'Public Sans', system-ui, sans-serif"; x.fillText('PARODY', 0, 80, 1100); x.restore();
  x.fillStyle = colors.green; x.fillRect(0, 0, 1080, 18); x.fillRect(80, 172, 920, 3); x.fillRect(80, 180, 920, 3);
  wrap(heading, 80, 100, 920, 42, { color: colors.green, weight: 700 });
  wrap(sub, 80, 146, 920, 26, { color: colors.muted });
  return { canvas, x, wrap, colors };
};
