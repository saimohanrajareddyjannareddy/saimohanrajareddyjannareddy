"""blender -b blend/step00_hook.blend -P scripts/render.py -- --preview        three stills at 50%
   blender -b blend/step00_hook.blend -P scripts/render.py -- --full           whole step, PNGs + MP4"""
import sys, os, subprocess; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, argparse, common
a = argparse.ArgumentParser(); a.add_argument('blend', nargs='?'); a.add_argument('--preview', action='store_true'); a.add_argument('--full', action='store_true')
a.add_argument('--frames'); a.add_argument('--pct', type=int); a.add_argument('--samples', type=int); a.add_argument('--out'); a.add_argument('--start', type=int); a.add_argument('--end', type=int)
o = a.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
if o.blend: bpy.ops.wm.open_mainfile(filepath=os.path.abspath(o.blend))
s = bpy.context.scene; step = os.path.basename(bpy.data.filepath)[:6]; common.use_gpu()
if o.samples: s.cycles.samples = o.samples
if o.full:
    d = f'{common.ROOT}/renders/{step}'; os.makedirs(d, exist_ok=True); s.render.resolution_percentage = o.pct or 100; s.render.use_overwrite = False
    if o.start: s.frame_start = o.start
    if o.end: s.frame_end = o.end
    first = s.frame_start; s.render.filepath = d+'/'; bpy.ops.render.render(animation=True)
    subprocess.run(['ffmpeg', '-y', '-framerate', '30', '-start_number', str(first), '-i', d+'/%04d.png', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', f'{common.ROOT}/renders/{step}.mp4'], check=True)
else:
    d = o.out or f'{common.ROOT}/previews/{step}'; os.makedirs(d, exist_ok=True); s.render.resolution_percentage = o.pct or 50
    fr = [int(x) for x in o.frames.split(',')] if o.frames else [s.frame_start, (s.frame_start+s.frame_end)//2, s.frame_end]
    for f in fr:
        s.frame_set(f); s.render.filepath = f'{d}/{step}_f{f:04d}.png'; bpy.ops.render.render(write_still=True)
