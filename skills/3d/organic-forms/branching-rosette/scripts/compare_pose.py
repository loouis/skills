"""Make one registered whole-view and detail proof from three matched frames."""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


def region(spec):
    try:
        name, x, y, width, height = spec.rsplit(",", 4)
        x, y, width, height = map(int, (x, y, width, height))
        if not name.strip() or min(x, y) < 0 or min(width, height) < 1:
            raise ValueError
    except ValueError:
        raise argparse.ArgumentTypeError("Use label,x,y,width,height with a positive size")
    return name.strip(), (x, y, x + width, y + height)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("reference", "previous", "revised", "output"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--crop", type=region, action="append", default=[])
    parser.add_argument("--native", action="store_true", help="Show the selected crops at one output pixel per input pixel")
    args = parser.parse_args()
    if args.native and not args.crop:
        parser.error("--native needs at least one --crop")
    files = [args.reference, args.previous, args.revised]
    if args.output.resolve() in [f.resolve() for f in files]:
        parser.error("Choose an output distinct from each input")
    frames = []
    for file in files:
        with Image.open(file) as src:
            frames.append(ImageOps.exif_transpose(src).convert("RGB"))
    w, h = frames[0].size
    for frame in frames[1:]:
        if abs(frame.width * h - frame.height * w) > max(w, h):
            parser.error("Register the frames to the same crop and aspect ratio")
    rows = args.crop if args.native else [("Whole shot", (0, 0, w, h)), *args.crop]
    for label, (_, _, right, lower) in rows:
        if right > w or lower > h:
            parser.error(f"{label} extends outside the source frame")
    if args.native:
        tiles = []
        for _, box in rows:
            line = []
            for im in frames:
                sx, sy = im.width / w, im.height / h
                mapped = tuple(round(value * scale) for value, scale in zip(box, (sx, sy, sx, sy)))
                if mapped[0] >= mapped[2] or mapped[1] >= mapped[3]:
                    parser.error("A selected crop is smaller than one input pixel")
                line.append(im.crop(mapped))
            tiles.append(line)
        # Ensure short labels still fit beside a tiny native crop.
        widths = [max(160, max(line[i].width for line in tiles)) for i in range(3)]
        heights = [max(im.height for im in line) for line in tiles]
        board = Image.new("RGB", (sum(widths) + 8, sum(heights) + 28 * len(rows)), "#152629")
        draw = ImageDraw.Draw(board)
        y = 0
        for (label, _), line, height in zip(rows, tiles, heights):
            x = 0
            for title, tile, width in zip(("Reference", "Previous", "Revised"), line, widths):
                draw.text((x + 4, y + 7), f"{title} / {label}", fill="#f1ede2")
                board.paste(tile, (x, y + 28))
                x += width + 4
            y += 28 + height
        board.save(args.output)
        return
    frames = [im.resize((w, h), Image.Resampling.LANCZOS) for im in frames]
    tile, gap, heading = 384, 4, 28
    heights = [max(1, round(tile * (b - t) / (r - l))) for _, (l, t, r, b) in rows]
    board = Image.new("RGB", (3 * tile + 2 * gap, sum(heights) + len(rows) * heading), "#152629")
    draw = ImageDraw.Draw(board)
    font = ImageFont.load_default()
    y = 0
    for (label, box), height in zip(rows, heights):
        for col, (title, im) in enumerate(zip(("Reference", "Previous", "Revised"), frames)):
            x = col * (tile + gap)
            draw.text((x + 8, y + 7), f"{title}  /  {label}", font=font, fill="#f1ede2")
            board.paste(im.crop(box).resize((tile, height), Image.Resampling.BICUBIC), (x, y + heading))
        y += heading + height
    board.save(args.output)


if __name__ == "__main__":
    main()
