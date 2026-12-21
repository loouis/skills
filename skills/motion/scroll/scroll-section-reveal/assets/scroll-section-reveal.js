/* A section's edge scrolls normally. Its clipped contents catch up underneath it. */
(() => {
  'use strict';

  // t is the distance travelled since entering, in units of the shorter of
  // section height and viewport height. Both pieces have slope -5/3 at 7/15.
  function remaining(t) {
    if (t <= 0) return 1;
    if (t < 7 / 15) return 1 - t / .6;
    if (t >= 13 / 15) return 0;
    return (2 / 9) * ((13 / 15 - t) / .4) ** 3;
  }

  function fraction(value, fallback, max) {
    if (value == null || value.trim() === '') return fallback;
    const n = Number(value);
    return Number.isFinite(n) ? Math.min(max, Math.max(0, n)) : fallback;
  }

  function mount(scope = document) {
    const motion = matchMedia('(prefers-reduced-motion: reduce)');
    const panels = [...scope.querySelectorAll('[data-scroll-reveal]')];
    const boxes = panels.filter(el => el.querySelector(':scope > [data-reveal-layer]'));
    let frame = 0;
    let stopped = false;

    function clear(box) {
      box.style.removeProperty('--reveal-offset');
      box.style.removeProperty('--reveal-shade');
    }

    function refresh() {
      if (stopped) return;
      cancelAnimationFrame(frame);
      frame = 0;
      if (motion.matches) return boxes.forEach(clear);

      const h = document.documentElement.clientHeight;
      const poses = boxes.map(box => {
        const { top, height } = box.getBoundingClientRect();
        const unit = Math.min(height, h);
        const left = unit > 0 ? remaining((h - top) / unit) : 0;
        return {
          dy: -unit * fraction(box.dataset.depth, .35, .55) * left,
          shade: fraction(box.dataset.veil, .06, 1) * left
        };
      });
      // Measure every stable outer box before changing any inner layer.
      boxes.forEach((box, i) => {
        const { dy, shade } = poses[i];
        if (!dy && !shade) return clear(box);
        box.style.setProperty('--reveal-offset', dy.toFixed(3) + 'px');
        box.style.setProperty('--reveal-shade', shade.toFixed(5));
      });
    }

    function queue() {
      if (!frame && !stopped && !motion.matches) frame = requestAnimationFrame(refresh);
    }

    const resize = new ResizeObserver(queue);
    resize.observe(document.documentElement);
    if (document.body) resize.observe(document.body);
    boxes.forEach(box => resize.observe(box));
    window.addEventListener('scroll', queue, { passive: true });
    window.addEventListener('resize', queue);
    window.addEventListener('pageshow', refresh);
    motion.addEventListener('change', refresh);
    document.fonts?.ready.then(queue);
    refresh();

    function destroy() {
      stopped = true;
      cancelAnimationFrame(frame);
      resize.disconnect();
      window.removeEventListener('scroll', queue);
      window.removeEventListener('resize', queue);
      window.removeEventListener('pageshow', refresh);
      motion.removeEventListener('change', refresh);
      boxes.forEach(clear);
    }
    return { refresh, destroy };
  }

  window.ScrollSectionReveal = { mount, remaining };
})();
