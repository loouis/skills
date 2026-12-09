/* Scroll card stack. No dependencies.
   A tall section whose middle sticks while you scroll through it. How far you have scrolled sets one number, p, from 0
   (the first item in front) to n - 1 (the last). Everything is worked out from p on every frame: where each card sits,
   how big and how dark it is, where each item's name, line and button sit and how visible they are, and how far each
   key's colour is filled in. Nothing runs on a timer, so the words never lag behind the cards or finish without them.

   Markup it expects (see starter.html):
     [data-stack]           the section; gets [data-on] when motion is allowed (set it early, before first paint)
       [data-track]         the tall part you scroll through
         [data-pin]         sticks to the top of the window for the whole track
           [data-key]       optional buttons, one per item, that scroll to it; get --on (0 to 1) and aria-current
           [data-item]      one per item, in order
             [data-card]    the card; gets transform
               [data-veil]  optional dark layer over the card; gets opacity
             [data-part="name" | "line" | "more"]   the words; each gets translate and opacity

   If window.lenis exists (Lenis smooth scroll), the keys scroll through it. */
(() => {
  const PHONE = 760;            // at or under this width: phone layout and phone numbers
  const RISE = 1.115;           // a card still to come waits this many card heights below its place
  const BACK = { up: 26, shrink: 0.07, dark: 0.2, darkMax: 0.6, ease: 0.55 };   // a card one step behind the front one
  const LEAN_PHONE = 0.55;      // on phones, cards behind move back about half as far
  const TRAVEL = 0.25;          // the words travel this share of a card's rise per step (they move slower: a little depth)
  const TRAVEL_PHONE = 28;      // on phones, a fixed number of pixels, so the words stay clear of the card
  // Each part's own travel (share) and how far from its place it is gone (fade, in steps). Travelling further and fading
  // sooner makes the line and button arrive just after the name: a stagger made of distance, not delay.
  const PARTS = [
    { part: 'name', share: 1, fade: 0.5 },
    { part: 'line', share: 1.3, fade: 0.46 },
    { part: 'more', share: 1.7, fade: 0.4 },
  ];

  const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
  const smoothstep = t => t * t * (3 - 2 * t);
  // Each step further back moves up less than the one before, so the tops of the cards behind stay apart.
  const lift = d => (1 - BACK.ease ** d) / (1 - BACK.ease);
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');

  function go(y, smooth) {
    if (window.lenis) window.lenis.scrollTo(y, smooth ? { duration: 0.9 } : { immediate: true });
    else window.scrollTo({ top: y, behavior: smooth ? 'smooth' : 'instant' });
  }

  function setUp(section) {
    const track = section.querySelector('[data-track]');
    const pin = section.querySelector('[data-pin]');
    const items = [...section.querySelectorAll('[data-item]')];
    const cards = items.map(item => item.querySelector('[data-card]'));
    const veils = items.map(item => item.querySelector('[data-veil]'));
    const parts = items.map(item => PARTS.map(({ part }) => item.querySelector(`[data-part="${part}"]`)));
    const keys = [...section.querySelectorAll('[data-key]')];
    const n = items.length;
    let start = 0, step = 1, rise = 0, travel = 0, lean = 1, front = -1, near = false, queued = false, p = 0;
    const on = () => section.hasAttribute('data-on');

    // Only touch the page when a value has changed: compare with what was last written.
    let written = new WeakMap();
    function set(el, prop, value) {
      if (!el) return;
      let last = written.get(el);
      if (!last) written.set(el, (last = {}));
      if (last[prop] === value) return;
      last[prop] = value;
      if (prop.startsWith('--')) el.style.setProperty(prop, value);
      else el.style[prop] = value;
    }

    function measure() {
      if (!on()) return;
      step = Math.max(1, (track.offsetHeight - pin.offsetHeight) / Math.max(1, n - 1));
      start = track.getBoundingClientRect().top + scrollY;
      const phone = innerWidth <= PHONE, h = cards[0].offsetHeight;
      rise = phone ? pin.clientHeight - cards[0].offsetTop + 30 : h * RISE;
      lean = phone ? LEAN_PHONE : 1;
      travel = phone ? TRAVEL_PHONE : h * RISE * TRAVEL;
      written = new WeakMap();
      frame();
    }

    function setFront(a) {
      if (a === front) return;
      front = a;
      items.forEach((item, k) => item.toggleAttribute('data-front', k === a));
      keys.forEach((key, k) => (k === a ? key.setAttribute('aria-current', 'true') : key.removeAttribute('aria-current')));
    }

    function frame() {
      queued = false;
      if (!on()) return;
      p = clamp((scrollY - start) / step, 0, n - 1);
      for (let k = 0; k < n; k++) {
        // The cards. d > 0: this card is d steps behind the front one. d < 0: it is still to come, waiting below.
        const d = p - k;
        const y = d >= 0 ? -BACK.up * lift(d) * lean : rise * -d;
        const s = d >= 0 ? 1 - BACK.shrink * d : 1;
        set(cards[k], 'transform', `translate3d(0,${y.toFixed(1)}px,0) scale(${s.toFixed(4)})`);
        set(veils[k], 'opacity', (d >= 0 ? Math.min(BACK.darkMax, BACK.dark * d) : 0).toFixed(3));
        // The words. slot = how many steps this item is from the front (+ still to come, - gone by).
        const slot = k - p;
        PARTS.forEach(({ share, fade }, j) => {
          set(parts[k][j], 'translate', `0 ${(slot * travel * share).toFixed(1)}px`);
          set(parts[k][j], 'opacity', (1 - smoothstep(Math.min(1, Math.abs(slot) / fade))).toFixed(3));
        });
        // The key's colour crosses from one item to the next over a whole step.
        set(keys[k], '--on', Math.max(0, 1 - Math.abs(k - p)).toFixed(3));
      }
      setFront(clamp(Math.round(p), 0, n - 1));   // the front item is the nearest one, the one you can see
    }

    const ask = () => { if (near && !queued) { queued = true; requestAnimationFrame(frame); } };

    new IntersectionObserver(([entry]) => { near = !!entry?.isIntersecting; if (near) measure(); }, { rootMargin: '50% 0px' }).observe(section);
    addEventListener('scroll', ask, { passive: true });
    addEventListener('resize', measure);
    document.fonts?.ready.then(measure);

    // Tabbing to a hidden item's button brings that item to the front first.
    section.addEventListener('focusin', event => {
      const item = event.target.closest('[data-item]');
      if (!item || !on()) return;
      const k = items.indexOf(item);
      if (k !== front) { go(start + k * step, false); measure(); }
    });
    keys.forEach((key, k) => key.addEventListener('click', () => {
      if (on()) { measure(); go(start + k * step, true); }
      else items[k].scrollIntoView({ block: 'center', behavior: 'smooth' });
    }));

    // Less motion asked for: back to the plain list, with every inline style cleared.
    reduce.addEventListener('change', () => {
      section.toggleAttribute('data-on', !reduce.matches);
      front = -1;
      if (on()) { measure(); return; }
      for (const el of [...cards, ...veils, ...parts.flat()]) el?.removeAttribute('style');
      keys.forEach(key => { key.style.removeProperty('--on'); key.removeAttribute('aria-current'); });
      items.forEach(item => item.removeAttribute('data-front'));
      written = new WeakMap();
    });

    // For testing and for the demo: read p, jump to an item, re-measure.
    section.cardStack = { get p() { return p; }, get start() { return start; }, get step() { return step; }, measure, frame };
    measure();
  }

  document.querySelectorAll('[data-stack]').forEach(setUp);
})();
