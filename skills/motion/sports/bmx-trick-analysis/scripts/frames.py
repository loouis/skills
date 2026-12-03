"""Sample a local trick excerpt at the video's own timestamps. Requires FFmpeg and Pillow."""
from pathlib import Path
import argparse, csv, math, re, shutil, subprocess, tempfile
from PIL import Image, ImageDraw

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("clip", type=Path)
    p.add_argument("start", type=float)
    p.add_argument("end", type=float)
    p.add_argument("output", type=Path)
    p.add_argument("--every", type=int, default=4, help="keep every Nth source frame")
    args = p.parse_args()
    if not args.clip.is_file() or args.output.exists():
        p.error("need a local video and a new output directory")
    if not (0 <= args.start < args.end <= args.start + 20 and math.isfinite(args.end) and args.every > 0):
        p.error("choose up to 20 seconds and a positive frame stride")
    if not shutil.which("ffmpeg"):
        p.error("ffmpeg is missing")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as tmp:
        dest = Path(tmp)/"frames"
        dest.mkdir()
        # Preserve presentation times through seeking and selection. No CFR conversion.
        vf = (f"trim=start={args.start}:end={args.end},select='not(mod(n,{args.every}))',"
              "scale='min(iw*sar,1280)':'min(ih,1280)':force_original_aspect_ratio=decrease:reset_sar=1,"
              "showinfo=checksum=0")
        cmd = ["ffmpeg","-nostdin","-hide_banner","-nostats","-copyts","-start_at_zero",
               "-protocol_whitelist","file","-format_whitelist","mov,matroska,webm,avi",
               "-ss",str(args.start),"-i",str(args.clip.resolve()),"-map","0:V:0",
               "-an","-vf",vf,"-fps_mode","passthrough","-frames:v","161","-q:v","2",str(dest/"%04d.jpg")]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=100)
        if r.returncode:
            p.error("FFmpeg error. Check the container, codec and version.\n"+r.stderr[-600:])
        times=[float(t) for t in re.findall(r"\bn:\s*\d+\s+pts:\s*-?\d+\s+pts_time:([-+\d.eE]+)",r.stderr)]
        files=sorted(dest.glob("*.jpg"))
        if len(files)>160:
            p.error("too many frames, shorten the excerpt or increase --every")
        if (not files or len(files)!=len(times) or any(t<args.start-.0001 or t>=args.end+.0001 for t in times)
                or any(a>=b for a,b in zip(times,times[1:]))):
            p.error("could not verify frame timestamps, check the range and clip timeline")
        with (dest/"frames.csv").open("w",newline="") as f:
            w=csv.writer(f)
            w.writerow(["image","clip_seconds"])
            w.writerows((file.name, f"{t:.6f}") for file,t in zip(files,times))
        for i in range(0,len(files),12):
            batch=files[i:i+12]
            cols=min(3,len(batch))
            page=Image.new("RGB",(cols*400, math.ceil(len(batch)/cols)*264),"#15263b")
            draw=ImageDraw.Draw(page)
            for j,file in enumerate(batch):
                x,y=(j%cols)*400,(j//cols)*264
                with Image.open(file) as im:
                    im.thumbnail((394,231))
                    page.paste(im,(x+(400-im.width)//2,y+(232-im.height)//2))
                draw.text((x+12,y+240),f"{file.stem}    {times[i+j]:.3f} s",fill="#ffffff")
            page.save(dest/f"sheet-{i//12+1:02d}.jpg",quality=91)
        dest.rename(args.output)
        print(f"{len(files)} frames from {times[0]:.3f} to {times[-1]:.3f} s")

if __name__=="__main__":
    main()
