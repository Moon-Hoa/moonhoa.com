(() => {
  const quiz = document.getElementById('quiz-form');
  const form = document.getElementById('result-form');
  const $ = (id) => document.getElementById(id);
  const verdicts = [
    'No answer was correct. The Board has seen this only among people who were guessing carefully.',
    'One answer was correct. The Board assumes it was an accident and has recorded it as one.',
    'Two answers were correct. You are typical of the residents we have, and we have written to all of them.',
    'Three answers were correct. This is above average, which the Board does not regard as a compliment to the average.',
    'Four answers were correct. You are nearly informed. Please do not explain the Charter to your neighbours.',
    'Every answer was correct. Nobody knows this much about us by accident. A file has been opened.',
  ];
  let score = 0;

  const render = () => {
    $('r-name').textContent = form.elements.resident.value.trim() || '[Resident]';
    $('r-score').textContent = score;
    $('r-verdict').textContent = verdicts[score];
  };

  const draw = () => {
    const { canvas, x, wrap, colors } = window.moonPaper('Moon Homeowners Association', 'New Resident Quiz: Result');
    let y = wrap($('r-name').textContent, 80, 290, 920, 56, { weight: 700, color: colors.green });
    x.fillStyle = colors.ink; x.font = "700 260px 'Libre Caslon Text', Georgia, serif";
    x.fillText(`${score}/5`, 72, y + 230);
    wrap('Pass mark: 6', 640, y + 226, 360, 44, { color: colors.muted });
    wrap('Failed', 80, y + 380, 920, 96, { weight: 700, color: colors.red });
    wrap(verdicts[score], 80, y + 480, 920, 38);
    wrap('PARODY. Not a real examination or qualification.', 80, 1262, 920, 22, { color: colors.red, weight: 700, sans: true });
    wrap('Fail it yourself: moonhoa.com/quiz', 80, 1312, 920, 26, { color: colors.green, weight: 700, sans: true });
    return canvas;
  };

  const update = window.moonShare({
    text: () => `${score} out of 5 on the Moon HOA New Resident Quiz. The pass mark is 6.`,
    link: () => `${location.origin}/quiz/#${new URLSearchParams({ resident: form.elements.resident.value.trim(), score })}`,
    draw, file: 'moon-hoa-quiz-failed.png',
  });
  const show = () => { $('result').hidden = false; render(); update(); };

  quiz.addEventListener('submit', (e) => {
    e.preventDefault();
    const chosen = [...quiz.querySelectorAll('input:checked')];
    score = chosen.filter((el) => 'right' in el.dataset).length;
    for (const el of chosen) {
      const remark = el.closest('fieldset').querySelector('.remark');
      remark.textContent = el.dataset.remark;
      remark.hidden = false;
    }
    $('again').hidden = true;
    show();
    $('result').focus({ preventScroll: true });
    $('result').scrollIntoView();
  });
  form.addEventListener('input', () => { render(); update(); });
  form.addEventListener('submit', (e) => e.preventDefault());
  addEventListener('hashchange', () => location.reload());

  // A shared result. The details travel after "#", which browsers never send to a server.
  const params = new URLSearchParams(location.hash.slice(1));
  if (/^[0-5]$/.test(params.get('score'))) {
    score = Number(params.get('score'));
    form.elements.resident.value = (params.get('resident') ?? '').slice(0, 40);
    quiz.parentElement.after($('result'));
    quiz.hidden = true;
    $('quiz-intro').textContent = 'A result has been forwarded to you. The candidate failed. You may sit the quiz yourself, and join them.';
    show();
  }
})();
