"""Exercise the local sampler with a generated variable-frame-rate video."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from PIL import Image

def check():
    helper = Path(__file__).with_name("frames.py")
    with tempfile.TemporaryDirectory() as tmp:
        clip = Path(tmp)/"clip.mp4"
        sheet = Path(tmp)/"sheet"
        subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi", "-i",
                        "testsrc2=size=160x90:rate=30:duration=3",
                        "-vf", "select='not(mod(n,2))+not(mod(n,5))'",
                        "-fps_mode", "vfr", "-c:v", "mpeg4", str(clip)], check=True)
        data = subprocess.check_output(["ffprobe", "-v", "error", "-show_frames",
                                        "-show_entries", "frame=best_effort_timestamp_time",
                                        "-of", "json", str(clip)])
        times = [float(f["best_effort_timestamp_time"]) for f in json.loads(data)["frames"]]
        expected = [t for t in times if 1.12 <= t < 2.35][::2]
        command = [sys.executable, str(helper), str(clip)]
        args = ["1.12", "2.35", str(sheet), "--every", "2"]
        subprocess.run(command + args, check=True)
        with (sheet/"frames.csv").open() as f:
            rows = list(csv.DictReader(f))
        assert expected and len(rows) == len(expected)
        assert len({round(b-a, 3) for a,b in zip(expected, expected[1:])}) > 1
        for row, t in zip(rows, expected):
            assert abs(float(row["clip_seconds"]) - t) < 1e-5
            with Image.open(sheet/row["image"]) as image:
                image.verify()
        with Image.open(sheet/"sheet-01.jpg") as image:
            image.verify()
        empty = Path(tmp)/"empty"
        for invalid in [args, ["10", "11", str(empty)]]:
            result = subprocess.run(command + invalid, capture_output=True)
            assert result.returncode == 2
        assert not empty.exists()
    print("Verified timestamps, image files, existing output and empty range.")

if __name__ == "__main__":
    check()
