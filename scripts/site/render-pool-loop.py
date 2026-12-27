"""Render the linked Pool Sunlight preview with the demo's own Cycles materials."""
import argparse
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace

sys.dont_write_bytecode = True
skill = Path(__file__).resolve().parents[2] / 'skills/3d/fluids/water-pool-sunlight'
sys.path.insert(0, str(skill / 'scripts'))
count = 66


def configure(work, jobs):
    import make_light_map
    spec = json.loads((skill / 'assets/demo-pool.json').read_text())
    # Whole crests per 3.3 seconds. Keep the wave shapes, groups and seeds.
    cycles = {400: 1, 130: 2, 96: 2, 76: 3, 60: 4, 110: 2, 86: 3}
    spec['loop']['frames'] = count
    spec.update(bins=2048, photons=8192)
    for wave in spec['trains']:
        wave['cycles'] = cycles[wave['lam']]
    work.mkdir(parents=True, exist_ok=True)
    settings = work / 'settings.json'
    if settings.exists() and json.loads(settings.read_text()) != spec:
        raise ValueError('Use a new folder for different settings')
    settings.write_text(json.dumps(spec, indent=2))
    make_light_map.main([str(settings), str(work), '--frames', '1', str(count), '--jobs', str(jobs)])


def render(work, first, last, cpu):
    import render_demo as demo
    import bpy
    folder = work / 'frames'
    folder.mkdir(exist_ok=True)
    meta = work / 'demo-pool/loop.json'
    light = demo.ps.load_light(meta)
    if light['frames'] != count or not (1 <= first <= last <= count + 1):
        raise ValueError('Expected 66 frames plus optional wrap check at 67')
    cfg = json.loads((skill / 'assets/demo-scene.json').read_text())
    args = SimpleNamespace(metres=False, draft=False, frame=first, show='both', subject=False,
                           size=[512, 288], samples=128, seconds=0, gpu=not cpu)
    scene, device, _ = demo.build(args, cfg, light)
    scene.render.fps = 20
    scene.frame_end = count
    scene.cycles.use_animated_seed = False
    print('Rendering', first, last, device, flush=True)
    for frame in range(first, last + 1):
        step = (frame - 1) % count + 1
        for label in ('sharp', 'soft'):
            file = meta.parent / f'{label}-{step:04d}.png'
            if not file.exists():
                raise FileNotFoundError(file)
        target = folder / f'pool-{frame:04d}.png'
        if target.exists():
            continue
        scene.frame_set(frame)
        started = time.monotonic()
        temp = folder / f'writing-{frame:04d}.png'
        scene.render.filepath = str(temp)
        bpy.ops.render.render(write_still=True)
        temp.replace(target)
        print(f'Pool frame {frame:02d} in {time.monotonic()-started:.1f}s', flush=True)


def encode(work):
    """Smooth tiny colour fluctuations across the wrap, then index one palette."""
    import subprocess
    folder = work / 'frames'
    for frame in range(1, count + 2):
        f = folder / f'pool-{frame:04d}.png'
        if not f.is_file():
            raise FileNotFoundError(f)
    # Render frame 67 as a check only. The GIF contains exactly 1 through 66.
    # Centre the filter on a complete cycle with a copy on each side, so it
    # sees the same neighbours at the join as it would during playback.
    graph = (
        f'trim=end_frame={count},scale=384:216:flags=lanczos,format=gbrp,'
        f'loop=loop=2:size={count}:start=0,setpts=N/(20*TB),'
        'atadenoise=s=5:0a=.012:0b=.021:1a=.012:1b=.021:2a=.012:2b=.021,'
        f'trim=start_frame={count}:end_frame={count*2},setpts=PTS-STARTPTS,'
        'split[src][pal];[pal]palettegen=max_colors=128[p];'
        '[src][p]paletteuse=dither=none:diff_mode=rectangle'
    )
    target = work / 'water-pool-sunlight.gif'
    subprocess.run(['ffmpeg', '-v', 'error', '-n', '-framerate', '20', '-start_number', '1',
                    '-i', str(folder / 'pool-%04d.png'), '-filter_complex', graph,
                    '-frames:v', str(count), '-loop', '0', str(target)], check=True)
    print(f'{target.name} · {target.stat().st_size // 1024} KiB')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('--jobs', type=int, default=4)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--encode', action='store_true')
    mode.add_argument('--range', nargs=2, type=int, metavar=('FIRST', 'LAST'))
    parser.add_argument('--cpu', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
    work = args.work.resolve()
    if Path(__file__).resolve().parents[2] in work.parents or work == Path(__file__).resolve().parents[2]:
        raise ValueError('Choose a scratch folder outside the repository')
    if args.encode:
        encode(work)
    elif args.range:
        render(work, *args.range, args.cpu)
    else:
        configure(work, args.jobs)
