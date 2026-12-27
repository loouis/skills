(function(){
  'use strict';
  const pad=n=>String(n).padStart(2,'0');
  const ready=document.fonts.ready.then(()=>{
    const names=DeckPrints.names;
    const descriptions=[
      'Black waves across bright pink paper.',
      'White elliptical lines on blue.',
      'A pale flower on red.',
      'Green lines twisting on black.',
      'A spiral of black squares on yellow.'
    ];
    const deck=CurvedDeck.mount(document.querySelector('main canvas'),{
      posters:DeckPrints.create(),
      onChange(i){
        document.querySelector('#counter').textContent=pad(i+1)+' / '+pad(names.length);
        document.querySelector('#label').textContent=names[i];
      },
      onSettle(i){
        document.querySelector('#announcement').textContent=names[i]+', poster '+(i+1)+' of '+names.length+'. '+descriptions[i];
      }
    });
    const [previous,next]=document.querySelectorAll('main button');
    previous.onclick=()=>deck.go(-1);next.onclick=()=>deck.go(1);
    window.posterDeck=deck;
    document.documentElement.dataset.ready='true';
    window.addEventListener('pagehide',e=>{if(!e.persisted)deck.dispose()});
    return deck;
  });
  window.__demoPose=async function(mode){
    const deck=await ready;
    document.documentElement.toggleAttribute('data-cover',mode==='cover');
    await new Promise(done=>requestAnimationFrame(done));
    deck.resize();deck.seek(0);
    await new Promise(done=>requestAnimationFrame(done));
  };
})();
