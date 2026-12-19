const grid = document.querySelector("#grid");
const row = grid.querySelector("[data-fabric-row]");
const dialog = document.querySelector("dialog");
const gallery = document.querySelector("#gallery");
const follow = document.querySelector("#follow");
const sweep = document.querySelector("#sweep");
const film = document.querySelector("#film");
const reading = document.querySelector("#reading");
const options = [...document.querySelectorAll("[data-kind]")];
const reduce = matchMedia("(prefers-reduced-motion: reduce)");
const touch = matchMedia("(any-hover: none)");
const guide = document.querySelector("#guide");
const intro = guide.textContent;
let origin, playing = false, closing = false;

function media(print, destination = false) {
  const tile = document.createElement(destination ? "div" : "span");
  tile.setAttribute(destination ? "data-fabric-frame" : "data-fabric-tile", print.key);
  const image = new Image();
  image.src = print.src;
  image.alt = print.alt;
  tile.append(image);
  if (print.key === "axis" && !destination) {
    const video = document.createElement("video");
    video.muted = video.loop = video.playsInline = true;
    video.preload = "none";
    video.setAttribute("aria-hidden", "true");
    video.addEventListener("playing", () => { video.dataset.live = ""; });
    video.addEventListener("error", () => { delete video.dataset.live; });
    tile.append(video);
  }
  return tile;
}

for (const print of prints) {
  const button = document.createElement("button");
  button.setAttribute("aria-haspopup", "dialog");
  button.setAttribute("aria-label", "Open " + print.title);
  const tile = media(print);
  const cap = document.createElement("span");
  cap.className = "caption";
  cap.innerHTML = print.title + '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M2 14 14 2M2 2h12v12"/></svg>';
  button.append(tile, cap);
  button.addEventListener("click", () => openGallery(print, tile));
  row.append(button);
}
const effect = FabricHover.attach(grid, {
  onSample({hz, ms}) { reading.textContent = Math.round(hz) + " callbacks/s · " + ms.toFixed(1) + " ms"; }
});

function preferences() {
  const disabled = reduce.matches || !window.WebGL2RenderingContext;
  guide.textContent = disabled
    ? "Motion is off. Open any print to browse the gallery."
    : touch.matches ? "Tap Sweep to move the fabric. Tap any print to open the gallery." : intro;
  for (const el of [...options, follow, sweep]) el.disabled = disabled;
  reading.textContent = disabled ? "Static" : "Ready";
}
preferences();
reduce.addEventListener("change", preferences);
touch.addEventListener("change", preferences);
function run() {
  if (!effect.sweep(row)) reading.textContent = "Motion unavailable";
}
sweep.onclick = run;
for (const button of options) button.onclick = () => {
  for (const b of options) b.setAttribute("aria-pressed", String(b === button));
  effect.configure({ fabric:button.dataset.kind });
  run();
};
follow.onclick = () => {
  const enabled = follow.getAttribute("aria-checked") === "false";
  follow.setAttribute("aria-checked", String(enabled));
  effect.configure({ follow:enabled });
  run();
};

const preview = grid.querySelector("video");
const home = preview.parentElement;
function play() {
  if (!preview.src) preview.src = "axis.mp4";
  preview.play().catch(error => {
    if (error.name !== "AbortError") {
      playing = false;
      film.setAttribute("aria-pressed", "false");
      film.textContent = "Retry film";
    }
  });
}
film.onclick = () => {
  playing = !playing;
  film.setAttribute("aria-pressed", String(playing));
  film.textContent = playing ? "Pause film" : "Play film";
  if (playing) play();
  else preview.pause();
};
document.addEventListener("visibilitychange", () => {
  if (document.hidden) preview.pause();
  else if (playing) play();
});

// Hand off the same player after the mesh captures its current frame.
function movePlayer(parent) {
  if (parent.moveBefore) parent.moveBefore(preview, null);
  else parent.append(preview);
  if (playing && !document.hidden && preview.paused) play();
}

function openGallery(print, tile) {
  origin = tile;
  const i = prints.indexOf(print);
  const order = prints.slice(i).concat(prints.slice(0, i));
  document.querySelector("#title").textContent = print.title;
  document.querySelector("#kind").textContent = print.kind;
  gallery.replaceChildren(...order.map(p => media(p, true)));
  dialog.showModal();
  effect.pull(origin, dialog);
  movePlayer(gallery.querySelector('[data-fabric-frame="axis"]'));
}
async function closeGallery() {
  if (closing || !dialog.open) return;
  closing = true;
  const reverse = effect.pull(origin, dialog, true);
  movePlayer(home);
  if (reverse) {
    dialog.dataset.back = "";
    await reverse.finished;
  }
  // Reset after the snapshot so a queued scroll cannot cancel the next opening.
  dialog.scrollTop = 0;
  dialog.close();
  delete dialog.dataset.back;
  gallery.replaceChildren();
  closing = false;
}
document.querySelector("#close").onclick = closeGallery;
dialog.addEventListener("cancel", event => { event.preventDefault(); closeGallery(); });
window.__demoPose = async () => {
  await Promise.all([...grid.querySelectorAll("img")].map(image => image.decode()));
  run();
  await new Promise(resolve => setTimeout(resolve, 680));
};
