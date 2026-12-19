# Gallery handoff and video

Use [demo/demo.js](../demo/demo.js) as the minimal integration and [assets/fabric-hover.js](../assets/fabric-hover.js) as the source of truth for the shader and lifecycle.

## Give the transition real endpoints

Each `data-fabric-tile="cover"` needs a matching `data-fabric-frame="cover"` in the destination. Keys are unique within a row and within the gallery. Keep these keys independent of array indices. Reorder the destination freely. Each frame wraps only media and reserves its final size before decoding. Use the same aspect ratio and crop at both ends when a seamless handoff matters. The shader interpolates whole rectangles and UVs. It cannot infer a new art-directed crop.

Keep the grid mounted at the recorded scroll position. Make the gallery a viewport-level layer. A native `dialog` works well because it owns focus and keeps the page underneath inert. Give it an accessible name and a visible close button. Avoid a transformed, filtered or contained ancestor around the fixed canvas. Reserve the scrollbar gutter on desktop if scroll locking would otherwise shift the grid.

```html
<dialog id="viewer" aria-label="Project">
  <div class="sheet">
    <button type="button" autofocus>Close</button>
    <div data-fabric-frame="cover">
      <img src="/media/cover.jpg" width="900" height="1100" alt="Orbit cover">
    </div>
  </div>
</dialog>
```

The following functions assume the `cloth` controller from [SKILL.md](../SKILL.md). Pass `openPrint` the inner tile from the activated button. For a real link retain normal behaviour for modified clicks and direct visits. An overlay should only intercept an ordinary activation once the destination is ready.

```js
const viewer = document.querySelector("#viewer");
let source, closing = false;

function openPrint(tile) {
  source = tile;
  viewer.showModal();
  cloth.pull(tile, viewer);
}

async function closePrint() {
  if (closing || !viewer.open) return;
  closing = true;
  const back = cloth.pull(source, viewer, true);
  if (back) {
    viewer.dataset.back = "";
    await back.finished;
  }
  viewer.scrollTop = 0;
  viewer.close();
  delete viewer.dataset.back;
  closing = false;
}
viewer.querySelector("button").onclick = closePrint;
viewer.oncancel = event => { event.preventDefault(); closePrint(); };
```

```css
#viewer { position:fixed; inset:0; width:100%; height:100%; max-width:none;
          max-height:none; margin:0; padding:0; border:0; overflow:auto }
#viewer img { display:block; width:100%; height:auto }
#viewer::backdrop, #viewer[data-back] { background:transparent }
#viewer[data-back] .sheet { visibility:hidden }
```

Style the open gallery with an **opaque** background. Put the canvas directly in the dialog as a sibling of `.sheet`. Surrounding page titles, counters and rules must stay behind the transferring print. On return, measure before hiding the gallery sheet. Keep the dialog itself visible until `finished`, including when the user interrupts. The grid becomes visible beneath the returning canvas. Hide only the matching destinations during transfer. Inspect a screenshot mid-return for a rule or link accidentally composited across a moving image.

Reset a reused dialog's scroll **after** its return has finished and **before** closing it. If you reset a scrolled dialog just after opening, the queued scroll event can cancel the new pull on its first frame. Check this by scrolling several frames down, closing and immediately reopening. When a queued event arrives after the next measurement, ignore it only if that scroller has not moved from its measured offset. Real scrolling, wheel input and key presses still end the transfer. A pending page scroll from keyboard focus can also interrupt a transfer. Use `focus({preventScroll:true})` for deliberate focus restoration when appropriate, and let a Tab interruption advance focus normally.

## Preserve the cloth

1. Reuse the current hover's mesh, pose and textures when present. A direct click or keyboard open starts with a flat, freshly measured sheet. For return, snapshot the visible gallery media **before** resetting any player, scrolling the gallery to zero or removing its content. Use the current viewport rect, even if the gallery is halfway down.
2. Map each origin to its real destination. Drop zero-size or wholly invisible pairs. Freeze one texture per travelling print. Reparent the same canvas, reset its viewport and size to the window, and leave the original cloth coordinates intact. Render pieces in reverse source order. Use 780 ms entering and 670 ms returning.
3. Start the selected print first. At index distance `d` let `delay=.03 min(3,abs(d))`. For normalized elapsed time `t`, define `P(t,d)=clamp((t−delay)/(1−delay),0,1)`. Enter with `P(t,d)`. Return with `.85 × (1−P(t/.87,d))`. Every piece is flat before the fade, including the last delayed hem.
4. Let `dir` point between centres. Use `(1,0)` for a subpixel journey. Compute `span=max(1,dot(abs(dir),sourceSize))` and `behind=.5−dot((uv−.5)×sourceSize,dir)/span`. At local time `p` the interpolation is `smoothstep(0,.64,p−behind × min(.135,.18 × span/max(distance,1)))`. Interpolate each already bent and rotated source vertex toward `targetOrigin + uv × targetSize`. The edge nearest the destination goes first. The bounded delay prevents extreme stretches toward distant frames.
5. Curve the crest across the grain. Let `side=dot(uv−.5,perpendicular(dir))`, `phase=9 behind−10p+2.4 side²`. Amplitude is 7.5% of the interpolated short side, eased in over 0–.24 and out over .32–.85 with smoothstep. Use `rise=amp × (sin(phase)+.18 sin(2 phase+.7))`. Add `rise × (.45(uv−.5)+(.11,−.45))` to the interpolated position. Use the spatial derivative of that same curve for shading, fading the previous slope. The exact vector expression is in `pullShader`.
6. Start decoding visible destination images at 20% travel. At 87%, expose the live destination and stop drawing. A single canvas opacity animation finishes the last 13%, about 101 ms in and 87 ms out. `decode()` is best effort here. On slow networks reserve a real, loaded poster or wait for the lead image before launching the pull. Avoid a white gap at the end of a perfect transition.
7. End immediately on scroll, wheel, resize, touch movement, another press, keydown, tab hide, context loss or unmount. The handle's `stop()` is idempotent. Cleanup removes the overlay, restores covered elements, stops callbacks and resolves `finished`. If the controller returns `null`, the host should already have a usable ordinary gallery.

## Keep video continuous

- Reserve a real `img` poster below the muted, looping, inline film. Size both to the media box. The shader uploads live video frames directly, so match the movie's aspect ratio to the wrapper. Bake a crop into the film or adapt the UVs if the host uses `object-fit:cover` on a mismatched source. Image rasterization supports fill, cover, contain, none, scale-down, padding and simple two-value percentage or pixel object positions. Recheck other CSS such as borders, gradients, filters and compound object positions.
- Use `preload="none"` and assign a URL on intent. Reveal on `playing`. Keep the last frame visible on pause and retain a poster on error. A looping video may briefly lose current data while seeking. Hold the uploaded frame through that gap to avoid flashing the poster. Never seek to zero, call `load()` or change `src` on close. Set `crossorigin="anonymous"` before assigning a remote URL and supply the appropriate origin response headers. A playable video can still be unavailable to WebGL. Use HTTP for local testing.
- Prefer a single player when both views share the same film. In the demo the mesh captures first, then `moveBefore` transfers the actual player. The fallback appends the same node and resumes only if playback was requested. That preserves a paused user's choice too. Keep the player in one document. In a framework use a stable host or portal and respect the framework's ownership of children.
- When two players are unavoidable, keep the outgoing clip intact until capture. The renderer can synchronize a muted, metadata-ready destination by `from.currentTime % to.duration`. For delayed metadata, restore the saved time once ready in host code. Match the timeline. Ensure the destination has drawn its sought frame before showing it. Do not create a player in the canvas.
- For many autoplay rows, let the host own visibility. Start with a 320 px preparation margin, play at roughly two thirds visible and pause below 22%. For tall tiles also consider visible height divided by viewport height. Pause irrelevant rows, hidden tabs and covered pages. Respect reduced motion, data saving, user pause and rejected `play()` promises. These are optional host policies. The demo plays only on request.
- Use one pending `requestVideoFrameCallback` per playing texture. During draws skip the upload until that callback clears its pending flag. Cancel it on sleep, transfer or disposal. The `currentTime` fallback may over-upload. Stop video work on the GPU when the DOM takes over even if the video itself continues.

## Routers and interruptions

For a component grid keep the controller on a stable parent. Call pull in a layout effect once the target exists and has dimensions. A framework that replays mount effects can issue an open and cleanup in the same tick. Retain a pending handle per destination in a WeakMap, reclaim it on synchronous remount and stop unreclaimed handles in a microtask. Keep real navigation and cleanup independent of animation success.

A hard page change, missing origin, disabled motion, no hover input, width under 768 px, unavailable WebGL 2 or no valid pair should all leave normal navigation usable. In a route that unmounts the grid immediately, use the direct path. Avoid also running a second shared-element transition or a CSS transform on the same media.

### A React host

Load the two runtime assets before this component mounts. Put `ref={grid}` on the stable parent of all the project rows. Keep the instance alive while the overlay is open. Attach in an effect on the client so server rendering produces ordinary links and images.

```jsx
const grid = useRef(null);
const controller = useRef(null);
useEffect(() => {
  const instance = window.FabricHover?.attach(grid.current);
  controller.current = instance;
  return () => {
    instance?.destroy();
    controller.current = null;
  };
}, []);
```

For a material change, call `controller.current?.configure({fabric, follow})`. On a tab change that rearranges the existing elements call `controller.current?.invalidate()` after layout. A click can retain the origin in a ref, then set the selected project in state. Call `controller.current?.pull(origin.current, viewer.current)` after the dialog has opened and its final rectangles are measurable. Keep router Back, the close control and Escape on one return path. Never put a per-frame height array, cursor coordinates or callback counter in React state.
