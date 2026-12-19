"""Create the optional four-second, soundless motion print. Needs Pillow and FFmpeg."""
from math import cos, sin, pi, tau
from pathlib import Path
from subprocess import Popen, PIPE
from PIL import Image, ImageDraw

size, fps, seconds = 640, 24, 4
out = Path(__file__).resolve().parents[1] / "demo" / "axis.mp4"
# The SVG still uses this same family of rotating ellipses at time zero.
def frame(t):
    ink = Image.new("RGB", (2 * size, 2 * size), "#ff4c21")
    draw = ImageDraw.Draw(ink)
    for i in range(15):
        f = i / 14
        a = (f - .5) * (1.7 + .65 * sin(tau * t)) + .22 * sin(tau * t)
        cx = 320 + 114 * (f - .5)
        cy = 320 + 278 * (f - .5)
        ry = 52 + 34 * cos((f - .5) * pi + tau * t)
        pts = []
        for j in range(161):
            x, y = 245 * cos(tau * j / 160), ry * sin(tau * j / 160)
            pts.append((round(2 * (cx + x * cos(a) - y * sin(a))), round(2 * (cy + x * sin(a) + y * cos(a)))))
        draw.polygon(pts, fill="#141310")
        draw.line(pts, width=8, fill="#ff4c21", joint="curve")
    return ink.resize((size, size), Image.Resampling.LANCZOS).tobytes()

if __name__ == "__main__":
    command = ["ffmpeg", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{size}x{size}", "-r", str(fps), "-i", "-", "-an", "-c:v", "libx264",
               "-pix_fmt", "yuv420p", "-crf", "21", "-movflags", "+faststart", "-n", str(out)]
    with Popen(command, stdin=PIPE) as ff:
        for i in range(fps * seconds):
            ff.stdin.write(frame(i / (fps * seconds)))
    raise SystemExit(ff.returncode)
