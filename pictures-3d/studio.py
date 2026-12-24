"""A small photo studio for Blender: materials, lights and camera. Needs `pip install bpy numpy`."""
import bpy, math, numpy as np
from mathutils import Vector

def rgb(h):  # screen colour to the linear values Blender uses
    h = h.lstrip('#'); f = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return tuple(f(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1,)

# ---------- materials
def mat(name, color, rough=.4, metal=0., coat=0., sss=0., trans=0., ior=1.5, sss_color=(1., .45, .28), scale=.12, emit=0., sheen=0., bump=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; i = b.inputs; c = rgb(color) if isinstance(color, str) else color
    i['Base Color'].default_value = c; i['Roughness'].default_value = rough; i['Metallic'].default_value = metal; i['Coat Weight'].default_value = coat; i['Coat Roughness'].default_value = .06; i['IOR'].default_value = ior
    i['Subsurface Weight'].default_value = sss; i['Subsurface Radius'].default_value = sss_color; i['Subsurface Scale'].default_value = scale; i['Transmission Weight'].default_value = trans
    if emit: i['Emission Color'].default_value = c; i['Emission Strength'].default_value = emit
    if sheen: i['Sheen Weight'].default_value = sheen
    if bump:
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = bump[0]; n.inputs['Detail'].default_value = 8; u = nt.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value = bump[1]; u.inputs['Distance'].default_value = .02
        co = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(co.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs['Fac'], u.inputs['Height']); nt.links.new(u.outputs['Normal'], i['Normal'])
    return m
chrome = lambda n='chrome', r=.08: mat(n, '#e8eaee', r, 1.)
glass = lambda c='#ffffff', r=0.: mat('glass', c, r, trans=1., ior=1.45)

# ---------- objects
def smooth(o, bevel=0., seg=5, sub=0):
    for p in o.data.polygons: p.use_smooth = True
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = seg; b.limit_method = 'ANGLE'
    if sub: s = o.modifiers.new('u', 'SUBSURF'); s.levels = s.render_levels = sub
    return o
def put(o, m=None, rot=None):
    if m: o.data.materials.clear(); o.data.materials.append(m)
    if rot: o.rotation_euler = [math.radians(a) for a in rot]
    return o
def box(loc, size, m, bevel=.04, rot=None): bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.scale = size; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); return smooth(put(o, m, rot), bevel)
def cyl(loc, r, h, m, bevel=.02, rot=None, v=96): bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, vertices=v); return smooth(put(bpy.context.object, m, rot), bevel)
def ball(loc, r, m, scale=None): bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=96, ring_count=48); o = bpy.context.object; o.scale = scale or (1, 1, 1); return smooth(put(o, m))
def torus(loc, R, r, m, rot=None): bpy.ops.mesh.primitive_torus_add(location=loc, major_radius=R, minor_radius=r, major_segments=128, minor_segments=32); return smooth(put(bpy.context.object, m, rot))
def tube(pts, r, m, radii=None, cyclic=False, res=24):
    c = bpy.data.curves.new('tube', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 10; c.resolution_u = res; c.use_fill_caps = True; s = c.splines.new('BEZIER'); s.bezier_points.add(len(pts) - 1); s.use_cyclic_u = cyclic
    for i, (b, q) in enumerate(zip(s.bezier_points, pts)): b.co = q; b.handle_left_type = b.handle_right_type = 'AUTO'; b.radius = radii[i] if radii else 1
    o = bpy.data.objects.new('tube', c); bpy.context.collection.objects.link(o); c.materials.append(m); return o
def lathe(profile, m, loc=(0, 0, 0), rot=None, seg=128):
    v, f, n = [], [], len(profile)
    for i in range(seg): a = 2 * math.pi * i / seg; v += [(r * math.cos(a), r * math.sin(a), z) for r, z in profile]
    for i in range(seg):
        for j in range(n - 1): k = (i + 1) % seg; f.append((i * n + j, k * n + j, k * n + j + 1, i * n + j + 1))
    d = bpy.data.meshes.new('lathe'); d.from_pydata(v, [], f); d.validate(); o = bpy.data.objects.new('lathe', d); bpy.context.collection.objects.link(o); o.location = loc; put(o, m, rot); smooth(o, sub=2); return o

# ---------- set, light, camera
def reset(): bpy.ops.wm.read_factory_settings(use_empty=True); w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True
def ambient(color='#ffffff', strength=.35):
    n = bpy.context.scene.world.node_tree.nodes['Background']; n.inputs[0].default_value = rgb(color); n.inputs[1].default_value = strength
def sweep(color, y=5., z=0., rough=.55, r=2.5, wide=40, front=-14):  # seamless paper: floor curving up into the wall
    pts = [(front, z)] + [(y - r + r * math.sin(a), z + r - r * math.cos(a)) for a in np.linspace(0, math.pi / 2, 24)] + [(y, z + 30 + wide)]
    v = [(x, a, b) for x in (-wide, wide) for a, b in pts]; n = len(pts); d = bpy.data.meshes.new('sweep'); d.from_pydata(v, [], [(i, n + i, n + i + 1, i + 1) for i in range(n - 1)])
    o = bpy.data.objects.new('sweep', d); bpy.context.collection.objects.link(o); return smooth(put(o, mat('paper', color, rough)))
def area(loc, target, size, power, color='#ffffff', sy=None, spread=180):
    d = bpy.data.lights.new('l', 'AREA'); d.energy = power; d.color = rgb(color)[:3]; d.shape = 'RECTANGLE'; d.size = size; d.size_y = sy or size; d.spread = math.radians(spread)
    o = bpy.data.objects.new('l', d); bpy.context.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
def sun(rot, power, color='#fff3e2', angle=2.): d = bpy.data.lights.new('sun', 'SUN'); d.energy = power; d.color = rgb(color)[:3]; d.angle = math.radians(angle); o = bpy.data.objects.new('sun', d); bpy.context.collection.objects.link(o); o.rotation_euler = [math.radians(a) for a in rot]; return o
def camera(loc, target, lens=70, focus=None, f=0, shift=(0, 0)):
    d = bpy.data.cameras.new('c'); d.lens = lens; d.shift_x, d.shift_y = shift; o = bpy.data.objects.new('c', d); bpy.context.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.camera = o
    if f: d.dof.use_dof = True; d.dof.aperture_fstop = f; d.dof.focus_distance = (Vector(focus or target) - Vector(loc)).length
    return o
def studio_lights(key=900, fill=260, rim=700, warm='#fff4ea', cool='#eaf0ff'):
    area((-5, -4, 7), (0, 0, .5), 4, key, warm); area((6, -5, 3.5), (0, 0, .5), 5, fill, cool); area((3.5, 4, 6), (0, 0, .8), 3, rim, '#ffffff')
def render(path, w=1600, h=1000, samples=96, look='None', exposure=0., transparent=False, bounces=24):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .045; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = bounces; c.transmission_bounces = 24; c.caustics_reflective = False; c.caustics_refractive = False; c.sample_clamp_indirect = 6
    s.render.resolution_x, s.render.resolution_y = w, h; s.render.film_transparent = transparent; s.view_settings.view_transform = 'Khronos PBR Neutral'; s.view_settings.look = look; s.view_settings.exposure = exposure
    s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'; s.render.filepath = path; bpy.ops.render.render(write_still=True)
