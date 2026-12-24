// Share buttons for the letter, certificate and dues notice pages.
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
