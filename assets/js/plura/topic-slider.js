(() => {
  const slider = document.querySelector('.ux-topic-slider');
  if (!slider) return;
  const track = slider.querySelector('.ux-guides');
  const cards = Array.from(track.children);
  const prev = slider.querySelector('.ux-topic-prev');
  const next = slider.querySelector('.ux-topic-next');

  function update() {
    const start = track.scrollLeft <= 1;
    const end = track.scrollWidth - track.clientWidth - track.scrollLeft <= 1;
    // Keep keyboard focus on the newly revealed link when the last arrow disappears.
    if (start && document.activeElement === prev) cards[0].focus({ preventScroll: true });
    if (end && document.activeElement === next) cards[cards.length - 1].focus({ preventScroll: true });
    prev.hidden = start;
    next.hidden = end;
  }

  function move(direction) {
    const step = cards[1].getBoundingClientRect().left - cards[0].getBoundingClientRect().left;
    track.scrollBy({ left: direction * step });
  }

  prev.addEventListener('click', () => move(-1));
  next.addEventListener('click', () => move(1));
  track.addEventListener('keydown', event => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    const index = cards.indexOf(event.target);
    if (index < 0) return;
    const target = { ArrowLeft: index - 1, ArrowRight: index + 1, Home: 0, End: cards.length - 1 }[event.key];
    if (!cards[target]) return;
    event.preventDefault();
    cards[target].focus({ preventScroll: true });
    cards[target].scrollIntoView({ block: 'nearest', inline: 'nearest' });
  });
  track.addEventListener('scroll', update, { passive: true });
  new ResizeObserver(update).observe(track);
  slider.classList.add('is-ready');
  update();
})();
