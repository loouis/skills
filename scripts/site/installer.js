// Only names from the built catalogue may enter a shell command.
(() => {
  'use strict';
  const root = document.querySelector('[data-installer]');
  const data = document.getElementById('install-data');
  if (!root || !data) return;
  const skills = JSON.parse(data.textContent).filter(s => /^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(s.id) && !s.branch);
  const catalog = new Map(skills.map(s => [s.id, s]));
  const find = sel => root.querySelector(sel);
  const icon = path => `<svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none"
    stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="${path}"/></svg>`;
  const check = icon('M4 13l5 5 11-12');
  const cross = icon('M5 5l14 14M5 19 19 5');
  const copyIcon = icon('M8 8h12v13H8zM16 4V3H3v13h1');
  const count = n => n + (n === 1 ? ' skill' : ' skills');
  const search = window.SkillFinder(skills.map(s => ({...s, group:s.groupId})));

  root.innerHTML = `
    <section class="ip-picker" aria-label="Choose skills">
      <div class="ip-tools">
        <div class="ip-search" role="search">
          ${icon('M17 17l5 5M19 10.5a8.5 8.5 0 1 1-17 0 8.5 8.5 0 1 1 17 0')}
          <input type="search" maxlength="220" spellcheck="false" autocomplete="off" placeholder="Search skills or paste an X link"
            aria-label="Search skills" aria-keyshortcuts="/" aria-controls="ip-list">
          <kbd>/</kbd><button type="button" aria-label="Clear search" hidden>${cross}</button>
        </div>
        <div class="ip-actions">
          <div class="ip-filters" role="group" aria-label="Filter by type"></div>
          <button type="button" class="ip-bulk"></button>
        </div>
        <span class="sr" role="status" id="ip-result"></span>
        <button type="button" class="ip-skip">Jump to install options</button>
      </div>
      <div id="ip-list"></div>
      <div class="ip-empty" hidden><h2>No matching skills</h2><button type="button">Reset search and filters</button></div>
    </section>
    <div class="ip-side">
      <section class="ip-options" aria-labelledby="ip-title">
        <div class="ip-head">
          <h2 id="ip-title" tabindex="-1">Install options</h2>
          <button type="button" class="ip-close" aria-label="Close install options">${cross}</button>
        </div>
        <fieldset>
          <legend>Agent</legend>
          <div class="ip-modes">
            <label><input type="radio" name="ip-agent" value="codex" checked><span>Codex</span></label>
            <label><input type="radio" name="ip-agent" value="claude-code"><span>Claude Code</span></label>
            <label><input type="radio" name="ip-agent" value="codex claude-code"><span>Both</span></label>
          </div>
        </fieldset>
        <fieldset>
          <legend>Install for</legend>
          <div class="ip-modes">
            <label><input type="radio" name="ip-scope" value="project" checked><span>This project</span></label>
            <label><input type="radio" name="ip-scope" value="global"><span>All projects</span></label>
          </div>
        </fieldset>
        <div class="ip-selected">
          <strong></strong>
          <button type="button" class="ip-toggle" aria-controls="ip-tags" aria-expanded="false" hidden>
            <span></span>${icon('M6 9l6 6 6-6')}
          </button>
          <button type="button" class="ip-clear">Clear all</button>
        </div>
        <div class="ip-tags" id="ip-tags"></div>
        <div class="ip-command">
          <p>Choose a skill to see the install command.</p>
          <code tabindex="0" hidden></code>
        </div>
        <button type="button" class="ip-copy" disabled>${copyIcon}<span>Copy command</span></button>
        <span class="ip-notice" role="status"></span>
        <p class="ip-tip"></p>
      </section>
    </div>
    <div class="ip-bar" hidden>
      <button type="button" aria-haspopup="dialog"><span></span> Review command ${icon('M4 12h16m-7-7 7 7-7 7')}</button>
    </div>
    <dialog class="ip-dialog" aria-label="Install options"></dialog>
    <span class="sr" role="status" id="ip-total"></span>`;

  const input = find('.ip-search input'), clear = find('.ip-search button');
  const filters = find('.ip-filters'), bulk = find('.ip-bulk');
  const panel = find('.ip-options'), dialog = find('.ip-dialog');
  const bar = find('.ip-bar'), copy = find('.ip-copy'), code = find('.ip-command code');
  const tags = find('.ip-tags'), reset = find('.ip-clear'), toggle = find('.ip-toggle');
  const selected = new Set();
  let group = 'All', shown = [], timer;

  // Keep each checkbox mounted while filtering, including any checked ones.
  const rows = skills.map(({id,name,tile,summary,group,kind}, i) => {
    const row = document.createElement('label');
    row.className = 'ip-item';
    row.innerHTML = `<input type="checkbox" aria-labelledby="ip-name-${i}" aria-describedby="ip-summary-${i}">
      <span class="ip-row">
        <span class="ip-art" aria-hidden="true"></span>
        <span class="ip-caption"><strong id="ip-name-${i}"></strong><span class="ip-kind" aria-hidden="true"></span><span class="ip-summary" id="ip-summary-${i}"></span></span>
        <span class="ip-tick">${check}</span>
      </span>`;
    const image = row.querySelector('.ip-art');
    const [cols, lines, x, y] = tile;
    image.style.backgroundSize = (100*cols)+'% '+(100*lines)+'%';
    image.style.backgroundPosition = (100*x/Math.max(1,cols-1))+'% '+(100*y/Math.max(1,lines-1))+'%';
    row.querySelector('strong').textContent = name;
    row.querySelector('.ip-kind').textContent = kind && kind !== group ? group + ' · ' + kind : group;
    row.querySelector('.ip-summary').textContent = summary;
    const box = row.querySelector('input');
    box.value = id;
    box.onchange = () => {
      if (box.checked) selected.add(id);
      else selected.delete(id);
      update();
    };
    box.onfocus = () => {
      if (box.matches(':focus-visible')) row.scrollIntoView({block:'nearest'});
    };
    find('#ip-list').append(row);
    return {id, group, row, box};
  });
  const byID = new Map(rows.map(item => [item.id, item]));
  // Keep interactive UI work available under Motion, just as in the gallery.
  const matchesGroup = (s, name) => name === 'All' || s.group === name ||
    (name === 'Motion' && s.areas.includes('motion'));
  for (const name of new Set(['All', 'UI/UX', 'Motion', '3D', 'Games', ...skills.map(s => s.group)])) {
    const total = skills.filter(s => matchesGroup(s, name)).length;
    if (!total) continue;
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = name;
    button.dataset.type = name;
    const amount = document.createElement('span');
    amount.textContent = total;
    button.append(amount);
    button.onclick = () => { group = name; filter(); };
    filters.append(button);
  }

  function filter() {
    const picker = find('.ip-picker');
    const scrolled = picker.getBoundingClientRect().top < 0;
    shown = search(input.value.trim()).items.map(item => byID.get(item.id))
      .filter(item => matchesGroup(catalog.get(item.id), group));
    const results = new Set(shown);
    for (const item of rows) item.row.hidden = !results.has(item);
    const list = find('#ip-list');
    for (const {row} of shown) list.append(row);
    for (const button of filters.children) button.setAttribute('aria-pressed', button.dataset.type === group);
    clear.hidden = !input.value;
    find('.ip-search kbd').hidden = !!input.value;
    find('.ip-empty').hidden = !!shown.length;
    find('#ip-result').textContent = count(shown.length) + ' found';
    updateBulk();
    if (scrolled) picker.scrollIntoView({block:'start'});
  }
  function updateBulk() {
    bulk.hidden = !shown.length;
    bulk.textContent = (shown.every(s => selected.has(s.id)) ? 'Deselect' : 'Select') + (shown.length > 1 ? ' all ' + shown.length : '');
  }
  bulk.onclick = () => {
    const remove = shown.every(s => selected.has(s.id));
    for (const {id} of shown) remove ? selected.delete(id) : selected.add(id);
    update();
  };
  input.oninput = filter;
  function resetSearch() {
    input.value = '';
    filter();
    input.focus();
  }
  clear.onclick = resetSearch;
  find('.ip-empty button').onclick = () => { group = 'All'; resetSearch(); };
  input.onkeydown = e => {
    if (e.isComposing) return;
    if (e.key === 'Escape') { e.preventDefault(); resetSearch(); }
    if (e.key === 'Enter' && shown.length) {
      e.preventDefault();
      shown[0].box.focus();
    }
  };
  document.addEventListener('keydown', e => {
    if (e.key === '/' && !e.ctrlKey && !e.altKey && !e.metaKey && !dialog.open && document.activeElement !== input) {
      e.preventDefault();
      input.focus();
      input.select();
    }
  });

  function resetCopy() {
    clearTimeout(timer);
    copy.classList.remove('is-copied');
    copy.innerHTML = copyIcon + '<span>Copy command</span>';
    find('.ip-notice').textContent = '';
  }
  function command() {
    resetCopy();
    const agents = find('[name=ip-agent]:checked').value;
    const global = find('[name=ip-scope]:checked').value === 'global';
    code.replaceChildren();
    if (selected.size) {
      code.append('npx skills add loouis/skills');
      const args = ['--skill', ...selected, '--agent', ...agents.split(' ')];
      if (global) args.push('--global');
      for (const arg of args) {
        const token = document.createElement('span');
        token.textContent = arg;
        if (arg.startsWith('--')) token.className = 'ip-flag';
        code.append(' ', token);
      }
    }
    code.hidden = !selected.size;
    code.scrollTop = 0;
    find('.ip-command p').hidden = !!selected.size;
    copy.disabled = !selected.size;
    find('.ip-tip').textContent = (global
      ? 'Run in your terminal to use these skills across all projects.'
      : 'Run in a terminal from your project folder. Choose Project if prompted.') + ' Requires Node.js 22.20 or later.';
  }
  // Only known radio values can change the selected agent. The default stays local.
  function saveSelection() {
    const url = new URL(location.href);
    const tool = find('[name=ip-agent]:checked').value;
    const suffix = tool === 'codex' ? '' : '&agent=' + (tool === 'claude-code' ? 'claude-code' : 'both');
    url.hash = [...selected].join(',') + suffix;
    try { history.replaceState(history.state, '', url); } catch { /* Some local viewers restrict URL changes. */ }
  }
  panel.onchange = () => { command(); saveSelection(); };
  copy.onclick = async () => {
    const text = code.textContent;
    if (!text) return;
    resetCopy();
    let copied = false;
    try {
      await navigator.clipboard.writeText(text);
      copied = true;
    } catch {
      if (code.textContent !== text) return;
      const selection = window.getSelection();
      const range = document.createRange();
      range.selectNodeContents(code);
      selection.removeAllRanges();
      selection.addRange(range);
      try { copied = document.execCommand('copy'); } catch {}
      if (copied) selection.removeAllRanges();
    }
    if (code.textContent !== text) return;
    if (copied) {
      copy.classList.add('is-copied');
      copy.innerHTML = check + '<span>Copied</span>';
      find('.ip-notice').textContent = 'Command copied';
      timer = setTimeout(resetCopy, 2000);
    } else {
      find('.ip-notice').textContent = 'Command selected. Use your device’s Copy action.';
    }
  };

  // Keep Copy a short tab away when a whole group has been selected.
  toggle.onclick = () => {
    tags.hidden = !tags.hidden;
    toggle.setAttribute('aria-expanded', !tags.hidden);
  };
  function update(save = true) {
    for (const {box,id} of rows) box.checked = selected.has(id);
    updateBulk();
    const total = selected.size;
    const detail = find('.ip-selected strong');
    detail.hidden = total > 3;
    toggle.hidden = !detail.hidden;
    if (toggle.hidden) toggle.setAttribute('aria-expanded', 'false');
    detail.textContent = total + ' selected';
    toggle.querySelector('span').textContent = detail.textContent;
    find('#ip-total').textContent = count(total) + ' selected';
    reset.hidden = !total;
    tags.hidden = !total || (!toggle.hidden && toggle.getAttribute('aria-expanded') === 'false');
    tags.replaceChildren();
    for (const id of selected) {
      const remove = document.createElement('button');
      remove.type = 'button';
      remove.textContent = catalog.get(id).name;
      remove.setAttribute('aria-label', 'Remove ' + remove.textContent);
      remove.insertAdjacentHTML('beforeend', cross);
      remove.onclick = () => {
        const index = [...tags.children].indexOf(remove);
        selected.delete(id);
        update();
        (tags.children[index] || tags.lastElementChild || find('[name=ip-agent]:checked')).focus();
      };
      tags.append(remove);
    }
    bar.hidden = !total;
    find('.ip-bar span').textContent = total + ' selected';
    command();
    if (save) saveSelection();
  }
  reset.onclick = () => {
    selected.clear();
    update();
    if (dialog.open) dialog.close();
    else input.focus();
  };
  function read() {
    if (['#main','#manual'].includes(location.hash)) { update(false); return; }
    selected.clear();
    const [ids, ...fields] = location.hash.slice(1).split('&');
    const agent = new URLSearchParams(fields.join('&')).get('agent');
    const tool = agent === 'claude-code' ? 'claude-code' : agent === 'both' ? 'codex claude-code' : 'codex';
    find('[name=ip-agent][value="' + tool + '"]').checked = true;
    for (const part of ids.split(',')) {
      try {
        const id = decodeURIComponent(part);
        if (catalog.has(id)) selected.add(id);
      } catch { /* Ignore malformed links. */ }
    }
    update(false);
  }

  // The same options and command move into a sheet on narrow screens.
  const compact = matchMedia('(max-width: 840px), (max-height: 550px)');
  const review = find('.ip-bar button');
  review.onclick = () => {
    dialog.append(panel);
    dialog.showModal();
    find('.ip-close').focus();
  };
  find('.ip-close').onclick = () => dialog.close();
  dialog.onclose = () => {
    find('.ip-side').append(panel);
    if (!selected.size) find('.ip-filters [aria-pressed=true]').focus({preventScroll:true});
  };
  dialog.onclick = e => { if (e.target === dialog) dialog.close(); };
  compact.addEventListener('change', () => {
    if (dialog.open && !compact.matches) dialog.close();
  });
  find('.ip-skip').onclick = () => {
    if (compact.matches) review.click();
    else find('[name=ip-agent]:checked').focus();
  };
  window.addEventListener('hashchange', read);
  filter();
  read();
})();
