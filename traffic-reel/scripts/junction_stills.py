"""Wide / mid / close look-development stills of the junction (no animation)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math, argparse, common
a = argparse.ArgumentParser(); a.add_argument('--pct', type=int, default=50); a.add_argument('--samples', type=int, default=128); a.add_argument('--only', default='wide,mid,close'); a.add_argument('--threads', type=int, default=0); a.add_argument('--out', default=common.ROOT+'/previews/junction')
o = a.parse_args(); bpy.ops.wm.open_mainfile(filepath=common.ROOT+'/blend/step00_hook.blend'); s = bpy.context.scene; common.use_gpu()
s.cycles.samples = o.samples; s.render.resolution_percentage = o.pct; s.frame_set(20)
if o.threads: s.render.threads_mode = 'FIXED'; s.render.threads = o.threads
os.makedirs(o.out, exist_ok=True)
#        target, tilt from vertical, yaw, distance, lens, f-stop
V = dict(wide=((0, 14, 1), 53, 24, 74, 35, 8), mid=((0, 1.5, 1.2), 60, 26, 44, 50, 5.6), close=((4.5, -10.8, 1.2), 73, 12, 12.5, 60, 2.8))
for n in o.only.split(','):
    t, p, y, d, lens, fs = V[n]
    e = bpy.data.objects.new('p', None); s.collection.objects.link(e); e.location = t; e.rotation_euler = (math.radians(p), 0, math.radians(y))
    c = bpy.data.cameras.new(n); c.lens = lens; c.clip_end = 2000; c.dof.use_dof = True; c.dof.aperture_fstop = fs if n != 'close' else .9; c.dof.focus_object = e
    k = bpy.data.objects.new(n, c); s.collection.objects.link(k); k.parent = e; k.location = (0, 0, d); s.camera = k
    s.render.filepath = f'{o.out}/junction_{n}.png'; bpy.ops.render.render(write_still=True)
