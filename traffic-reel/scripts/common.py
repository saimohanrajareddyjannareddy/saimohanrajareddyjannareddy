"""Scene setup shared by every step: renderer, light, helpers."""
import bpy, os, sys, math
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def collection(name, parent=None):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name); (parent or bpy.context.scene.collection).children.link(c)
    return c


def use_gpu():
    """OptiX, then CUDA, then CPU."""
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences
        for t in ('OPTIX', 'CUDA'):
            try: pr.compute_device_type = t
            except TypeError: continue
            pr.get_devices(); devs = [d for d in pr.devices if d.type == t]
            if devs:
                for d in pr.devices: d.use = d.type == t
                bpy.context.scene.cycles.device = 'GPU'; print('Render device:', t); return t
    except Exception as e:
        print('GPU check failed:', e)
    bpy.context.scene.cycles.device = 'CPU'; print('Render device: CPU'); return 'CPU'


def render_settings(s, samples=192):
    s.render.engine = 'CYCLES'; s.cycles.samples = samples; s.cycles.use_adaptive_sampling = True; s.cycles.adaptive_threshold = .015
    s.cycles.use_denoising = True; s.cycles.denoiser = 'OPENIMAGEDENOISE'
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage, s.render.fps = 1080, 1920, 100, 30
    s.render.use_motion_blur = True; s.render.motion_blur_shutter = .5; s.render.use_persistent_data = True
    v = s.view_settings
    try: v.view_transform = 'AgX'; v.look = 'AgX - Medium High Contrast'
    except TypeError: v.view_transform = 'Filmic'; v.look = 'Medium High Contrast'
    s.render.image_settings.file_format = 'PNG'


def lighting(s, coll, sun=5.2, sky=.2, elev=47.8, az=-140):
    """Sun plus sky. Uses assets/hdri/*.hdr|exr (Poly Haven) when present, else Blender's physical sky."""
    w = bpy.data.worlds.new('World'); s.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']
    d = os.path.join(ROOT, 'assets', 'hdri'); h = sorted(f for f in os.listdir(d) if f.endswith(('.hdr', '.exr'))) if os.path.isdir(d) else []
    if h:
        e = nt.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(os.path.join(d, h[0])); 
        # turn the sky so its sun (at -34.2 deg in this HDRI) lines up with the Sun light, and cap the disc so there is only one shadow
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value[2] = math.radians(-34.2-az)
        cap = nt.nodes.new('ShaderNodeVectorMath'); cap.operation = 'MINIMUM'; cap.inputs[1].default_value = (12, 12, 12)
        nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], cap.inputs[0]); nt.links.new(cap.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.0
    else:
        k = nt.nodes.new('ShaderNodeTexSky')
        k.sun_disc = False; k.sun_elevation = math.radians(elev); k.sun_rotation = math.radians(90-az); nt.links.new(k.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = sky
    l = bpy.data.lights.new('Sun', 'SUN'); l.energy = sun; l.angle = math.radians(2); l.color = (1, .92, .80)
    o = bpy.data.objects.new('Sun', l); coll.objects.link(o); o.rotation_euler = (math.radians(90-elev), 0, math.radians(az+90)); return o


def key(ob, path, frame, value=None, index=-1, interp='BEZIER'):
    if value is not None:
        if index >= 0: getattr(ob, path)[index] = value
        else: setattr(ob, path, value)
    ob.keyframe_insert(path, index=index, frame=frame)


def fcurves(ad_owner):
    ad = ad_owner.animation_data
    if not ad or not ad.action: return []
    a = ad.action
    if hasattr(a, 'fcurves') and len(getattr(a, 'fcurves')): return list(a.fcurves)
    return [f for l in a.layers for st in l.strips for b in st.channelbags for f in b.fcurves]


def smooth(owner, interp='BEZIER', handle='AUTO_CLAMPED'):
    for f in fcurves(owner):
        for k in f.keyframe_points: k.interpolation = interp; k.handle_left_type = k.handle_right_type = handle
        f.update()


def save(name):
    """Save into blend/ with relative asset paths so the project folder can be moved between machines."""
    p = os.path.join(ROOT, 'blend', name); os.makedirs(os.path.dirname(p), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=p, compress=True); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(compress=True)
