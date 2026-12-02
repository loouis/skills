"""Verify a completed --movie job and encode with FFmpeg + ffprobe."""

from pathlib import Path
import argparse
import hashlib
import json
import math
import subprocess as sp
import tempfile
from fractions import Fraction


def sha(path):
    with path.open("rb") as f:
        h = hashlib.sha256()
        for chunk in iter(lambda: f.read(2**20), b""):
            h.update(chunk)
    return h.hexdigest()


def encode(folder, playback, count=None):
    m = json.loads((folder / "manifest.json").read_text())
    frames, clock = m["frames"], m["fps"]
    if not clock or not frames:
        raise ValueError("Only continuous --movie jobs can be encoded")
    if count is not None:
        if not 1 <= count <= len(frames):
            raise ValueError("Requested frame count exceeds the job or is empty")
        frames = frames[:count]
    rate = clock if playback is None else playback
    if not 1 <= rate <= clock:
        raise ValueError("Playback rate must be between 1 and capture fps")
    suffix = f"-{count}frames" if count is not None else ""
    movie = folder / f"pour-{rate}fps{suffix}.mp4"
    record = movie.with_suffix(".json")
    if movie.exists() or record.exists():
        raise FileExistsError(movie)
    for i, row in enumerate(frames):
        path = folder / f"frame-{i:04d}.png"
        if row["file"] != path.name or sha(path) != row["sha256"]:
            raise ValueError(f"Frame {i} changed")
        expected = frames[0]["t"] + i / clock
        if not math.isclose(row["t"], expected, abs_tol=1e-8):
            raise ValueError(f"Discontinuous time at {i}")
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        candidate = Path(tmp) / "movie.mp4"
        sp.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-n",
                "-framerate",
                str(rate),
                "-start_number",
                "0",
                "-i",
                str(folder / "frame-%04d.png"),
                "-frames:v",
                str(len(frames)),
                "-vf",
                "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                "-colorspace",
                "bt709",
                "-color_primaries",
                "bt709",
                "-color_trc",
                "iec61966-2-1",
                "-c:v",
                "libx264",
                "-crf",
                "12",
                "-movflags",
                "+faststart",
                str(candidate),
            ],
            check=True,
        )
        raw = sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-count_frames",
                "-show_entries",
                "stream=nb_read_frames,avg_frame_rate,width,height,duration",
                "-of",
                "json",
                str(candidate),
            ]
        )
        report = json.loads(raw)["streams"][0]
        if (
            int(report["nb_read_frames"]) != len(frames)
            or Fraction(report["avg_frame_rate"]) != rate
            or (report["width"], report["height"]) != (m["width"], m["height"])
        ):
            raise ValueError("Decoded frame count, timing or size mismatch")
        report.update(
            sha256=sha(candidate),
            manifest=sha(folder / "manifest.json"),
            speed=rate / clock,
            first_time_s=frames[0]["t"],
        )
        # Publish only a completed movie. Refuse collisions even on repeat runs.
        import os

        os.link(candidate, movie)
        with record.open("x") as f:
            json.dump(report, f, indent=2)
    print(movie.name, report["duration"], "s at", rate / clock, "x")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("folder", type=Path)
    cli.add_argument("--playback", type=int)
    cli.add_argument("--frames", type=int, help="use this many frames from the start")
    a = cli.parse_args()
    encode(a.folder.resolve(), a.playback, a.frames)
