# Local video

Use a local file supplied for analysis. Run the helper from the skill directory with Python 3, Pillow and a recent FFmpeg with the scale filter's reset_sar option. Choose new output directories in the workspace scratch area. Use the original player if the tools or format are unavailable.

```sh
python3 scripts/frames.py "/path/to/rider.mov" 29 34 "/path/to/work/overview" --every 5
python3 scripts/frames.py "/path/to/rider.mov" 32.3 32.8 "/path/to/work/crossing" --every 1
```

The source must be a local MP4, MOV, MKV, WebM or AVI. Times are decimal playback seconds from the start of the clip, end exclusive. The helper labels decoded frames with presentation times, respecting variable frame intervals and normal display rotation. Compare one event against the original player if its timeline has an edit list, offset or retiming. The 20-second and 160-image limits keep each batch manageable.

Open the overview sheets, then the individual frames around cuts, catches, reversals and contacts. If a limb is small, inspect the original resolution before drawing a conclusion. A missing transient in a sparse sheet tells you to step more closely. Repeated frames from an edited video are not independent evidence. Keep scratch frames local and out of deliverables unless specifically appropriate.

After editing the helper, run `python3 scripts/test_frames.py` from the skill directory. It generates a temporary variable-frame-rate clip and checks the output against FFprobe.
