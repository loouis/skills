// A card plays one short, silent excerpt. Leave the link and its poster intact.
(() => {
  'use strict';
  const cards = document.querySelectorAll('.tile[data-motion]');
  if (!cards.length || !document.createElement('video').canPlayType('video/mp4')) return;

  const hover = matchMedia('(any-hover:hover)');
  const reduced = matchMedia('(prefers-reduced-motion:reduce)');
  const data = matchMedia('(prefers-reduced-data:reduce)');
  const connection = navigator.connection;
  const manual = () => reduced.matches || data.matches || connection?.saveData;
  let current, pending;

  function stop() {
    clearTimeout(pending?.timer);
    pending = null;
    if (!current) return;
    const { video, watch, clearLabel } = current;
    current = null;
    watch?.disconnect();
    clearLabel();
    video.pause();
    video.removeAttribute('src');
    video.load();
    video.remove();
  }

  for (const card of cards) {
    const link = card.querySelector('.tile-link');
    const art = link?.querySelector('.tile-art');
    if (!art) continue;
    const name = link.querySelector('h3')?.textContent || card.dataset.id;
    const toggle = document.createElement('button');
    toggle.className = 'motion-toggle';
    toggle.type = 'button';
    toggle.innerHTML = '<svg viewBox="0 0 20 20" width="18" height="18" fill="currentColor" aria-hidden="true"><path d="M6 3 17 10 6 17Z"/><path d="M5 5h10v10H5Z"/></svg>';
    const label = playing => {
      toggle.toggleAttribute('data-playing',playing);
      toggle.setAttribute('aria-label', (playing ? 'Stop' : 'Play') + ' preview of ' + name);
    };
    label(false);
    link.after(toggle);
    let entered = false;

    function start() {
      stop();
      if (card.hidden || document.hidden || document.querySelector('dialog[open]')) return;
      const video = document.createElement('video');
      video.muted = video.defaultMuted = video.playsInline = true;
      video.disablePictureInPicture = true;
      video.setAttribute('aria-hidden','true');
      video.className = 'motion-clip';
      const finish = () => { if (current?.video === video) stop(); };
      const watch = window.IntersectionObserver && new IntersectionObserver(([entry]) => {
        if (!entry.isIntersecting || entry.intersectionRatio < .25) finish();
      }, { threshold: .25 });
      current = { card, video, watch, clearLabel: () => label(false) };
      watch?.observe(art);
      label(true);
      video.addEventListener('ended',finish);
      video.addEventListener('error',finish);
      video.addEventListener('playing',() => video.classList.add('ready'),{once:true});
      video.src = card.dataset.motion;
      art.insertBefore(video,art.querySelector('.more'));
      video.play().catch(finish);
    }

    function cue() {
      if (manual() || current?.card === card || pending?.card === card) return;
      stop();
      pending = { card, timer: setTimeout(start,180) };
    }
    function leave() {
      if (current?.card === card || pending?.card === card) stop();
    }
    // Actual pointer motion prevents scrolling the grid past a stationary
    // cursor from requesting media. A short dwell skips flyovers.
    card.addEventListener('pointermove',e => {
      if (entered || e.pointerType === 'touch' || !hover.matches || !link.contains(e.target)) return;
      entered = true;
      cue();
    });
    card.addEventListener('pointerleave',e => {
      entered = false;
      if (e.pointerType !== 'touch') leave();
    });
    link.addEventListener('focus',() => { if (link.matches(':focus-visible')) cue(); });
    card.addEventListener('focusout',e => {
      if (e.relatedTarget !== toggle && e.relatedTarget !== link) leave();
    });
    toggle.addEventListener('click',() => {
      entered = card.matches(':hover');
      if (current?.card === card) stop(); else start();
    });
  }
  document.addEventListener('layoutchange',stop);
  document.addEventListener('keydown',e => { if (e.key === 'Escape') stop(); });
  document.addEventListener('pointerdown',e => {
    const owner = current || pending;
    if (owner && !owner.card.contains(e.target)) stop();
  },true);
  document.addEventListener('click',e => {
    if (e.target.closest('a')) stop();
  },true);
  document.addEventListener('visibilitychange',stop);
  window.addEventListener('pagehide',stop);
  window.addEventListener('blur',stop);
  window.addEventListener('hashchange',stop);
  const applyPreference = () => { if (manual()) stop(); };
  reduced.addEventListener('change',applyPreference);
  data.addEventListener('change',applyPreference);
  connection?.addEventListener?.('change',applyPreference);
})();
