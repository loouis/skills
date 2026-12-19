# Fabric performance

The largest gains came from doing less work and handing the image back to the browser. Keep a fixed simulation step, draw on demand, reuse stills, upload only new video frames and let the browser play the idle film. Measure the complete page with its controls. A blurred layer over animation can cost more than the fold itself.

## What the numbers mean

| Quantity | Measure | Interpretation |
| --- | --- | --- |
| Simulation | 120 fixed steps per simulated second | The wave travels at a consistent rate across display refresh rates. |
| Callback | Consecutive requestAnimationFrame timestamps | The browser offered another update. A frame can still miss presentation. |
| First submission | Pointer event or click to first drawElements call | CPU preparation and command submission. GPU completion comes later. |
| Presentation | Trace events plus the Frames track | The browser's estimate of what made it to screen. Inspect dropped and partially presented frames too. |
| Idle | Draw and texture upload counts after settling | Both should stop increasing. Native video playback can continue. |

A 60 Hz display has about 16.67 ms per refresh, 90 Hz has 11.11 ms, 120 Hz has 8.33 ms and 144 Hz has 6.94 ms. This time is shared with input, the host app, decoding, rasterization and composition. On a 60 Hz screen the solver usually advances twice per draw. A 120 Hz solver does not guarantee 120 displayed frames per second.

## Reproduce the operating budgets

- **One active row.** Wait until about one second after attach and at least 200 ms after scroll or resize before preparing the row with the largest visible vertical span. Skip while moving, hidden, inert, reduced or without hover. Pre-size the canvas and upload loaded visible stills, including the poster under a film that has no current frame. Keep the movie itself on demand. This avoids a first-input allocation spike. Release the previous row's textures on a row switch.
- **One input draw.** Submit the pickup immediately. The optional half-second meter excludes that draw. Track input latency separately. Read layout on pickup and transfer, never for every triangle or every ordinary hover tick.
- **One geometry buffer.** Keep indices static and upload the small depth array once per draw. Reuse its storage. Bind a different artwork texture per visible card. Batch uploads before draw calls. Avoid any readback, blocking GPU query or console logging in the frame loop.
- **Sharp stills.** Rasterize each loaded image once at its displayed size times the sheet scale. Match its background, crop and position. Cache by element, current source, dimensions and scale. Invalidate when the art direction changes without a size change. Keep captions, links, focus rings and separators outside the bitmap.
- **Hover scale.** For CSS sheet width `w` and height `h`, use `min(devicePixelRatio, 2, 4096/max(w,h), sqrt(3500000/(w h)), MAX_TEXTURE_SIZE/max(w,h))`. Round each backing dimension and keep it at least one pixel. The cap is approximate after rounding. A 1464 × 545 row can keep full 2× density. A 2538 × 1157 row is about 1.09×. An RGBA8 colour surface alone at 3.5 MP is about 14 MB before antialiasing, auxiliary buffers and artwork textures.
- **Films.** Use a properly sized preview encode. Skip repeats via decoded-frame callbacks. For a quick tick shorter than 12.5 ms, defer a third or later simultaneous *refresh* by at most one draw. Always serve an already deferred update on the next draw. Initial uploads are exempt. The objective is to spread bursts, so a frame with waiting films may still exceed two uploads. Above 1.5 source texels per screen pixel on either axis, average four level-zero samples at ±¼ of the derivative footprint. Avoid rebuilding mipmaps every video frame.
- **Gallery scale.** Use `min(devicePixelRatio,2,3500/max(w,h),sqrt(1000000/(w h)))` on the viewport. This is a short transfer. Return to the real full-resolution media at handoff. Reuse a moving row's last uploads on entry. Cull a piece conservatively only after its last hem clears the viewport. Let the final opacity fade run without more draws.
- **Sleep.** Stop injecting force after 100 ms of stillness. After 288 ms, or 660 ms with Follow, require every absolute height ≤ .25 AND every absolute velocity ≤ .025. Flat alone can be a zero crossing. Stop unconditionally after 1,250 ms idle. Remove the mesh or hide it and give the live wrapper the last CSS pose for Follow. Clear that pose on exit. Invalidate on resize or host layout changes. Dispose on unmount.

## What was observed in the original study

These are short historical Chrome checks from the host portfolio. They used an earlier **one-megapixel** hover limit, Original, Follow off and a 1.8 s Sweep at 2538 × 1157 CSS px with 2× display scale. A and B were two different mixed-media rows. The external display fit the window. The built-in display clipped the wide viewport. Each cell compares the earlier renderer to a revision with less upload and startup work. Workload varied, particularly during the busy repeat.

| Display and condition | Row | Estimated presentations/s | 95th percentile interval |
| --- | --- | ---: | ---: |
| External 60 Hz | A | Interrupted → 60.0 | Unknown → 16.7 ms |
| External 60 Hz | B | 58.9 → 60.0 | 16.7 → 16.7 ms |
| Built-in 120 Hz, separate runs | A | 96.7 → 118.3 | 16.7 → 8.3 ms |
| Built-in 120 Hz, separate runs | B | 94.8 → 120.0 | 16.8 → 8.3 ms |
| Built-in 120 Hz, busy repeat | A | 88.8 → 55.9 | 16.7 → 58.8 ms |
| Built-in 120 Hz, busy repeat | B | 106.1 → 32.5 | 16.7 → 91.3 ms |

The revised renderer ran first on the busy repeat. Chrome spent over 1.3 seconds per sweep processing WebGL commands. First draw submission improved from about 45 ms to 2.3 and 3.8 ms for A and B, even as presentation deteriorated. Removing lighting and antialiasing still left stalls. An embedded browser at 1280 × 720 recorded only about 30 callbacks/s on both rows.

**The revealing comparison** was the toolbar on row B. A solid toolbar yielded about 116 estimated presentations/s and a backdrop blur yielded 79. Both callback meters read 120. Try removing backdrop filters, large composited overlays and duplicate video layers before making the print blurry to save time.

A separate opening check measured about 120 callbacks/s after a sweep. The first transfer draw was submitted 67–79 ms after click. It reused the active textures with no new uploads. Direct and keyboard openings averaged 115–119 and 112–113 callbacks/s. The longest pre-draw interval was around 34 ms. An initial first-visit handoff had a 75 ms gap. After preparing visible destination images during travel, the repeated check saw no interval above 25 ms at that handoff.

The current hover budget was raised to **3.5 MP** to protect text. The transfer still uses 1 MP. Retest on the receiving device. The table is evidence of the tradeoffs in an earlier host and cannot establish a sustained rate for this package.

## Measure this package

Run [the browser check](../demo/PROMPT.md) first. From the skill folder, keep the local HTTP server running and execute `node scripts/measure.cjs`. This optional [measurement script](../scripts/measure.cjs) needs Puppeteer, Chrome with WebGL 2 and H.264 support, and a served copy of this demo. An optional argument points it at another deployment of the same demo. It only instruments that page and prints one JSON record per 1.8 s pass. No raw trace is saved.

Pass 0 measures first use on a fresh page after image decode. It can include context creation, shader compilation, rasterization and uploads. Passes 1–5 reuse the controller after settling. The movie uses a second page with the player running. That page may benefit from browser caches. Compare the runs within each sequence before comparing media types.

| Field | How to read it |
| --- | --- |
| `buffer` | Actual canvas width and height in backing pixels. Record viewport and DPR separately. |
| `firstSubmitMs` | From starting the stroke to returning from its first draw call. The remainder of the row can take longer. |
| `draws`, `stills`, `films` | Indexed draws, canvas image uploads and video uploads during the stroke. Four cards take four draws per rendered frame. |
| `callbackHz` | Rate across observed animation callbacks, excluding the synchronous pickup. |
| `presentation` | Number of trace intervals, estimated rate, median, p95 and worst interval in milliseconds. Null means no usable matching events. |

The test uses headless Chrome at 1440 × 900 and 2×. It times one page in a separate browser. Its compositor can run at a different cadence from a physical panel. A late first submission can coexist with smooth intervals after startup. Save both figures. Re-run on the user's hardware and inspect presentation under a real workload before drawing conclusions.

### Example run with the packaged renderer

Headless Chrome 159 on Apple silicon, 1440 × 900 CSS px at 2×, 2707 × 962 drawing buffer, Original, Follow off. These are one first use and five warm sweeps per case. The interval column gives the median of five per-sweep 95th percentiles.

| Media | First submission on first use | Median warm submission | Warm presentation estimates, min–max | Median p95 | Worst warm gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| Four prints | 133.6 ms | 0.2 ms | 59.99–60.04/s | 17.37 ms | 17.79 ms |
| Three prints and one film | 12.9 ms | 0.3 ms | 58.35–60.11/s | 17.63 ms | 59.10 ms |

Across these ten warm sweeps the renderer made zero still uploads. Each film pass uploaded 44–45 frames of the 24 fps movie, even though there were about 108 display callbacks. The first still sweep reported about 60/s after startup despite a 133.6 ms initial wait. That is why first submission has a separate column.

Earlier local iterations varied widely. One first still submission took 322.7 ms. In another trace the slowest warm film sweep estimated 51.83/s and had a 170.65 ms gap. The traces alone do not identify the cause. They prompted a check of first-use work and a regression that simulates missing current video data during looping. The renderer now holds the previous texture during that interruption. Neither a good warm run nor a short bad one predicts a sustained device rate.

## Repeatable comparison

1. Record the browser, device, GPU, selected monitor and refresh setting, viewport, DPR, power state, media sizes, visible clips and other workload. Keep the window fully on the same display. Warm the machine consistently. Alternate the order of variants and repeat at least five times. Report slow runs as well as typical ones.
2. Test the cold page and first interaction separately. Then wait for media and preparation. Run the same 1.8 s Sweep with a still row, a mixed row and live video. Use the same cursor endpoint. Repeat with the pointer crossing gutters, reversing quickly, stopping, leaving and re-entering. Check sustained behaviour by repeating for at least 30 seconds on target hardware.
3. Record a Performance trace. Review long tasks, paint, compositor and GPU tracks, Frames, decoded video and texture upload bursts. For comparison with the table, filter `AnimationFrame::Presentation` to the relevant page and sweep if present, sort timestamps, group events less than 4 ms apart and compute `(count − 1) / elapsedSeconds`. Report median, p95 and worst consecutive interval. Use enough intervals and name this approximation. If events are missing, report that limitation.
4. For an opening measure input to first draw, draw to handoff and handoff to real image. Test a warm click, cold keyboard activation, close while the film is moving, scrolling and immediate repeated interruption. Confirm that no texture is re-uploaded just to move an already moving print.
5. Park the pointer and sample draw/upload counts twice after 1.3 s. Repeat with Follow and film active. Check that native video time can advance without WebGL draws. Repeatedly mount, scroll, unmount and inspect detached nodes and context count. Do not ship the test instrumentation.
6. Run the browser checks over HTTP and inspect the pictures. Also test real Safari, Firefox, Chromium, a narrow touch device and a high-density display when available. Emulation checks sizing and event logic. A software GPU or an emulated viewport cannot prove physical panel cadence or battery cost.

## Diagnose before reducing fidelity

| Symptom | First check |
| --- | --- |
| Meter looks fast, cursor feels sticky | Presentation intervals, blurred controls, duplicate layers, simultaneous video uploads and competing work. |
| Crisp at rest, fuzzy in motion | Compare actual drawing-buffer pixels to CSS pixels. Inspect the source candidate, crop, DPR cap and shrink filter. Keep the dense hover separate from the cheap transfer. |
| Border, jump or broken gutter | Compare the media rectangle and raster crop to the DOM at zero deformation. Verify padding, aspect ratio, transforms and edge pins. Inspect the source itself for baked-in lines. |
| First hover hitches | Check shader linking, decode and first upload time separately. Prepare only one visible row. |
| Blank tile | Verify image decode, video readiness, CORS and texture limits. Leave a failed element visible. Check that its opacity returns on cleanup. |
| GPU stays busy after stop | Count active loops and pending frame callbacks. Check both velocity and height, then check that another component has not attached an additional controller. |

## Port checks

The extracted solver matched the original depth arrays at 4,800 sampled updates across all five presets at 60, 90, 120 and 144 Hz inputs, including a 50 ms interval. The timing and exit functions matched at 13,013 progress and distance combinations. In a separate local Chrome comparison, two opaque stills with cover and contain crops matched pixel for pixel at 100 sampled hover frames, ten for each preset and Follow combination. These were controlled comparisons on one renderer. New media, alpha edges, browsers, device limits and the host's transition lifecycle still need review.
