let nextId = 0;

function prepare(block) {
  const label = block.querySelector('.ux-mermaid-bar > span');
  const drawing = block.querySelector('pre.mermaid');
  const source = block.querySelector('.ux-mermaid-source');
  const text = source.querySelector('code').textContent;
  const toggle = block.querySelector('.ux-mermaid-toggle');
  const copy = block.querySelector('.ux-mermaid-copy');
  const status = block.querySelector('.ux-mermaid-status');
  const error = block.querySelector('.ux-mermaid-error');

  // Allocate IDs in the final document, including repeated or embedded blocks.
  let id;
  do {
    id = 'plura-mermaid-' + ++nextId;
  } while (document.querySelector('#' + id + ', [id^="' + id + '-"]'));
  block.id = id;
  drawing.id = id + '-diagram';
  source.id = id + '-code';
  toggle.setAttribute('aria-controls', source.id + ' ' + drawing.id);
  copy.setAttribute('aria-controls', source.id);
  label.textContent = label.dataset.label;
  copy.textContent = copy.dataset.label;

  let wantsCode = false;
  let timer;
  function show(state) {
    block.dataset.state = state;
    // During rendering the drawing takes the available width, outside the flow.
    drawing.hidden = state === 'error' || (state === 'ready' && wantsCode);
    source.hidden = state === 'ready' && !wantsCode;
    copy.hidden = source.hidden;
    toggle.hidden = state === 'error';
    error.hidden = state !== 'error';
    toggle.textContent = wantsCode ? toggle.dataset.diagram : toggle.dataset.code;
    toggle.setAttribute('aria-label', wantsCode ? toggle.dataset.showDiagram : toggle.dataset.showCode);
    if (source.hidden) status.textContent = '';
  }

  toggle.addEventListener('click', () => {
    wantsCode = !wantsCode;
    show(block.dataset.state);
  });
  source.addEventListener('focus', () => {
    if (block.dataset.state === 'loading') {
      wantsCode = true;
      show('loading');
    }
  });
  copy.addEventListener('click', async () => {
    wantsCode = true;
    show(block.dataset.state);
    clearTimeout(timer);
    status.textContent = '';
    try {
      await navigator.clipboard.writeText(text);
      if (!source.hidden) status.textContent = copy.dataset.success;
      timer = setTimeout(() => { status.textContent = ''; }, 2500);
    } catch {
      if (!source.hidden) {
        status.textContent = copy.dataset.failure;
        source.focus({ preventScroll: true });
        window.getSelection()?.selectAllChildren(source.querySelector('code'));
      }
    }
  });
  show('loading');

  return {
    drawing,
    async render(mermaid) {
      const { svg, bindFunctions } = await mermaid.render(id + '-svg', text, drawing);
      // Only Mermaid's strict-mode SVG goes here. The source stays a text node.
      drawing.innerHTML = svg;
      const graph = drawing.querySelector('svg');
      if (!graph || graph.matches('[aria-roledescription="error"]') || graph.querySelector('.error-icon')) {
        throw new Error('Missing Mermaid diagram');
      }
      bindFunctions?.(drawing);
      drawing.dataset.processed = 'true';
      show('ready');
    },
    fail() {
      drawing.replaceChildren();
      error.textContent = error.dataset.message;
      show('error');
    }
  };
}

export async function initMermaid(refreshTargets) {
  const blocks = Array.from(document.querySelectorAll('.ux-mermaid:not([data-state])'), prepare);
  if (!blocks.length) return;

  let mermaid;
  try {
    ({ default: mermaid } = await import(
      "https://cdn.jsdelivr.net/npm/mermaid@11.17.2/dist/mermaid.esm.min.mjs"
    ));

    mermaid.initialize({
      startOnLoad: false,
      suppressErrorRendering: true,
      securityLevel: "strict",
      theme: "base",
      themeVariables: {
        darkMode: false,
        background: "#ffffff",
        textColor: "#111827",
        lineColor: "#1f2937",

        primaryColor: "#eff6ff",
        primaryTextColor: "#111827",
        primaryBorderColor: "#2563eb",

        secondaryColor: "#f0fdf4",
        tertiaryColor: "#fff7ed",

        clusterBkg: "#ffffff",
        clusterBorder: "#6b7280",
        edgeLabelBackground: "#ffffff",

        actorBkg: "#ffffff",
        actorBorder: "#374151",
        actorTextColor: "#111827",
        actorLineColor: "#4b5563",

        signalColor: "#1f2937",
        signalTextColor: "#111827",

        labelBoxBkgColor: "#ffffff",
        labelBoxBorderColor: "#6b7280",
        labelTextColor: "#111827",
        loopTextColor: "#111827",

        noteBkgColor: "#fffbea",
        noteBorderColor: "#ca8a04",
        noteTextColor: "#111827",

        activationBkgColor: "#dbeafe",
        activationBorderColor: "#2563eb"
      }
    });
  } catch {
    for (const block of blocks) block.fail();
    return;
  }

  for (const block of blocks) {
    try {
      await block.render(mermaid);
    } catch {
      block.fail();
      continue;
    }
    refreshTargets(block.drawing);
  }
}
