// Reading, navigating and comparing each study work without this shortcut.
(() => {
  for (const button of document.querySelectorAll('[data-mk-copy]')) {
    const prompt=button.previousElementSibling, label=button.querySelector('span');
    let timer;
    button.hidden=false;
    button.addEventListener('click', async () => {
      clearTimeout(timer);
      let copied=false;
      try {
        await navigator.clipboard.writeText(prompt.textContent);
        copied=true;
      } catch {
        const selection=window.getSelection();
        const range=document.createRange();
        range.selectNodeContents(prompt);
        selection.removeAllRanges();
        selection.addRange(range);
        try { copied=document.execCommand('copy'); } catch {}
        if (copied) selection.removeAllRanges();
      }
      label.textContent=copied?'Copied ✓':'Text selected · copy it now';
      timer=setTimeout(()=>{label.textContent='Copy prompt';},2500);
    });
  }
})();
