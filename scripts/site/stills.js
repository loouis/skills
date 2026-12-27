// A still stays in place until the visitor requests another view.
// The picture, skill link and full demo remain available at every step.
(() => {
  'use strict';
  const cards = document.querySelectorAll('.tile[data-stills]');
  if (!cards.length) return;
  const hover = matchMedia('(any-hover:hover)');
  const reduced = matchMedia('(prefers-reduced-motion:reduce)');
  const data = matchMedia('(prefers-reduced-data:reduce)');
  const manual = () => reduced.matches || data.matches || navigator.connection?.saveData;
  let active, pending;

  function close() {
    clearTimeout(pending?.timer);
    pending = null;
    active?.watch?.disconnect();
    active?.reset();
    active = null;
  }

  for (const card of cards) {
    const link = card.querySelector('.tile-link');
    const art = link?.querySelector('.tile-art');
    if (!art) continue;
    const poster = art.querySelector('picture');
    const name = link.querySelector('h3')?.textContent || card.dataset.id;
    const views = JSON.parse(card.dataset.stills);
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'still-toggle';
    button.innerHTML = '<svg aria-hidden="true" width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linejoin="round" stroke-linecap="round"><path d="m2 8 10-5 10 5-10 5zM2 12l10 5 10-5M2 16l10 5 10-5"/></svg>';
    const caption = document.createElement('span');
    caption.className = 'still-label';
    caption.setAttribute('role','status');
    link.after(button);
    art.append(caption);
    let index = -1, frame, loading, entered = false;

    function prompt() {
      const next = index+1;
      const label = next===views.length ? 'Close comparison' : 'Show '+views[next][0];
      button.title = label;
      button.setAttribute('aria-label',label+' · '+name);
    }
    prompt();

    function reset() {
      loading?.removeAttribute('src');
      loading = null;
      frame?.remove();
      frame = null;
      poster.removeAttribute('aria-hidden');
      caption.replaceChildren();
      button.removeAttribute('aria-busy');
      index = -1;
      prompt();
    }

    async function show(n) {
      if (active?.card !== card) close();
      if (n===views.length || card.hidden || document.hidden || document.querySelector('dialog[open]')) {
        close(); return;
      }
      if (!active) {
        const watch = window.IntersectionObserver && new IntersectionObserver(([entry]) => {
          if (!entry.isIntersecting && active?.watch===watch) close();
        });
        active = {card, reset, watch};
        watch?.observe(art);
      }
      const [label,url,alt] = views[n];
      loading?.removeAttribute('src');
      loading = null;
      let slide;
      if (url) {
        const img = loading = new Image();
        img.alt = '';
        button.setAttribute('aria-busy','true');
        img.src = url;
        try { await img.decode(); }
        catch {
          if (img===loading) close();
          return;
        }
        if (img!==loading) return; // A different choice or a dismissal won the race.
        loading = null;
        slide = document.createElement('span');
        slide.className = 'still-image';
        if (card.dataset.id==='blender-screen-water') slide.append(img.cloneNode());
        img.alt = alt;
        slide.append(img);
      }
      button.removeAttribute('aria-busy');
      frame?.remove();
      if (!slide && document.body.classList.contains('as-index')) {
        // A comparison can return to the cover as a labelled step. Give
        // the wide index that same picture, while keeping one accessible alt.
        const source=poster.querySelector('img');
        slide=new Image();
        slide.className='index-copy';slide.alt='';
        slide.src=source.currentSrc || source.src;
      }
      if (slide) {
        art.insertBefore(slide,art.querySelector('.more'));
        if(url)poster.setAttribute('aria-hidden','true');
        else poster.removeAttribute('aria-hidden');
      } else poster.removeAttribute('aria-hidden');
      frame = slide;
      index = n;
      const count = document.createElement('span');
      count.textContent = (n+1)+'/'+views.length;
      caption.replaceChildren(label,count);
      prompt();
    }

    function cue() {
      if (manual() || active?.card===card || pending?.card===card) return;
      close();
      pending = {card,timer:setTimeout(() => show(0),240)};
    }
    function leave() {
      if (active?.card===card || pending?.card===card) close();
    }
    card.addEventListener('pointermove',e => {
      if (entered || e.pointerType==='touch' || !hover.matches || !link.contains(e.target)) return;
      entered = true;
      cue();
    });
    card.addEventListener('pointerleave',e => {
      entered = false;
      if (e.pointerType!=='touch') leave();
    });
    link.addEventListener('focus',() => { if (link.matches(':focus-visible')) cue(); });
    card.addEventListener('focusout',e => {
      if (e.relatedTarget!==button && e.relatedTarget!==link) leave();
    });
    button.addEventListener('click',() => {
      entered = card.matches(':hover');
      if (!loading) show(index+1);
    });
    button.addEventListener('keydown',e => {
      if (e.key!=='ArrowLeft' && e.key!=='ArrowRight') return;
      e.preventDefault();
      if (loading) return;
      const next = (index+1)%views.length;
      const previous = index>0 ? index-1 : views.length-1;
      show(e.key==='ArrowRight' ? next : previous);
    });
  }
  document.addEventListener('layoutchange',close);
  document.addEventListener('keydown',e => { if (e.key==='Escape') close(); });
  document.addEventListener('pointerdown',e => {
    const owner = active || pending;
    if (owner && !owner.card.contains(e.target)) close();
  },true);
  document.addEventListener('click',e => { if (e.target.closest('a')) close(); },true);
  document.addEventListener('visibilitychange',close);
  for (const event of ['pagehide','blur','hashchange']) window.addEventListener(event,close);
  const applyPreference = () => { if (manual()) close(); };
  reduced.addEventListener('change',applyPreference);
  data.addEventListener('change',applyPreference);
  navigator.connection?.addEventListener?.('change',applyPreference);
})();
