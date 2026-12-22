"""Builds blend/hyderabad_junction.blend, the base scene for steps 0, 9, 10 and 11."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, common, meshkit, vehicles, city


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene; meshkit.make_materials()
    base = common.collection('Base_Hyderabad'); col = lambda n: common.collection('HYD_'+n, base)
    sig, train = city.build(col)
    pc = col('Prototypes_tmp'); vehicles.make_all(pc)
    base.children.unlink(pc); bpy.data.collections.remove(pc)
    common.render_settings(s); common.lighting(s, col('Light'))
    return sig, train


if __name__ == '__main__':
    build(); os.makedirs(common.ROOT+'/blend', exist_ok=True)
    common.save('hyderabad_junction.blend')
