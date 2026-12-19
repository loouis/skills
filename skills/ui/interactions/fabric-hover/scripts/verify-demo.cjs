// Run against a served copy. All counters and readbacks stay in this test.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const puppeteer = require("puppeteer");

const output = process.argv[2];
const url = process.argv[3] || "http://127.0.0.1:4173/demo/";
if (!output) throw new Error("Pass a new directory for the screenshots");
fs.mkdirSync(output);
const wait = ms => new Promise(resolve => setTimeout(resolve, ms));

async function verify(browser) {
  const page = await browser.newPage();
  page.setDefaultTimeout(8500);
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  page.on("response", response => {
    if (response.status() >= 400) errors.push(response.status() + " " + response.url().slice(0, 120));
  });
  await page.evaluateOnNewDocument(() => {
    window.stats = { draws: 0, uploads: 0, films: 0 };
    const proto = WebGL2RenderingContext.prototype;
    const draw = proto.drawElements, upload = proto.texImage2D;
    proto.texImage2D = function (...args) {
      const result = upload.apply(this, args);
      const source = args.at(-1);
      if (source) stats.uploads++;
      if (source instanceof HTMLVideoElement) stats.films++;
      return result;
    };
    proto.drawElements = function (...args) {
      draw.apply(this, args);
      // Sample a solid print and the first gutter before the buffer is presented.
      if (++stats.draws !== 4) return;
      const rects = [...document.querySelectorAll("[data-fabric-tile]")].map(el => el.getBoundingClientRect());
      const box = this.canvas.getBoundingClientRect();
      const alpha = x => {
        const pixel = new Uint8Array(4);
        this.readPixels((x - box.left) * this.canvas.width / box.width,
          (box.bottom - rects[0].top - 40) * this.canvas.height / box.height,
          1, 1, this.RGBA, this.UNSIGNED_BYTE, pixel);
        return pixel[3];
      };
      stats.alpha = [alpha(rects[0].left + 30), alpha((rects[0].right + rects[1].left) / 2)];
      stats.error = this.getError();
    };
  });
  const capture = name => page.screenshot({ path:path.join(output, name + ".png"), captureBeyondViewport:false });
  const until = fn => page.waitForFunction(fn);
  const clean = () => until(() => !document.querySelector("canvas,[data-draped],[data-fabric-covered],[data-back]"));
  const counts = () => page.evaluate(() => [stats.draws,stats.uploads]);
  const idle = async () => {
    const before = await counts();
    await wait(220);
    assert.deepEqual(await counts(), before, "renderer still active at rest");
  };
  async function visit(width, height, isMobile = false) {
    await page.setViewport({width, height, isMobile, hasTouch:isMobile, deviceScaleFactor:isMobile ? 2 : 1});
    await page.goto(url, {waitUntil:"load"});
    await page.evaluate(() => Promise.all([...document.images].map(image => image.decode())));
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
    assert.equal(await page.evaluate(() => document.querySelectorAll("[data-fabric-tile]").length), 4);
  }

  await visit(1280, 820);
  await capture("grid");
  assert.equal(await page.evaluate(() => preview.hasAttribute("src")), false);
  const aim = await page.evaluate(() => {
    const [a,b] = [...document.querySelectorAll("[data-fabric-tile]")].map(el => el.getBoundingClientRect());
    return {gap:(a.right+b.left)/2, x:b.left+b.width/2, y:b.top+72};
  });
  await page.mouse.move(aim.gap, aim.y);
  await until(() => document.querySelectorAll("[data-draped]").length === 4);
  assert.deepEqual(await page.evaluate(() => [stats.alpha,stats.error]), [[255,0],0]);
  const uploaded = (await counts())[1];
  for (const name of ["original","silk","canvas","pleats","flag"]) {
    const previous = (await counts())[0];
    await page.click('[data-kind="' + name + '"]');
    await until(() => document.querySelectorAll("[data-draped]").length === 4);
    await wait(385);
    assert.ok((await counts())[0] > previous + 4);
    assert.equal((await counts())[1], uploaded, "reuse all four stills including the idle poster");
    await capture(name);
  }
  await page.click('[data-kind="original"]');
  await page.click("#follow");
  await page.mouse.move(aim.x, aim.y);
  await until(() => document.querySelectorAll("[data-fabric-tile][style*='--fabric-pose']").length === 4);
  assert.equal(await page.evaluate(() => document.querySelectorAll("[data-draped]").length), 0);
  await idle();
  await capture("follow");
  await page.mouse.move(1, 1);
  await clean();
  await page.click("#follow");
  await page.click("#film");
  await until(() => preview.currentTime > .2 && preview.readyState >= 2);
  await page.mouse.move(aim.x, aim.y);
  await until(() => stats.films > 0 && document.querySelectorAll("[data-draped]").length === 4);
  assert.ok(await page.evaluate(async () => {
    const before = stats.uploads;
    // Reproduce the transient decoder gap at a loop boundary.
    Object.defineProperty(preview, "readyState", {value:1, configurable:true});
    try { await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))); }
    finally { delete preview.readyState; }
    return stats.uploads === before && home.hasAttribute("data-draped");
  }), "hold the last live frame across a decoder gap");
  const entry = await page.evaluate(() => {
    const before = stats.uploads;
    home.parentElement.click();
    return [stats.uploads-before, document.querySelectorAll("dialog [data-fabric-covered]").length,
      !!document.querySelector("dialog canvas"), document.querySelectorAll("video").length];
  });
  assert.deepEqual(entry, [0,4,true,1], "opening should reuse the warm textures");
  await wait(190);
  await capture("enter");
  await clean();
  await until(() => preview.closest("dialog") && !preview.paused && preview.readyState >= 2);
  const exit = await page.evaluate(() => {
    const t = preview.currentTime;
    document.querySelector("#close").click();
    return [document.querySelectorAll("#grid [data-fabric-covered]").length, !!document.querySelector("dialog[data-back] canvas"),
      preview.parentElement === home, Math.abs(preview.currentTime - t) < .15];
  });
  assert.deepEqual(exit, [4,true,true,true]);
  await wait(185);
  await capture("return");
  await clean();
  await until(() => !dialog.open && !preview.paused);
  await idle();
  await page.click("#film");
  assert.ok(await page.evaluate(() => preview.paused));

  await page.focus("[data-fabric-row] button");
  await page.keyboard.press("Enter");
  await until(() => dialog.open);
  await page.mouse.wheel({deltaY:200});
  await clean();
  await until(() => dialog.scrollTop > 0);
  await page.keyboard.press("Escape");
  await until(() => !dialog.open);
  await clean();
  assert.ok(await page.evaluate(() => document.activeElement === row.querySelector("button")));

  // A stale scroll event during reuse can end the next pull on its first frame.
  await page.keyboard.press("Enter");
  await until(() => dialog.open);
  await page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
  assert.ok(await page.evaluate(() => dialog.scrollTop === 0 && !!dialog.querySelector("canvas")));
  await page.keyboard.press("Escape");
  await until(() => !dialog.open);
  await clean();

  await page.click("#sweep");
  await until(() => document.querySelector("canvas"));
  await page.emulateMediaFeatures([{name:"prefers-reduced-motion", value:"reduce"}]);
  await clean();
  assert.ok(await page.evaluate(() => sweep.disabled && !effect.sweep()));
  await page.click("[data-fabric-row] button");
  assert.ok(await page.evaluate(() => dialog.open && !document.querySelector("canvas")));
  await page.keyboard.press("Escape");
  await page.emulateMediaFeatures([{name:"prefers-reduced-motion", value:"no-preference"}]);
  await until(() => !sweep.disabled);
  assert.deepEqual(await page.evaluate(() => {
    const blank = document.createElement("section");
    blank.dataset.fabricRow = "";
    blank.innerHTML = '<span data-fabric-tile="empty" style="height:80px"><img alt="Unavailable"></span>';
    grid.prepend(blank);
    const result = [effect.sweep(blank), !!blank.querySelector("canvas")];
    blank.remove();
    return result;
  }), [false,false]);
  await page.click("#sweep");
  await until(() => document.querySelector("canvas"));
  await page.evaluate(() => document.querySelector("canvas").getContext("webgl2").getExtension("WEBGL_lose_context").loseContext());
  await clean();
  assert.ok(await page.evaluate(() => !effect.sweep()));
  console.log("Passed desktop shaders, gutters, five presets, Follow, sleep, live film, pulls, interruption, keyboard, reduced motion and context loss");

  for (const width of [320, 390, 768]) {
    await visit(width, 860, true);
    await capture("touch-" + width);
    await page.tap("[data-fabric-row] button");
    assert.ok(await page.evaluate(() => dialog.open && !document.querySelector("canvas")));
    await page.tap("#close");
    await until(() => !dialog.open);
    assert.equal((await counts())[0], 0);
    await page.tap("#sweep");
    await until(() => stats.draws > 0);
    // A phone opens directly. Interrupt an explicit sweep and require immediate cleanup.
    await page.tap("[data-fabric-row] button");
    assert.ok(await page.evaluate(() => dialog.open && !document.querySelector("canvas,[data-draped]")));
    await page.tap("#close");
    await until(() => !dialog.open);
    await page.evaluate(() => { effect.sweep(); effect.destroy(); });
    await clean();
  }
  await page.evaluateOnNewDocument(() => {
    const get = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function (type, ...args) {
      return type === "webgl2" ? null : get.call(this, type, ...args);
    };
  });
  await visit(1024, 740);
  assert.ok(await page.evaluate(() => !effect.sweep()));
  await page.click("[data-fabric-row] button");
  assert.ok(await page.evaluate(() => dialog.open && !document.querySelector("canvas")));
  await page.keyboard.press("Escape");
  await clean();
  assert.deepEqual(errors, []);
  console.log("Passed touch widths 320, 390, 768, manual Sweep, disposal and unavailable WebGL");
}

(async () => {
  const browser = await puppeteer.launch({headless:true, args:["--enable-unsafe-swiftshader"]});
  try { await verify(browser); } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
