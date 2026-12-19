// All four studies are original drawings. Data URLs also work in the file preview.
const prints = (() => {
  const repeat = (n, draw) => Array.from({length:n}, (_, i) => draw(i)).join("");
  function poster(w, h, paper, art) {
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">
      <rect width="100%" height="100%" fill="${paper}"/>${art}</svg>`;
    return "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
  }
  const orbit = poster(900, 1100, "#193ced", `
    <g fill="#f4f1e6" font-family="Helvetica Neue,Arial,sans-serif">
      <text x="36" y="223" font-size="255" letter-spacing="-19" font-weight="500">Orbit</text>
      <text x="856" y="78" font-size="42" text-anchor="end">(O)</text>
      <text x="48" y="1052" font-size="29" letter-spacing=".7">FIELD RECORDINGS</text>
      <text x="850" y="1052" font-family="monospace" font-size="29" text-anchor="end">33 ⅓</text>
    </g>
    <g fill="none" stroke="#f4f1e6" stroke-width="8.5">
    ${repeat(45, i => {
      const t = i / 44, a = t * Math.PI;
      return `<ellipse cx="${208+484*t}" cy="${645+113*Math.sin(2*a)}" rx="${198+95*Math.sin(a)}" ry="${288-125*Math.sin(a)}" transform="rotate(${-39+84*t} ${208+484*t} ${645+113*Math.sin(2*a)})"/>`;
    })}</g>`);
  const axis = poster(640, 640, "#ff4c21", repeat(15, i => {
    const f = i / 14;
    return `<ellipse transform="translate(${320+114*(f-.5)} ${320+278*(f-.5)}) rotate(${(f-.5)*1.7*180/Math.PI})"
      rx="245" ry="${52+34*Math.cos((f-.5)*Math.PI)}" fill="#141310" stroke="#ff4c21" stroke-width="4"/>`;
  }));
  const veil = poster(1000, 900, "#121214", `
    <defs>
      <linearGradient id="foil" x1="0" y1=".5" x2="1" y2=".45">
        <stop stop-color="#1f2024"/><stop offset=".14" stop-color="#78787c"/>
        <stop offset=".27" stop-color="#fafaf7"/><stop offset=".36" stop-color="#909199"/>
        <stop offset=".56" stop-color="#151519"/><stop offset=".76" stop-color="#aaaeb5"/>
        <stop offset=".87" stop-color="#fffffa"/><stop offset="1" stop-color="#2d2d34"/>
      </linearGradient>
    </defs>
    <g transform="rotate(-23 500 450)" stroke="url(#foil)" stroke-width="4" fill="none">
      ${repeat(118, i => {
        const k = i/117, t = k*Math.PI;
        const y = 90+710*k, bow = 300*Math.sin(t*2+.9);
        return `<path d="M${75+125*Math.sin(t)} ${y} C${420-250*k} ${y+bow-210} ${545+310*k} ${y-bow+210} ${918-80*Math.sin(t)} ${y-93}"/>`;
      })}
    </g>
    <text x="46" y="815" fill="#fff" font-family="Times New Roman,serif" font-size="254" font-style="italic" letter-spacing="-16">Veil</text>
    <text x="940" y="83" fill="#fff" font-family="monospace" font-size="27" text-anchor="end">V—03</text>`);
  const signal = poster(720, 1010, "#dafe61", `
    <g fill="#181915" font-family="Helvetica Neue,Arial,sans-serif">
      <text x="32" y="167" font-size="196" letter-spacing="-14" font-weight="bold">Signal</text>
      <text x="44" y="962" font-size="27" letter-spacing=".8">RADIO SERIES</text>
      <text x="674" y="962" font-size="27" text-anchor="end">21:00—23:00</text>
      <g transform="translate(359 548)">
        ${repeat(33,i=>`<path d="M24 -22 L303 -9 L303 9 L24 22 Z" transform="rotate(${360*i/33})"/>`)}
        <circle r="67" fill="#dafe61"/><circle r="28"/>
      </g>
    </g>`);
  return [
    { key:"orbit", src:orbit, alt:"Ivory elliptical lines winding across a blue record sleeve.", title:"Orbit", kind:"Record sleeve" },
    { key:"axis", src:axis, alt:"A twist of black discs on vermilion.", title:"Axis", kind:"Motion print" },
    { key:"veil", src:veil, alt:"A silver ribbon of fine parallel threads on black.", title:"Veil", kind:"Cover study" },
    { key:"signal", src:signal, alt:"Black radial bars on a chartreuse radio poster.", title:"Signal", kind:"Radio poster" },
  ];
})();
