(() => {
  const article = document.querySelector('[data-article]');
  if (!article) return;
  const body = article.querySelector('.ux-body');
  const toc = article.querySelector('.ux-toc');
  if (toc) {
    const narrow = matchMedia('(max-width: 959px)');
    const adapt = () => { toc.open = !narrow.matches; };
    adapt();
    narrow.addEventListener('change', adapt);
    const sections = [...toc.querySelectorAll('a[href^="#"]')].map(link => ({
      link, heading: document.getElementById(decodeURIComponent(link.hash.slice(1)))
    })).filter(row => row.heading);
    let active, pending = false;
    function update() {
      pending = false;
      let current = sections[0];
      for (const row of sections) {
        if (row.heading.getBoundingClientRect().top > 110) break;
        current = row;
      }
      if (!current || current === active) return;
      active?.link.removeAttribute('aria-current');
      current.link.setAttribute('aria-current', 'location');
      active = current;
      if (toc.open && !narrow.matches) {
        const box = toc.getBoundingClientRect();
        const item = current.link.getBoundingClientRect();
        if (item.top < box.top || item.bottom > box.bottom) {
          toc.scrollTop += item.top - box.top - box.height / 3;
        }
      }
    }
    function schedule() {
      if (!pending) requestAnimationFrame(update);
      pending = true;
    }
    toc.addEventListener('click', e => {
      const a = e.target.closest('a');
      if (!a || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      if (narrow.matches) toc.open = false;
      const heading = sections.find(s => s.link === a)?.heading;
      if (heading) requestAnimationFrame(() => heading.focus({ preventScroll: true }));
    });
    addEventListener('scroll', schedule, {passive: true});
    addEventListener('resize', schedule);
    addEventListener('load', schedule);
    update();
  }

  // Keep Ananke's clipboard handler and original pre/code nodes intact.
  for (const block of body.querySelectorAll('.code-block')) {
    const code = block.querySelector('code');
    const button = block.querySelector('.code-copy');
    if (!code || !button) continue;
    const label = document.createElement('div');
    label.className = 'ux-code-label';
    const lang = code.dataset.lang || code.className.match(/language-([\w.+-]+)/)?.[1];
    const file = block.querySelector('[data-filename]')?.dataset.filename;
    label.textContent = [lang, file].filter(Boolean).join(' · ') || body.dataset.code;
    block.prepend(label);
    const copy = button.querySelector('.code-copy-label');
    // Ananke toggles is-copied and writes its own label on success and timeout.
    // Retain its clipboard and fallback logic, including on repeated clicks.
    const localize = () => {
      const text = button.classList.contains('is-copied') ? body.dataset.copied : body.dataset.copy;
      if (copy && copy.textContent !== text) copy.textContent = text;
      button.setAttribute('aria-label', text);
    };
    localize();
    new MutationObserver(localize).observe(button, {
      attributeFilter: ['class'], childList: true, subtree: true
    });
  }

  for (const area of article.querySelectorAll('.ux-sum')) {
    const button = area.querySelector('button');
    const hash = area.querySelector('code');
    const status = area.querySelector('[role=status]');
    button.hidden = false;
    button.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(hash.textContent);
        status.textContent = button.dataset.success;
      } catch {
        status.textContent = button.dataset.fail;
        const range = document.createRange();
        range.selectNodeContents(hash);
        const selection = getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
      }
    });
  }
})();
