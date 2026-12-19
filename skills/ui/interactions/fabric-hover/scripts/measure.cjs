// Trace only the self-contained demo. Kept separate from pixel-readback checks.
const puppeteer = require("puppeteer");
const url = process.argv[2] || "http://127.0.0.1:4173/demo/";
const round = n => +n.toFixed(2);

function presentations(buffer) {
  const events = JSON.parse(Buffer.from(buffer).toString("utf8")).traceEvents;
  const start = events.find(e => e.name === "fabric-start");
  const end = events.find(e => e.name === "fabric-end" && e.pid === start?.pid);
  if (!start || !end) return null;
  const times = events.filter(e => e.pid === start.pid && e.name === "AnimationFrame::Presentation"
    && e.ts >= start.ts && e.ts <= end.ts).map(e => e.ts).sort((a,b) => a-b);
  const gaps = [];
  let last = times[0];
  for (const t of times) {
    if (t - last < 4000) continue; // Trace timestamps are in microseconds.
    gaps.push((t-last)/1000);
    last = t;
  }
  if (!gaps.length) return null;
  gaps.sort((a,b) => a-b);
  const percentile = q => round(gaps[Math.ceil(q*gaps.length)-1]);
  return {
    intervals:gaps.length, estimatedHz:round(1e6*gaps.length/(last-times[0])),
    medianMs:percentile(.5), p95Ms:percentile(.95), worstMs:percentile(1),
  };
}

async function measure(browser, withFilm) {
  const page = await browser.newPage();
  await page.setViewport({width:1440, height:900, deviceScaleFactor:2});
  await page.goto(url, {waitUntil:"load"});
  await page.evaluate(() => Promise.all([...document.images].map(image => image.decode())));
  if (withFilm) {
    await page.click("#film");
    await page.waitForFunction(() => preview.currentTime > .1 && preview.readyState >= 2);
  }
  for (let pass = 0; pass <= 5; pass++) {
    await page.tracing.start({categories:["devtools.timeline","blink.user_timing","disabled-by-default-devtools.timeline.frame"]});
    const sample = await page.evaluate(async () => {
      const gl = WebGL2RenderingContext.prototype;
      const draw = gl.drawElements, upload = gl.texImage2D;
      let submitted, draws = 0, stills = 0, films = 0;
      gl.drawElements = function (...args) {
        draw.apply(this, args);
        draws++;
        submitted ??= performance.now();
      };
      gl.texImage2D = function (...args) {
        upload.apply(this, args);
        if (args.at(-1) instanceof HTMLVideoElement) films++;
        if (args.at(-1) instanceof HTMLCanvasElement) stills++;
      };
      try {
        performance.mark("fabric-start");
        const start = performance.now();
        if (!effect.sweep(row) || !submitted) throw Error("Check WebGL, visibility and motion preferences");
        const canvas = row.querySelector("canvas");
        const buffer = [canvas.width,canvas.height];
        let first, last, callbacks = 0;
        await new Promise(resolve => {
          function sample(now) {
            first ??= now;
            last = now;
            callbacks++;
            if (now - start < 1800) requestAnimationFrame(sample);
            else resolve();
          }
          requestAnimationFrame(sample);
        });
        performance.mark("fabric-end");
        return {buffer, firstSubmitMs:submitted-start, callbackHz:1000*(callbacks-1)/(last-first), draws, stills, films};
      } finally {
        gl.drawElements = draw;
        gl.texImage2D = upload;
      }
    });
    const result = presentations(await page.tracing.stop());
    console.log(JSON.stringify({media:withFilm ? "film" : "stills", pass, ...sample,
      firstSubmitMs:round(sample.firstSubmitMs), callbackHz:round(sample.callbackHz), presentation:result}));
    await page.waitForFunction(() => !document.querySelector("canvas,[data-draped]"));
  }
  await page.close();
}

(async () => {
  const browser = await puppeteer.launch({headless:true});
  try {
    console.error(await browser.version(), "headless, 1440 × 900 @2×. Pass 0 is first use. Trace rates are estimates.");
    await measure(browser, false);
    await measure(browser, true);
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
